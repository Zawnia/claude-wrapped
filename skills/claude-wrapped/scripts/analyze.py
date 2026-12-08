"""Aggregate one year of Claude Code usage from ~/.claude into facts.json. Python 3.10+, stdlib only, reads locally.

usage: python analyze.py OUT.json [--year 2026] [--prompts prompts.jsonl] [--claude-dir ~/.claude]
"""
import glob, json, os, re, subprocess, sys
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone

if len(sys.argv) < 2 or sys.argv[1].startswith("-"):
    sys.exit(__doc__)
OUT = sys.argv[1]
opt = lambda k, d=None: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
YEAR = opt("--year", str(date.today().year))
HOME = os.path.expanduser(opt("--claude-dir", "~/.claude"))
if not os.path.isdir(os.path.join(HOME, "projects")) and not os.path.exists(os.path.join(HOME, "history.jsonl")):
    sys.exit(f"No Claude Code data in {HOME} (expected projects/ or history.jsonl). Use --claude-dir to point elsewhere.")
USER_HOME = os.path.expanduser("~").replace("\\", "/").rstrip("/").lower()
GAP = timedelta(minutes=15)  # a longer silence inside a session counts as a pause


def local(ts):
    return datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone().replace(tzinfo=None)


def project_of(cwd):
    if not cwd:
        return "?"
    p = re.split(r"/\.claude/worktrees/", cwd.replace("\\", "/"))[0].rstrip("/")
    if "scratch-workspaces" in p or "Claude-Data" in p:
        return "(sans dossier)"
    if p.lower() in (USER_HOME, "c:/windows/system32", ""):
        return "(home)"
    return p.split("/")[-1]


def model_name(m):
    """claude-opus-4-8-20260101[1m] -> ('Opus', '4.8')"""
    x = re.match(r"claude-([a-z]+)-(\d+)(?:-(\d{1,2}))?(?:-|\[|$)", m or "")
    if not x:
        return None
    return x.group(1).capitalize(), x.group(2) + ("." + x.group(3) if x.group(3) else "")


TOK_KEYS = ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")
# API prices per model, a copy of pydantic/genai-prices (MIT) that tools/update_prices.py refreshes
PRICES = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "prices.json"), encoding="utf-8"))["models"]
price_entry = {}


def matches(rule, m):
    if "or" in rule:
        return any(matches(r, m) for r in rule["or"])
    if "and" in rule:
        return all(matches(r, m) for r in rule["and"])
    op, v = next(iter(rule.items()))
    if op == "regex":
        return re.search(v, m) is not None
    return {"equals": m == v, "starts_with": m.startswith(v), "ends_with": m.endswith(v), "contains": v in m}.get(op, False)


def api_price(model, u, day, prompt=None):
    """Dollar price of one usage record at API rates, None when the model has no known price.
    prompt: tokens in the request, which pick long-prompt tiers; by default the record is one request."""
    m = (model or "").split("[")[0]  # claude-opus-4-8[1m] -> claude-opus-4-8
    if m not in price_entry:
        price_entry[m] = next((e for e in PRICES if matches(e["match"], m)), None)
    e = price_entry[m]
    if not e:
        return None
    p = e["fast"] if u.get("speed") == "fast" and "fast" in e else e["prices"]
    if isinstance(p, list):  # prices that changed over time: the last one in force that day
        p = ([x["prices"] for x in p if x.get("constraint", {}).get("start_date", "") <= day] or [p[0]["prices"]])[-1]
    n = lambda k: u.get(k) or 0
    w, w1h = n("cache_creation_input_tokens"), (u.get("cache_creation") or {}).get("ephemeral_1h_input_tokens") or 0
    if prompt is None:
        prompt = n("input_tokens") + n("cache_read_input_tokens") + w
    rate = lambda k: (next((t["price"] for t in reversed(p[k]["tiers"]) if prompt > t["start"]), p[k]["base"])
                      if isinstance(p.get(k), dict) else p.get(k, 0))
    r1h = rate("cache_write_1h_mtok" if "cache_write_1h_mtok" in p else "cache_write_mtok")
    return (rate("input_mtok") * n("input_tokens") + rate("cache_read_mtok") * n("cache_read_input_tokens")
            + rate("output_mtok") * n("output_tokens") + rate("cache_write_mtok") * (w - w1h) + r1h * w1h) / 1e6


EXT = {".py": "Python", ".md": "Markdown", ".mdx": "Markdown", ".ts": "TypeScript", ".tsx": "TypeScript",
       ".js": "JavaScript", ".jsx": "JavaScript", ".mjs": "JavaScript", ".cjs": "JavaScript", ".html": "HTML",
       ".htm": "HTML", ".sql": "SQL", ".rs": "Rust", ".svelte": "Svelte", ".yml": "YAML", ".yaml": "YAML",
       ".json": "JSON", ".jsonl": "JSON", ".vue": "Vue", ".css": "CSS", ".scss": "CSS", ".sh": "Shell",
       ".bash": "Shell", ".zsh": "Shell", ".ps1": "PowerShell", ".psm1": "PowerShell", "dockerfile": "Dockerfile",
       ".toml": "TOML", ".svg": "SVG", ".xml": "XML", ".csv": "CSV", ".luau": "Luau", ".lua": "Lua",
       ".astro": "Astro", ".go": "Go", ".java": "Java", ".kt": "Kotlin", ".swift": "Swift", ".rb": "Ruby",
       ".php": "PHP", ".c": "C", ".h": "C", ".cpp": "C++", ".hpp": "C++", ".cc": "C++", ".cs": "C#", ".r": "R",
       ".ipynb": "Jupyter", ".tf": "Terraform", ".dart": "Dart", ".scala": "Scala", ".ex": "Elixir",
       ".exs": "Elixir", ".hs": "Haskell", ".jl": "Julia", ".zig": "Zig", ".sol": "Solidity",
       ".graphql": "GraphQL", ".proto": "Protobuf", ".tex": "LaTeX", "makefile": "Makefile"}
NOISE = ("<command-", "<local-command", "Caveat:", "[Request interrupted", "<task-notification", "<system-reminder",
         "<side-sessions-event", "<ci-monitor-event", "This session is being continued", "<bash-", "<user-memory")
SWEAR = r"\b(putain|merde|bordel|fait chier|wtf|fuck\w*|shit|damn|bon sang|nom de dieu)\b"

# stats-cache.json holds totals for the period whose transcripts may be purged; transcripts take over the day after
sc_path = os.path.join(HOME, "stats-cache.json")
sc = json.load(open(sc_path, encoding="utf-8")) if os.path.exists(sc_path) else {}
TOK_FROM = sc.get("lastComputedDate", "0000")
TOK_FROM = (date.fromisoformat(TOK_FROM) + timedelta(days=1)).isoformat() if TOK_FROM[0] != "0" else "0000"

prompts = []  # (local dt, project, session, text)
slash, tools, skills, agents, mcp, bash_first, exts, file_edits = (Counter() for _ in range(8))
tok, model_out, model_msgs, cost_by = Counter(), Counter(), Counter(), Counter()
model_first, model_days = {}, defaultdict(set)
seen_msg, seen_uuid, seen_tool = set(), set(), set()
sess_events, sess_project = defaultdict(list), {}
lines_written = commits = prs = interrupts = tool_errors = biggest_write = 0
api_usd = api_unpriced = cache_1h = 0
files_touched = set()

files = glob.glob(os.path.join(HOME, "projects", "**", "*.jsonl"), recursive=True)
for n, f in enumerate(files):
    is_sub = "subagents" in f.replace("\\", "/").split("/")
    try:
        fh = open(f, encoding="utf-8", errors="replace")
    except OSError:
        continue
    with fh:
        for line in fh:
            if '"timestamp":"' + YEAR not in line:
                continue
            try:
                e = json.loads(line)
            except ValueError:
                continue
            ts, t = e.get("timestamp", ""), e.get("type")
            if not ts.startswith(YEAR) or t not in ("user", "assistant"):
                continue
            if e.get("uuid"):  # forked/resumed sessions copy earlier entries
                if e["uuid"] in seen_uuid:
                    continue
                seen_uuid.add(e["uuid"])
            sid, side, loc = e.get("sessionId"), e.get("isSidechain") or is_sub, local(ts)
            if not side and sid:
                sess_events[sid].append(loc)
                sess_project.setdefault(sid, project_of(e.get("cwd")))
            msg = e.get("message") or {}
            content = msg.get("content")
            if t == "user":
                if isinstance(content, list):
                    tool_errors += sum(1 for c in content if isinstance(c, dict) and c.get("type") == "tool_result" and c.get("is_error"))
                if side or e.get("isMeta"):
                    continue
                texts = [content] if isinstance(content, str) else [
                    c.get("text", "") for c in content or [] if isinstance(c, dict) and c.get("type") == "text"]
                for tx in texts:
                    s = tx.strip()
                    if not s:
                        continue
                    if s.startswith("[Request interrupted"):
                        interrupts += 1
                        continue
                    m = re.match(r"<command-name>/?([^<]+)</command-name>", s)
                    if m:
                        slash[m.group(1).strip()] += 1
                    elif not s.startswith(NOISE):
                        prompts.append((loc, project_of(e.get("cwd")), sid, s))
                continue
            mid, model, u = msg.get("id"), msg.get("model") or "?", msg.get("usage") or {}
            if mid and mid not in seen_msg and model != "<synthetic>":
                seen_msg.add(mid)
                nm = model_name(model)
                if nm:
                    key = " ".join(nm)
                    model_msgs[key] += 1
                    d = loc.date().isoformat()
                    model_first[key] = min(model_first.get(key, d), d)
                    model_days[key].add(d)
                    if ts >= TOK_FROM:
                        model_out[key] += u.get("output_tokens") or 0
                if ts >= TOK_FROM:
                    for k in TOK_KEYS:
                        tok[k] += u.get(k) or 0
                    cache_1h += (u.get("cache_creation") or {}).get("ephemeral_1h_input_tokens") or 0
                    c = api_price(model, u, ts[:10])
                    if c is None:
                        api_unpriced += sum(u.get(k) or 0 for k in TOK_KEYS)
                    else:
                        api_usd += c
                        cost_by[" ".join(nm) if nm else model] += c
            for c in content if isinstance(content, list) else []:
                if not isinstance(c, dict) or c.get("type") != "tool_use" or c.get("id") in seen_tool:
                    continue
                seen_tool.add(c.get("id"))
                name, inp = c.get("name", "?"), c.get("input") or {}
                tools[name] += 1
                if name.startswith("mcp__"):
                    if not name.startswith("mcp__ccd_"):  # the desktop app's own plumbing (turns, sessions, PRs), not a connector
                        mcp[name.split("__")[1]] += 1
                elif name == "Skill":
                    skills[str(inp.get("skill") or inp.get("command") or "?")] += 1
                elif name in ("Agent", "Task"):
                    agents[str(inp.get("subagent_type") or "general-purpose")] += 1
                elif name in ("Bash", "PowerShell"):
                    cmd = str(inp.get("command", ""))
                    w = re.findall(r"[A-Za-z][\w.-]*", cmd[:80])
                    if w:
                        bash_first[w[0]] += 1
                    commits += len(re.findall(r"\bgit\b[^\n;&|]*\bcommit\b", cmd))
                    prs += len(re.findall(r"\bgh\s+pr\s+create\b", cmd))
                elif name in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
                    fp = str(inp.get("file_path") or inp.get("notebook_path") or "")
                    if fp:
                        files_touched.add(fp.lower())
                        base = os.path.basename(fp.replace("\\", "/"))
                        file_edits[base] += 1
                        ext = os.path.splitext(base)[1].lower() or base.lower()
                        if ext in EXT:
                            exts[EXT[ext]] += 1
                    body = inp.get("new_string") or inp.get("content") or inp.get("new_source") or ""
                    if name == "MultiEdit":
                        body = "\n".join(x.get("new_string", "") for x in inp.get("edits", []))
                    nl = str(body).count("\n") + (1 if body else 0)
                    lines_written += nl
                    if name == "Write":
                        biggest_write = max(biggest_write, nl)
    if n % 500 == 0:
        print(f"{n}/{len(files)} transcripts", file=sys.stderr, flush=True)

# --- early period: stats-cache.json totals + history.jsonl prompts (transcripts may be purged) ---
early_sessions = early_tool_calls = 0
if sc:
    days_in = [d for d in sc.get("dailyModelTokens", []) if d["date"].startswith(YEAR)]
    tot_all, tot_in = Counter(), Counter()
    for d in sc.get("dailyModelTokens", []):
        for m, v in d["tokensByModel"].items():
            tot_all[m] += v
            if d["date"].startswith(YEAR):
                tot_in[m] += v
    for d in days_in:
        for m in d["tokensByModel"]:
            nm = model_name(m)
            if nm:
                key = " ".join(nm)
                model_first[key] = min(model_first.get(key, d["date"]), d["date"])
                model_days[key].add(d["date"])
    MAP = {"inputTokens": "input_tokens", "outputTokens": "output_tokens",
           "cacheReadInputTokens": "cache_read_input_tokens", "cacheCreationInputTokens": "cache_creation_input_tokens"}
    # shortcut: the stats cache doesn't split cache writes by duration, so they take the 1-hour share seen in transcripts
    h1 = cache_1h / tok["cache_creation_input_tokens"] if tok["cache_creation_input_tokens"] else 1
    for m, v in sc.get("modelUsage", {}).items():
        share = tot_in[m] / tot_all[m] if tot_all[m] else 0  # shortcut: scales all-time totals by this year's share of daily tokens
        nm = model_name(m)
        if nm:
            model_out[" ".join(nm)] += round(v.get("outputTokens", 0) * share)
        for a, b in MAP.items():
            tok[b] += round(v.get(a, 0) * share)
        u = {b: v.get(a, 0) * share for a, b in MAP.items()}
        u["cache_creation"] = {"ephemeral_1h_input_tokens": u["cache_creation_input_tokens"] * h1}
        c = api_price(m, u, sc.get("lastComputedDate", YEAR), prompt=0)  # shortcut: totals, not requests: base prices, no long-prompt tier
        if c is None:
            api_unpriced += sum(u[k] for k in TOK_KEYS)
        else:
            api_usd += c
            cost_by[" ".join(nm) if nm else m] += c
    act = [x for x in sc.get("dailyActivity", []) if x["date"].startswith(YEAR)]
    early_sessions = sum(x.get("sessionCount", 0) for x in act)
    early_tool_calls = sum(x.get("toolCallCount", 0) for x in act)

hist = []
hp = os.path.join(HOME, "history.jsonl")
for l in open(hp, encoding="utf-8", errors="replace") if os.path.exists(hp) else []:
    try:
        h = json.loads(l)
    except ValueError:
        continue
    tx = (h.get("display") or "").strip()
    if not tx or tx.startswith("/") or tx in ("exit", "quit") or not h.get("timestamp"):
        continue
    d = datetime.fromtimestamp(h["timestamp"] / 1000, timezone.utc).astimezone().replace(tzinfo=None)
    if d.year == int(YEAR):
        hist.append((d, project_of(h.get("project")), h.get("sessionId"), tx))
# per day keep the richer source so overlapping days are not counted twice
src = defaultdict(lambda: [0, 0])
for p in prompts:
    src[p[0].date()][0] += 1
for p in hist:
    src[p[0].date()][1] += 1
filled_days = sum(1 for a, b in src.values() if b > a)
prompts = [p for p in prompts if src[p[0].date()][0] >= src[p[0].date()][1]] + \
          [p for p in hist if src[p[0].date()][1] > src[p[0].date()][0]]
prompts.sort(key=lambda p: p[0])

# --- time: per-session active minutes, wall-clock union, peak parallel sessions ---
active_min, proj_min, day_min, longest = 0.0, Counter(), Counter(), (0, None)
ivs = []
for sid, evs in sess_events.items():
    evs.sort()
    s_active = 0.0
    for a, b in zip(evs, evs[1:]):
        if b - a <= GAP:
            m = (b - a).total_seconds() / 60
            s_active += m
            day_min[a.date().isoformat()] += m
            if b > a:
                ivs.append((a, b))
    active_min += s_active
    proj_min[sess_project.get(sid, "?")] += s_active
    if s_active > longest[0]:
        longest = (s_active, sess_project.get(sid))
ivs.sort()
union, cur = 0.0, None
for a, b in ivs:
    if cur is None or a > cur[1]:
        if cur:
            union += (cur[1] - cur[0]).total_seconds() / 60
        cur = [a, b]
    else:
        cur[1] = max(cur[1], b)
if cur:
    union += (cur[1] - cur[0]).total_seconds() / 60
bucket = defaultdict(set)
for sid, evs in sess_events.items():
    for x in evs:
        bucket[x.replace(second=0, microsecond=0, minute=x.minute - x.minute % 5)].add(sid)
peak = max(bucket.items(), key=lambda kv: len(kv[1])) if bucket else (None, set())

# --- prompts ---
by_day = Counter(p[0].date().isoformat() for p in prompts)
proj_prompts, proj_first, proj_last, proj_days = Counter(), {}, {}, defaultdict(set)
week_hours = [[0] * 24 for _ in range(7)]
for p in prompts:
    proj_prompts[p[1]] += 1
    proj_first.setdefault(p[1], p[0].date().isoformat())
    proj_last[p[1]] = p[0].date().isoformat()  # prompts are sorted by time
    proj_days[p[1]].add(p[0].date())
    week_hours[p[0].weekday()][p[0].hour] += 1
jan1 = date(int(YEAR), 1, 1)
year_days = [(jan1 + timedelta(days=k)).isoformat() for k in range((date(int(YEAR) + 1, 1, 1) - jan1).days)]
days = sorted(set(by_day) | set(day_min))
streak = best = 0
prev = best_from = None
for d in days:
    dd = date.fromisoformat(d)
    streak = streak + 1 if prev and (dd - prev).days == 1 else 1
    if streak > best:
        best, best_from = streak, (dd - timedelta(days=streak - 1)).isoformat()
    prev = dd
low = [p[3].lower() for p in prompts]
STOP = set("""le la les de des du un une et en a à au aux ce ces cette c est pour pas que qui dans sur avec il elle on
je tu me te se ne y ou mais plus ça ca fait faire si par tout tous bien comme ai as sont être the to of and is it in i
you that this for be on with are not can do j l d qu n s t m vous nous leur mon ma mes ton ta tes son sa ses lui aussi
là non oui alors donc ok peux peut quoi quand dont où ici veux faut va vas encore""".split())
words = Counter(w.strip("'") for t in low for w in re.findall(r"[a-zàâçéèêëîïôûùüÿœ']{3,}", t) if w.strip("'") not in STOP)
short = Counter(re.sub(r"\s+", " ", t) for t in low if len(t) <= 14)
night = [p for p in prompts if p[0].hour < 5]
latest = max(night, key=lambda p: (p[0].hour, p[0].minute), default=None)
emoji = Counter(c for t in low for c in t if 0x1F300 <= ord(c) <= 0x1FAFF or 0x2600 <= ord(c) <= 0x27BF)
first = prompts[0] if prompts else None
reviews = sum(v for k, v in list(skills.items()) + list(slash.items()) if "review" in k.lower())

# --- ready-made gems ---
dd = [date.fromisoformat(d) for d in days]
gap = max(zip(dd, dd[1:]), key=lambda ab: ab[1] - ab[0], default=None)
longest_break = ({"days": (gap[1] - gap[0]).days - 1, "after": gap[0].isoformat(), "back": gap[1].isoformat()}
                 if gap and (gap[1] - gap[0]).days > 1 else None)
weeks = Counter(p[0].date().isocalendar()[:2] for p in prompts)
bw = weeks.most_common(1)[0] if weeks else None
openers = Counter(" ".join(ws[:2]) for ws in (re.findall(r"[\w']+", t) for t in low) if len(ws) >= 4)
URGENT = r"\b(asap|urgent\w*|vite|rapidement|quick(?:ly)?|hurry|d[ée]p[êe]che\w*)\b"
SPECIAL = {"01-01": "new_year", "02-14": "valentine", "12-24": "christmas_eve", "12-25": "christmas", "12-31": "new_year_eve"}
special = [{"day": d, "what": SPECIAL.get(d[5:], "friday_13"), "prompts": by_day[d]} for d in sorted(by_day)
           if d[5:] in SPECIAL or (d[8:] == "13" and date.fromisoformat(d).weekday() == 4)]
FR_W = set("le la les des une est pas que qui pour dans avec sur je tu il on ce cette mais fait faire peux".split())
EN_W = set("the is are not that which for with this you it can should would make what how but".split())


def lang_of(t):  # shortcut: stopword vote, good enough for a share, not for a single prompt
    ws = re.findall(r"[a-zàâçéèêëîïôûùüÿœ']+", t)
    f, e = sum(w in FR_W for w in ws), sum(w in EN_W for w in ws)
    return "fr" if f > e else "en" if e > f else None


prompt_langs = Counter(filter(None, map(lang_of, low)))


def git_user():  # often a handle, not a first name: only a hint
    try:
        r = subprocess.run(["git", "config", "--global", "user.name"], capture_output=True, text=True, timeout=5)
        return r.stdout.strip() or None
    except (OSError, subprocess.SubprocessError):
        return None


setup = {"own_skills": sorted(os.path.basename(p) for p in glob.glob(os.path.join(HOME, "skills", "*")) if os.path.isdir(p)),
         "claude_md_lines": sum(1 for _ in open(os.path.join(HOME, "CLAUDE.md"), encoding="utf-8", errors="replace"))
         if os.path.exists(os.path.join(HOME, "CLAUDE.md")) else 0}
try:
    st = json.load(open(os.path.join(HOME, "settings.json"), encoding="utf-8"))
    setup["plugins_enabled"] = sum(1 for v in (st.get("enabledPlugins") or {}).values() if v)
    setup["hooks"] = sum(len(h.get("hooks", [])) for evs in (st.get("hooks") or {}).values() for h in evs)
except (OSError, ValueError, AttributeError):
    pass

if not days:
    sys.exit(f"No Claude Code activity found for {YEAR} in {HOME}. Try another --year.")
out = {
    "year": int(YEAR), "git_user": git_user(),
    "first_day": days[0] if days else None, "last_day": days[-1] if days else None,
    "filled_days": filled_days, "stats_cache_used": bool(sc),
    "prompts": len(prompts), "prompt_words": sum(len(p[3].split()) for p in prompts),
    "first_prompt": {"when": first[0].isoformat(timespec="minutes"), "project": first[1], "text": first[3][:300]} if first else None,
    "sessions": len(sess_events) + early_sessions,
    "active_minutes": round(active_min), "union_minutes": round(union),
    "longest_session": {"minutes": round(longest[0]), "project": longest[1]},
    "peak_parallel": len(peak[1]), "peak_parallel_at": peak[0].isoformat(timespec="minutes") if peak[0] else None,
    "days_active": len(days), "best_streak": best, "best_streak_from": best_from,
    "weekend_days": len({p[0].date() for p in prompts if p[0].weekday() >= 5}),
    "by_hour": [sum(1 for p in prompts if p[0].hour == h) for h in range(24)],
    "by_weekday": [sum(1 for p in prompts if p[0].weekday() == d) for d in range(7)],
    "by_month": dict(sorted(Counter(p[0].strftime("%Y-%m") for p in prompts).items())),
    "by_day": [by_day[d] for d in year_days], "week_hours": week_hours,
    "top_days_prompts": by_day.most_common(3),
    "top_days_minutes": [(d, round(m)) for d, m in day_min.most_common(3)],
    "projects": [{"name": k, "prompts": v, "minutes": round(proj_min.get(k, 0)), "days": len(proj_days[k]),
                  "first": proj_first[k], "last": proj_last[k]} for k, v in proj_prompts.most_common() if k not in ("?", "(home)", "(sans dossier)")][:15],
    "project_count": len([k for k in proj_prompts if k not in ("?", "(home)", "(sans dossier)")]),
    "tokens": dict(tok), "tokens_total": sum(tok.values()),
    "api_cost_usd": round(api_usd, 2), "api_cost_unpriced": round(api_unpriced / max(1, sum(tok.values())), 3),
    "api_cost_by_model": [[k, round(v, 2)] for k, v in cost_by.most_common() if round(v, 2)],  # the stats cache lists all-time models
    "models": sorted(({"name": k, "messages": model_msgs[k], "first": model_first[k], "days": len(model_days[k]),
                       "out_tokens": model_out[k]} for k in model_first), key=lambda m: -m["out_tokens"]),
    "langs": exts.most_common(),
    "tool_calls": sum(tools.values()) + early_tool_calls, "tools": tools.most_common(20),
    "bash_calls": tools["Bash"] + tools["PowerShell"],
    "skills": skills.most_common(15), "skills_runs": sum(skills.values()), "skills_distinct": len(skills),
    "agents": agents.most_common(10), "agents_total": sum(agents.values()),
    "slash": slash.most_common(15), "mcp": mcp.most_common(10), "commands": bash_first.most_common(45),
    "lines_written": lines_written, "files_touched": len(files_touched), "commits": commits, "prs": prs,
    "reviews": reviews, "interrupts": interrupts, "tool_errors": tool_errors, "biggest_write_lines": biggest_write,
    "polite": sum(len(re.findall(r"\bmerci\b|\bstp\b|s'il te pla[iî]t|\bplease\b|\bthanks?\b", t)) for t in low),
    "swears": sum(len(re.findall(SWEAR, t)) for t in low),
    "shouts": sum(1 for t, p in zip(low, prompts) if sum(c.isupper() for c in p[3]) >= 12 and p[3].upper() == p[3]),
    "exclaims": sum(1 for t in low if "!!" in t), "questions": sum(1 for t in low if t.rstrip().endswith("?")),
    "pourquoi": sum(len(re.findall(r"\bpourquoi\b|\bwhy\b", t)) for t in low),
    "ultrathink": sum(len(re.findall(r"ultrathink", t)) for t in low),
    "night_prompts": len(night),
    "latest_night": {"when": latest[0].isoformat(timespec="minutes"), "project": latest[1], "text": latest[3][:140]} if latest else None,
    "longest_prompt_words": max((len(p[3].split()) for p in prompts), default=0),
    "short_prompts": short.most_common(12), "words": words.most_common(40), "emoji": emoji.most_common(8),
    "most_edited_files": file_edits.most_common(10), "setup": setup,
    "longest_break": longest_break,
    "busiest_week": {"from": date.fromisocalendar(*bw[0], 1).isoformat(), "prompts": bw[1]} if bw else None,
    "openers": openers.most_common(10), "urgent": sum(1 for t in low if re.search(URGENT, t)),
    "special_days": special, "one_char_prompts": Counter(t.strip() for t in low if len(t.strip()) == 1).most_common(5),
    "prompt_langs": dict(prompt_langs.most_common()),
}
json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
if opt("--prompts"):  # deduplicated prompt corpus, for digging custom slides
    with open(opt("--prompts"), "w", encoding="utf-8") as fh:
        for p in prompts:
            fh.write(json.dumps({"t": p[0].isoformat(timespec="minutes"), "project": p[1], "text": p[3]}, ensure_ascii=False) + "\n")
print(f"done: {len(files)} transcripts, {len(prompts)} prompts -> {OUT}", file=sys.stderr)
