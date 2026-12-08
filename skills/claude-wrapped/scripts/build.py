"""Assemble the wrapped page: template.html + facts.json (+ story.json overrides, + custom slides).

usage: python build.py facts.json --out wrapped.html [--lang fr|en] [--story story.json] [--custom custom.html]
       python build.py facts.json --list [--lang fr|en] [--story story.json]   # print every text slot and its value
       python build.py --check custom.html [more.html …]   # lint custom slides (a build with --custom does it too)
       python build.py facts.json --lang en --gallery GALLERY_DIR --out page.html   # the showroom: every example, no universal slide
"""
import html, json, os, re, sys
from collections import Counter
from datetime import date
from html.parser import HTMLParser

sys.stdout.reconfigure(encoding="utf-8")  # Windows consoles default to cp1252
sys.stderr.reconfigure(encoding="utf-8")
args = sys.argv[1:]
opt = lambda k: args[args.index(k) + 1] if k in args else None
HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "..", "assets")
TPL = open(os.path.join(ASSETS, "template.html"), encoding="utf-8").read()
KNOWN = set(re.findall(r'data-id="([\w-]+)"', TPL))  # universal slides, the targets of data-after
TAKEN = set(re.findall(r'(?<![\w-])id="([^"{]+)"', TPL))

THEMES = {"lime", "violet", "coral", "cyan", "pink", "warm"}
NO_TAGS = {"iframe", "object", "embed", "link", "meta", "base", "form"}
# the page holds prompts: a custom slide may not reach the network (the CSP blocks it too).
# A URL follows a scheme, a quote, = or ( (src, href, url(), fetch('//…')); the SVG namespace is a name, not a request.
URL = re.compile(r"""(?:https?:|(?<=[="'(`]))//(?!www\.w3\.org/)(?:[A-Za-z0-9.-]+\.[A-Za-z]{2,}|\d{1,3}(?:\.\d{1,3}){3}"""
                 r"""|localhost\b|\[[0-9A-Fa-f:.]+\])""")
API = re.compile(r"\bfetch\s*\(|XMLHttpRequest|sendBeacon|WebSocket|EventSource|RTCPeerConnection|\bimport\s*\(|\beval\s*\("
                 r"|new\s+Function|window\.open")  # searched in scripts and on* handlers only: slide text may name them
SECTION = re.compile(r"<section\b.*?</section>", re.S | re.I)
uncomment = lambda text: re.sub(r"<!--.*?-->", "", text, flags=re.S)


def no_constant(c):
    raise ValueError(c)  # NaN and Infinity: Python reads them, the page's JSON.parse doesn't


def load(v):
    """The parsed JSON of an attribute, or None."""
    try:
        return json.loads(v or "", parse_constant=no_constant)
    except ValueError:
        return None


def day(s):
    try:
        return isinstance(s, str) and bool(date.fromisoformat(s))
    except ValueError:
        return False


num = lambda x: type(x) in (int, float)
listof = lambda x, ok: isinstance(x, list) and all(ok(e) for e in x)
pairs = lambda x: listof(x, lambda p: isinstance(p, list) and len(p) == 2 and isinstance(p[0], str) and num(p[1]))
two = lambda x: pairs(x) and len(x) == 2 and min(p[1] for p in x) >= 0
dated = lambda x: listof(x, lambda p: isinstance(p, list) and len(p) == 2 and isinstance(p[0], str) and day(p[1]))
numbers = lambda x: listof(x, num)
grid = lambda x: isinstance(x, list) and len(x) == 7 and all(listof(r, num) and len(r) == 24 for r in x)
marks = lambda x: listof(x, lambda m: isinstance(m, list) and len(m) == 4 and m[0] in ("glow", "dark", "dot")
                         and day(m[1]) and day(m[2]) and isinstance(m[3], str))
# what each component reads from data-items; any other element reads [[label, number], …]
SHAPES = {"vs": (two, "exactly two [label, number >= 0] pairs"), "metro": (dated, '[[name, "YYYY-MM-DD"], …]'),
          "yeargrid": (numbers, "[number, …]"), "heat": (grid, "7 rows of 24 numbers")}
PAIRS = (pairs, "[[label, number], …]")
MARKS = (marks, '[["glow" or "dark" or "dot", "YYYY-MM-DD", "YYYY-MM-DD", label], …]')
# components that play when the .x[data-in] they carry or sit in enters, and stay blank outside one
GATED = ("receipt", "vs", "flap", "scratch", "yeargrid", "heat", "clock", "metro", "gauge", "dots")
VOID = {"area", "br", "col", "embed", "hr", "img", "input", "source", "track", "wbr"}


class Tags(HTMLParser):
    def __init__(self):
        super().__init__()
        self.attrs, self.ids, self.tags, self.code, self.items, self.script = None, [], set(), [], [], False
        self.open, self.hidden = [], []  # open: (tag, has data-in) of each open element

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.attrs = self.attrs if self.attrs is not None else a  # the first tag: the section itself
        self.tags.add(tag)
        self.script = tag == "script"
        self.code += [v for k, v in attrs if k.startswith("on") and v]
        if a.get("id"):
            self.ids.append(a["id"])
        classes = (a.get("class") or "").split()
        shape = next((SHAPES[c] for c in classes if c in SHAPES), PAIRS)
        for attr, (ok, desc) in (("data-items", shape), ("data-marks", MARKS)):
            v = a[attr] or "" if attr in a else None
            if v is not None and "{{" not in v and not ok(load(v)):
                self.items.append((attr, v, desc))
        if "data-in" not in a and not any(i for _, i in self.open):
            self.hidden += [c for c in classes if c in GATED]
        if tag not in VOID:
            self.open.append((tag, "data-in" in a))

    def handle_endtag(self, tag):
        self.script = self.script and tag != "script"
        for k in range(len(self.open) - 1, -1, -1):  # close up to the matching tag; a stray end tag closes nothing
            if self.open[k][0] == tag:
                del self.open[k:]
                break

    def handle_data(self, data):
        if self.script:
            self.code.append(data)


def slides(text):
    """(attributes, raw html, parsed tags) of each top-level section, HTML comments left out."""
    out = []
    for chunk in SECTION.findall(uncomment(text)):
        p = Tags()
        p.feed(chunk)
        out.append((p.attrs or {}, chunk, p))
    return out


def check(text, known, taken):
    """Lint custom slides: (errors, warnings), each message led by the slide's aria-label."""
    errors, warnings, seen = [], [], set()
    rest = SECTION.sub("", uncomment(text)).strip()
    if rest:  # the build inserts the whole file, so this would reach the page unchecked
        errors.append(f"outside any <section>: {rest[:60]!r}, everything must sit inside a slide")
    for n, (a, chunk, p) in enumerate(slides(text), 1):
        who = a.get("aria-label") or f"section {n}"
        say = lambda m: errors.append(f"{who}: {m}")
        if "s" not in (a.get("class") or "").split():
            say('class "s" is missing')
        if not a.get("aria-label"):
            say("aria-label is missing")
        if a.get("data-c") not in THEMES:
            say(f"data-c must be one of {' '.join(sorted(THEMES))}")
        if not re.fullmatch(r"\d+(,\d+)*", a.get("data-dur") or ""):
            say('data-dur is missing or not a list of milliseconds, e.g. "2600,7500"')
        if "data-after" not in a:
            warnings.append(f"{who}: no data-after, so the slide comes after the summary")
        elif a["data-after"] not in known:
            say(f'data-after="{a["data-after"]}" is not a universal slide')
        for i in p.ids:
            if i in taken:
                say(f'id="{i}" is already used by the template')
            elif i in seen:
                say(f'id="{i}" appears twice')
            seen.add(i)
        for tg in sorted(p.tags & NO_TAGS):
            say(f"<{tg}> is not allowed")
        for attr, v, desc in p.items:
            say(f"{attr}={v[:40]!r} is not JSON {desc}; put the JSON in single quotes")
        for c in p.hidden:
            warnings.append(f"{who}: .{c} has no data-in on it or around it, so it stays hidden; give it or its parent class x and a data-in")
        for m in URL.findall(chunk) + API.findall("\n".join(p.code)):
            say(f"{m.strip()!r}: a slide may not use the network")
    return errors, warnings


if args[:1] == ["--check"]:
    if not args[1:]:
        print("usage: build.py --check custom.html [more.html …]", file=sys.stderr)
        sys.exit(2)
    bad = False
    for path in args[1:]:
        errs, warns = check(open(path, encoding="utf-8").read(), KNOWN, TAKEN)
        for m in warns:
            print(f"{path}: warning: {m}", file=sys.stderr)
        for m in errs:
            print(f"{path}: {m}", file=sys.stderr)
        if not errs:
            print(f"{path}: ok")
        bad |= bool(errs)
    sys.exit(1 if bad else 0)
if not args or args[0].startswith("-"):
    sys.exit(__doc__)
REPO = "https://github.com/Zawnia/claude-wrapped"
F = json.load(open(args[0], encoding="utf-8"))
story = json.load(open(opt("--story"), encoding="utf-8")) if opt("--story") else {}
Y = F["year"]

LANG = opt("--lang") or "fr"
LANGS = sorted(f[:-5] for f in os.listdir(os.path.join(ASSETS, "i18n")) if f.endswith(".json"))
if LANG not in LANGS:
    sys.exit(f"unknown language {LANG!r}, available: {', '.join(LANGS)}")
L = json.load(open(os.path.join(ASSETS, "i18n", LANG + ".json"), encoding="utf-8"))
t = lambda key, **kw: L[key].format(**kw)

esc = lambda s: html.escape(str(s), quote=True)
wb = lambda s: esc(s).replace("_", "_<wbr>")  # break snake_case names at underscores, not mid-word
fmt = lambda n: f"{round(n):,}".replace(",", L["thousands"])
dec = lambda x: x.replace(".", L["decimal"])
d_ = lambda s: date.fromisoformat(s[:10])
plain = lambda h: html.unescape(re.sub(r"<[^>]+>", "", h))


def dt(s, key="date"):
    d = d_(s)
    return L[key].format(d=L["day_one"] if d.day == 1 else d.day, month=L["months"][d.month - 1], mon=L["months_short"][d.month - 1])


long = lambda s: dt(s)
short = lambda s: dt(s, "date_short")
ampm = lambda h: dict(h12=h % 12 or 12, ap="AM" if h % 24 < 12 else "PM")
hr = lambda h: L["midnight"] if h == 24 else L["hour"].format(h=h, **ampm(h))
clock = lambda hm: L["clock"].format(HH=hm[:2], MM=hm[3:5], **ampm(int(hm[:2])))


def big(n):
    if n >= 1e9:
        x = f"{n / 1e9:.1f}".removesuffix(".0")
        return f"{dec(x)} {L['billion'][x != '1']}"
    if n >= 1e6:
        x = round(n / 1e6)
        return f"{x} {L['million'][x != 1]}"
    return fmt(n)


def near(n, down=False):
    if n < 10000:
        return fmt(n)
    return fmt((n // 1000 if down else round(n / 1000)) * 1000)


T, drop = {"year": str(Y), "html_lang": L["lang"]}, set(story.get("drop", []))
T.update({"t_" + k: v.format(Y=Y) for k, v in L["page"].items()})  # fixed interface text of the template

# intro
name = story.get("name")
T["intro"] = t("intro_name", name=esc(name)) if name else t("intro")

# tokens
tok = F["tokens"]
out, total = tok.get("output_tokens", 0), F["tokens_total"]
T["tokens_total"], T["tokens_total_fmt"] = str(total), fmt(total)
T["tokens_line"] = t("tokens_line", Y=Y)
(BIG, big_book), (SMALL, small_book) = L["books"]  # tokens in a long and a short classic, in this language
if out >= 2 * BIG:
    T["tokens_aside"] = t("tokens_book", n=big(out), x=round(out / BIG), book=big_book)
elif out >= 2 * SMALL:
    T["tokens_aside"] = t("tokens_book", n=big(out), x=round(out / SMALL), book=small_book)
else:
    T["tokens_aside"] = t("tokens_plain", n=fmt(out))

# API cost, against what Anthropic publishes for Claude Code in companies: about $13 per developer per active day,
# under $30 for 90% of them. https://code.claude.com/docs/en/costs, read 2026-12-07: update the three values together.
AVG_DAY, P90_DAY, AVG_AS_OF = 13, 30, "2026-12-07"
usd = F.get("api_cost_usd", 0)
day_usd = usd / max(1, F["days_active"])
money = lambda v: t("usd", n=fmt(v) if v >= 10 else dec(f"{v:.2f}"))
ratio, avg = day_usd / AVG_DAY, money(AVG_DAY)
T["cost_total"] = t("usd", n=f'<span data-count="{round(usd)}" data-ms="2400">{fmt(usd)}</span>')
T["cost_line"], T["cost_day"] = t("cost_line"), money(day_usd)
T["cost_vs"] = (t("cost_less", avg=avg) if ratio < .9 else t("cost_same", avg=avg) if ratio < 1.1
                else t("cost_more", x=str(round(ratio)) if ratio >= 10 else dec(f"{ratio:.1f}"), avg=avg) + (t("cost_p90") if day_usd > P90_DAY else ""))
T["cost_src"] = t("cost_src", date=long(AVG_AS_OF).replace(" ", "&nbsp;"), y=AVG_AS_OF[:4])
if usd < 1 or F.get("api_cost_unpriced", 1) > .2:  # an older facts.json, or too many tokens from models without a price
    drop.add("cost")

# first prompt
fp = F.get("first_prompt") or {"when": F["first_day"] + "T00:00", "project": "?", "text": ""}
hm, txt = clock(fp["when"][11:16]), fp["text"]
T["first_date"] = t("first_date", date=short(fp["when"]), time=hm)
T["first_when"] = t("first_when", date=long(fp["when"]), time=hm)
T["first_text"] = esc(txt if len(txt) <= 180 else txt[:177].rstrip() + "…")
T["first_project"] = esc(fp["project"])
T["first_where"] = t("first_nowhere") if fp["project"] in ("?", "(home)", "(sans dossier)") else t("first_where", p=wb(fp["project"]))

# minutes
m, act = F["union_minutes"], F["active_minutes"]
T["minutes"], T["minutes_fmt"] = str(m), fmt(m)
T["minutes_lbl"] = L["minutes_labels"][0]
T["minutes_labels"] = "|".join(f"{v}:{lab}" for v, lab in zip((0, max(1, int(m * .08)), int(m * .4), int(m * .8)), L["minutes_labels"]))
uh, sh, WH = round(m / 60), round(act / 60), L["week_hours"]
wk = lambda h: t("weeks_one" if h // WH == 1 else "weeks_other", n=h // WH) if h >= WH else ""
T["minutes_line"] = (t("minutes_par", u=fmt(uh), s=fmt(sh), wk=wk(sh)) if sh > uh * 1.15 else t("minutes_line", u=fmt(uh), wk=wk(uh)))
td = F["top_days_minutes"][0] if F["top_days_minutes"] else None
T["minutes_day"] = t("minutes_day", date=long(td[0]), h=round(td[1] / 60)) if td and td[1] >= 120 else ""

# peak hour
H = F["by_hour"]
h = max(range(24), key=lambda x: H[x])
wd = L["weekdays"][max(range(7), key=lambda x: F["by_weekday"][x])]
n01 = H[0] + H[1]
T["hour_lbl"] = L["hour_lbl"][0 if 5 <= h < 12 else 1 if h < 18 else 2 if h < 22 else 3]
T["hour_peak"] = hr(h)
T["hour_line"] = t("hour_line", n=fmt(H[h]), a=hr(h), b=hr(h + 1), wd=wd, tail=t("hour_night", n=n01) if n01 else t("hour_end"))
T["hour_aria"] = t("hour_aria", h=hr(h), n=H[h])
T["hour_axis"] = "".join(f"<span>{hr(x)}</span>" for x in (0, 6, 12, 18, 23))

# months: twelve bars, the busiest called out, and the quietest month inside the active range
BM = F["by_month"]
mv = [BM.get(f"{Y}-{k:02}", 0) for k in range(1, 13)]
pk = max(range(12), key=lambda k: mv[k])
mtop = max(1, mv[pk])
cap = lambda k: L["months"][k][:1].upper() + L["months"][k][1:]
T["months_bars"] = "".join(f'<i class="{"pk" if k == pk else ""}" style="--i:{k};--h:{v / mtop * 100:.1f}%"></i>' for k, v in enumerate(mv))
T["months_axis"] = "".join(f"<span>{cap(k)[:1]}</span>" for k in range(12))
T["months_line"] = t("months_peak", month=cap(pk), n=fmt(mv[pk]))
inner = range(d_(F["first_day"]).month, d_(F["last_day"]).month - 1)  # first and last months are usually partial
q = min(inner, key=lambda k: mv[k], default=pk)
T["months_aside"] = "" if q == pk else t("months_off", month=L["months"][q]) if not mv[q] else t("months_quiet", month=L["months"][q], n=fmt(mv[q]))
T["months_aria"] = ", ".join(f"{L['months'][k]} {v}" for k, v in enumerate(mv))
if sum(1 for v in mv if v) < 3:
    drop.add("months")

# streak
bs, bf = F["best_streak"], F.get("best_streak_from")
T["streak"] = str(bs)
T["streak_dates"] = t("streak_dates", a=long(bf), b=long(date.fromordinal(d_(bf).toordinal() + bs - 1).isoformat())) if bf else ""
T["streak_year"] = t("streak_year", d=F["days_active"], w=F["weekend_days"])
if bs < 3:
    drop.add("streak")

# languages
langs = F["langs"]
names = [n for n, _ in langs]
T["lang_count"] = str(len(langs))
T["lang_title"] = t("lang_title", n=len(langs))
T["lang_aside"] = t("lang_yaml") if "YAML" in names else t("lang_json") if "JSON" in names else t("lang_any")
T["kp_label"], T["kp_value"] = (t("kp_lang"), esc(names[0])) if names else (t("kp_days"), str(F["days_active"]))
if len(langs) < 4:
    drop.add("cloud")
if len(langs) < 2:
    drop.add("langs")

# status: first rule that matches
par, ag, P = F["peak_parallel"], F["agents_total"], max(1, F["prompts"])
ln = F.get("latest_night")
if par >= 4 or ag >= 300:
    st = ("st_conductor", dict(par=par, date=long(F["peak_parallel_at"]), ag=fmt(ag), rev=t("st_conductor_rev", n=fmt(F["reviews"])) if F["reviews"] else ""))
elif F["night_prompts"] >= .08 * P and ln:
    st = ("st_night", dict(n=fmt(F["night_prompts"]), time=clock(ln["when"][11:16]), p=wb(ln["project"])))
elif F["skills_runs"] >= 100:
    st = ("st_skills", dict(n=fmt(F["skills_runs"]), k=F["skills_distinct"]))
elif F["polite"] >= .1 * P:
    st = ("st_polite", dict(n=fmt(F["polite"]), p=fmt(P)))
else:
    st = ("st_duo", dict(d=F["days_active"], p=fmt(P)))
T["status"], T["status_line"] = t(st[0]), t(st[0] + "_line", **st[1])
bits = ([t("aside_polite", n=fmt(F["polite"]))] if F["polite"] else []) + ([t("aside_interrupts", n=fmt(F["interrupts"]))] if F["interrupts"] else [])
T["status_aside"] = t("aside", x=L["and"].join(bits)) if bits else ""

# projects
PR = F["projects"]
T["project_count"] = str(F["project_count"])
T["projects_title"] = t("projects_title", n=F["project_count"])
maxmin = max((p["minutes"] for p in PR), default=0)
for k, (key, line) in enumerate([
        ("p1", lambda p: t("p1_line", date=long(p["first"]), n=fmt(p["prompts"]), d=p["days"])),
        ("p2", lambda p: t("p2_line", date=long(p["first"]), h=fmt(p["minutes"] / 60)) + (t("p2_max") if p["minutes"] == maxmin else "")),
        ("p3", lambda p: t("p3_line", n=fmt(p["prompts"]), d=p["days"], date=long(p["first"])))]):
    p = PR[k] if k < len(PR) else None
    T[key + "_name"], T[key + "_name_wb"], T[key + "_line"] = (esc(p["name"]), wb(p["name"]), line(p)) if p else ("", "", "")
    if not p:
        drop.add(key)
if len(PR) < 2:
    drop.add("top-projects")
if F["project_count"] < 3:
    drop.add("projects")

# shipped
# an even number of non-zero tiles, so non-developers never see "0 pull requests"
tiles = [(v, lab) for v, lab in zip((F["lines_written"], F["files_touched"], F["commits"], F["prs"], F["sessions"], F["days_active"]), L["tiles"]) if v][:4]
tiles = tiles[:len(tiles) // 2 * 2]
T["shipped_tiles"] = "".join(f'<div style="--k:{k}"><b data-count="{v}" data-ms="2000">{fmt(v)}</b><span>{lab}</span></div>'
                             for k, (v, lab) in enumerate(tiles))
T["shipped_aside"] = t("shipped_aside", n=near(F["tool_calls"]), tail=t("shipped_bash", n=near(F["bash_calls"], True)) if F["bash_calls"] else t("shipped_end"))
if not tiles:
    drop.add("shipped")

# skills (plugin prefix dropped: superpowers:brainstorming -> brainstorming)
sk = Counter()
for n, v in F["skills"]:
    sk[n.split(":")[-1]] += v
T["skills_title"] = t("skills_title", n=F["skills_distinct"])
T["skills_aside"] = t("skills_aside", n=fmt(F["skills_runs"]))
if len(sk) < 3:
    drop.add("skills")

# connectors: MCP servers by tool calls, under a readable name
FIX = {"Github": "GitHub", "Gitlab": "GitLab", "Devtools": "DevTools", "Bigquery": "BigQuery", "Hubspot": "HubSpot", "Posthog": "PostHog",
       "Clickup": "ClickUp", "Gcloud": "gcloud", "In": "in"}


def server_name(s):
    if re.fullmatch(r"[0-9a-f]{8}-[0-9a-f-]{27}", s):
        return None  # a claude.ai connector, known here only by its id
    s = re.sub(r"^claude_ai_", "", s.split("_", 2)[2] if s.startswith("plugin_") and s.count("_") >= 2 else s)
    return " ".join(FIX.get(w.capitalize(), w.capitalize() if w.islower() else w) for w in re.split(r"[-_ ]+", s) if w)


conn = Counter()
for s_, v in F.get("mcp", []):
    if server_name(s_):
        conn[server_name(s_)] += v
top_c = conn.most_common(5)
T["conn_title"] = t("conn_title", n=len(conn))
T["conn_list"] = "".join(f'<li style="--k:{k}"><span class="n">{k + 1}</span><span class="nm">{esc(nm)}<small>{t("conn_calls_one" if v == 1 else "conn_calls_other", n=fmt(v))}</small></span></li>'
                         for k, (nm, v) in enumerate(top_c))
T["conn_aside"] = t("conn_aside", n=fmt(sum(v for _, v in F.get("mcp", []))))
if len(conn) < 2:
    drop.add("connectors")

# video club: short command names only, they have to fit on a tape spine
cmds = [c for c in F["commands"] if len(c[0]) <= 9 and not re.match(r"[A-Z][a-z]+-[A-Z]", c[0])][:26]
c0 = cmds[0] if cmds else ("", 0)
T["club_line"] = t("club_cd", n=fmt(c0[1])) if c0[0] == "cd" else t("club_line", c=esc(c0[0]), n=fmt(c0[1]))
if len(cmds) < 8:
    drop.add("club")

# models
MS = [x for x in F["models"] if x["out_tokens"] or x["messages"]]
top5, tot_out = MS[:5], max(1, sum(x["out_tokens"] for x in MS))
PALS = {"Opus": ["#d2f55a", "#62eadf"], "Sonnet": ["#ffa8dc", "#ff7666"], "Haiku": ["#62eadf", "#a396ff"], "Fable": ["#ffa06e", "#ffcc66"]}
earliest = min(MS, key=lambda x: x["first"])["name"] if MS else None
blurbs = story.get("model_blurbs", {})


def card(x, r):
    f, v = (x["name"].split(" ", 1) + [""])[:2]
    o = x["out_tokens"]
    tk = t("tok_m", x=dec(f"{o / 1e6:.1f}")) if o >= 1e6 else t("tok_k", x=round(o / 1e3)) if o >= 1e3 else str(o)
    pct = t("pct", n=round(100 * o / tot_out))
    txt = blurbs.get(x["name"]) or (
        t("card_top", date=long(x["first"]), pct=pct) if r == 1
        else t("card_first", date=long(x["first"])) if x["name"] == earliest
        else t("card_other", d=x["days"], date=long(x["first"])))
    return {"f": f, "v": v, "g": PALS.get(f, ["#f3efe3", "#b4a8ff"]), "first": short(x["first"]), "days": x["days"], "tok": tk, "pct": pct, "txt": plain(txt)}


cards = [card(x, k + 1) for k, x in enumerate(top5)]
n = len(cards)
T["models_title"] = t("models_title", n=len(MS)) if len(MS) > 1 else t("models_title_one")
T["models_sub"] = t("models_sub_one") if n == 1 else t("models_sub", w=L["numbers"][n])
T["models_range"] = t("models_range_one") if n == 1 else t("models_range", n=n)
T["models_dur"] = "2800,0" + ",0" * n
if not n:
    drop.add("models")

# summary
T["note"] = (t("note", a=long(F["first_day"]), b=long(F["last_day"]), Y=Y) + (t("note_filled") if F["filled_days"] else "")
             + t("note_end", repo=REPO))

for k, v in story.items():  # story.json overrides any slot (values are HTML)
    if k in T:
        T[k] = v

proj5 = [[p["name"], p["prompts"], p["days"]] for p in PR[:5]]
kv = lambda k, v: t("sum_kv", k=k, v=v)
W = {"year": Y, "locale": L["locale"], "t": L["js"], "hl": [hr(x) for x in range(24)],
     "langs": langs[:5], "projects": proj5, "skills": sk.most_common(5), "hours": H, "models": cards,
     "summary": [t("sum_title", Y=Y), t("sum_minutes", n=fmt(m)), t("sum_tokens_big" if total >= 1e6 else "sum_tokens", n=big(total)),
                 kv(T["t_sum_projects"], ", ".join(f"{k + 1}. {p[0]}" for k, p in enumerate(proj5))),
                 kv(T["t_sum_models"], ", ".join(f"{k + 1}. {c['f']} {c['v']}" for k, c in enumerate(cards))),
                 kv(T["kp_label"], plain(T["kp_value"])), kv(T["t_sum_status"], plain(T["status"])), REPO]}
T["data"] = json.dumps(W, ensure_ascii=False).replace("</", "<\\/")
items = lambda x: esc(json.dumps(x, ensure_ascii=False))  # a data-items attribute
T["cmds_json"], T["langs_json"] = items(cmds), items(langs[:21])
T["by_day_json"], T["week_hours_json"] = items(F.get("by_day", [])), items(F.get("week_hours", []))

if "--list" in args:
    for k, v in T.items():
        if k != "data" and not k.startswith("t_"):
            print(f"{k:16} {v[:150]}")
    print("drop:", ", ".join(sorted(drop)) or "-")
    sys.exit()

gallery = opt("--gallery")
if gallery and opt("--custom"):
    sys.exit("use --gallery or --custom, not both")
if gallery:  # the showroom: every example in file order, no universal slide, so data-after finds no target
    files = sorted(f for f in os.listdir(gallery) if f.endswith(".html"))
    if not files:
        sys.exit(f"{gallery}: no .html file")
    texts, errs = [open(os.path.join(gallery, f), encoding="utf-8").read() for f in files], []
    for f, text in zip(files, texts):
        errs += [f"{f}: {m}" for m in check(text, KNOWN, TAKEN)[0]]
        if len(slides(text)) != 1:
            errs.append(f"{f}: holds {len(slides(text))} sections, a gallery file holds exactly one")
    if errs:
        sys.exit("gallery files to fix:\n" + "\n".join("  " + m for m in errs))
    drop = set(KNOWN)

tpl = TPL
for sid in drop:
    tpl = re.sub(r'<section\b[^>]*\bdata-id="%s"[^>]*>.*?</section>\s*' % re.escape(sid), "", tpl, flags=re.S)
if gallery:
    tpl = tpl.replace("<!--CUSTOM-->", "\n".join(texts))
elif opt("--custom"):
    custom = open(opt("--custom"), encoding="utf-8").read()
    errs, warns = check(custom, KNOWN, TAKEN)
    if errs:
        sys.exit("custom slides to fix:\n" + "\n".join("  " + m for m in errs))
    # the final order, as the engine sets it: each custom slide right after its data-after, the others at the end
    seq = [{"who": a["data-id"], "c": a.get("data-c")} for a, _, _ in slides(tpl)]
    cus = [{"who": a["aria-label"], "c": a["data-c"], "after": a.get("data-after"), "own": True} for a, _, _ in slides(custom)]
    seq += cus
    for c in reversed([c for c in cus if c["after"]]):
        ref = next((s for s in seq if s["who"] == c["after"] and not s.get("own")), None)
        if ref is None:
            warns.append(f'{c["who"]}: data-after="{c["after"]}" was dropped, so the slide comes after the summary')
            continue
        seq.remove(c)
        seq.insert(seq.index(ref) + 1, c)
    for a, b in zip(seq, seq[1:]):
        if (a.get("own") or b.get("own")) and a["c"] == b["c"]:
            warns.append(f'{(a if a.get("own") else b)["who"]}: same colour ({a["c"]}) as its neighbour {(b if a.get("own") else a)["who"]}')
    for m in warns:
        print("warning: " + m, file=sys.stderr)
    tpl = tpl.replace("<!--CUSTOM-->", custom)
missing = sorted(set(re.findall(r"\{\{(\w+)\}\}", tpl)) - set(T))
if missing:
    sys.exit(f"unknown slots: {missing}")
page = re.sub(r"\{\{(\w+)\}\}", lambda x: T[x.group(1)], tpl)
open(opt("--out") or "wrapped.html", "w", encoding="utf-8").write(page)
print(f"{opt('--out') or 'wrapped.html'}: {page.count('<section')} slides" + (f", dropped {sorted(drop)}" if drop else ""))
