"""Assemble the wrapped page: template.html + facts.json (+ story.json overrides, + custom slides).

usage: python build.py facts.json --out wrapped.html [--story story.json] [--custom custom.html]
       python build.py facts.json --list [--story story.json]   # print every text slot and its value
"""
import html, json, os, re, sys
from collections import Counter
from datetime import date

sys.stdout.reconfigure(encoding="utf-8")  # Windows consoles default to cp1252
args = sys.argv[1:]
if not args or args[0].startswith("-"):
    sys.exit(__doc__)
opt = lambda k: args[args.index(k) + 1] if k in args else None
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = "https://github.com/Zawnia/claude-wrapped"
F = json.load(open(args[0], encoding="utf-8"))
story = json.load(open(opt("--story"), encoding="utf-8")) if opt("--story") else {}
Y = F["year"]

MOIS = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()
MOIS_C = "janv. févr. mars avr. mai juin juil. août sept. oct. nov. déc.".split()
JOURS = "lundi mardi mercredi jeudi vendredi samedi dimanche".split()
esc = lambda s: html.escape(str(s), quote=True)
wb = lambda s: esc(s).replace("_", "_<wbr>")  # break snake_case names at underscores, not mid-word
fmt = lambda n: f"{round(n):,}".replace(",", " ")
d_ = lambda s: date.fromisoformat(s[:10])
day = lambda d: "1er" if d.day == 1 else str(d.day)
long = lambda s: f"{day(d_(s))} {MOIS[d_(s).month - 1]}"
short = lambda s: f"{day(d_(s))} {MOIS_C[d_(s).month - 1]}"
plain = lambda h: html.unescape(re.sub(r"<[^>]+>", "", h))


def big(n):
    if n >= 1e9:
        x = f"{n / 1e9:.1f}".removesuffix(".0").replace(".", ",")
        return x + (" milliard" if x == "1" else " milliards")
    if n >= 1e6:
        return f"{round(n / 1e6)} million" + ("" if round(n / 1e6) == 1 else "s")
    return fmt(n)


def near(n, down=False):
    if n < 10000:
        return fmt(n)
    return fmt((n // 1000 if down else round(n / 1000)) * 1000)


T, drop = {"year": str(Y)}, set(story.get("drop", []))

# intro
name = story.get("name")
T["intro"] = f"{esc(name)}, installe-toi bien." if name else "Installe-toi bien."

# tokens
tok = F["tokens"]
out, total = tok.get("output_tokens", 0), F["tokens_total"]
T["tokens_total"], T["tokens_total_fmt"] = str(total), fmt(total)
T["tokens_line"] = f"tokens échangés entre Claude et toi en {Y}."
PROUST, PRINCE = 1_900_000, 25_000  # tokens in À la recherche du temps perdu / Le Petit Prince (French text)
if out >= 2 * PROUST:
    T["tokens_aside"] = f"Dont {big(out)} écrits par Claude&nbsp;: près de {round(out / PROUST)} fois <i>À la recherche du temps perdu</i>."
elif out >= 2 * PRINCE:
    T["tokens_aside"] = f"Dont {big(out)} écrits par Claude&nbsp;: près de {round(out / PRINCE)} fois <i>Le Petit Prince</i>."
else:
    T["tokens_aside"] = f"Dont {fmt(out)} écrits par Claude."

# first prompt
fp = F.get("first_prompt") or {"when": F["first_day"] + "T00:00", "project": "?", "text": ""}
hm, txt = fp["when"][11:16], fp["text"]
T["first_date"] = f"{short(fp['when'])} {hm}"
T["first_when"] = f"Le {long(fp['when'])} à {hm}"
T["first_text"] = esc(txt if len(txt) <= 180 else txt[:177].rstrip() + "…")
T["first_project"] = esc(fp["project"])
T["first_where"] = "hors de tout projet" if fp["project"] in ("?", "(home)", "(sans dossier)") else f"dans {wb(fp['project'])}"

# minutes
m, act = F["union_minutes"], F["active_minutes"]
T["minutes"], T["minutes_fmt"] = str(m), fmt(m)
T["minutes_labels"] = f"0:Ça démarre|{max(1, int(m * .08))}:Super|{int(m * .4)}:Prodigieux|{int(m * .8)}:Légendaire"
uh, sh = round(m / 60), round(act / 60)
wk = lambda h: f"&nbsp;: {h // 35} semaine{'s' if h // 35 > 1 else ''} de 35 heures" if h >= 35 else ""
T["minutes_line"] = (f"Soit {fmt(uh)} heures où au moins une session tournait. Additionne tes sessions en parallèle et on monte à <b>{fmt(sh)} heures</b>{wk(sh)}."
                     if sh > uh * 1.15 else f"Soit {fmt(uh)} heures{wk(uh)}.")
td = F["top_days_minutes"][0] if F["top_days_minutes"] else None
T["minutes_day"] = (f"Ton jour le plus fou&nbsp;? Le {long(td[0])}, {round(td[1] / 60)} heures de travail cumulées en une seule journée."
                    if td and td[1] >= 120 else "")

# peak hour
H = F["by_hour"]
h = max(range(24), key=lambda x: H[x])
wd = JOURS[max(range(7), key=lambda x: F["by_weekday"][x])]
n01 = H[0] + H[1]
T["hour_lbl"] = "Tu es du matin" if 5 <= h < 12 else "Tu es de l'après-midi" if h < 18 else "Tu es du soir" if h < 22 else "Tu es de la nuit"
T["hour_peak"] = f"{h}h"
T["hour_line"] = (f"{fmt(H[h])} prompts envoyés entre {h}h et {'minuit' if h == 23 else f'{h + 1}h'}. Le {wd} est ton jour le plus chargé"
                  + (f", et {n01} prompts sont partis entre minuit et 2h." if n01 else "."))
T["hour_aria"] = f"Prompts par heure de la journée, pic à {h}h avec {H[h]} prompts"

# languages
langs = F["langs"]
names = [n for n, _ in langs]
T["lang_count"] = str(len(langs))
T["lang_aside"] = "Et oui, on compte le YAML." if "YAML" in names else "Et oui, on compte le JSON." if "JSON" in names else "Tous comptés, même les plus discrets."
T["kp_label"], T["kp_value"] = ("Langage n°1", esc(names[0])) if names else ("Jours actifs", str(F["days_active"]))
if len(langs) < 4:
    drop.add("cloud")
if len(langs) < 2:
    drop.add("langs")

# status: first rule that matches
par, ag, P = F["peak_parallel"], F["agents_total"], max(1, F["prompts"])
ln = F.get("latest_night")
if par >= 4 or ag >= 300:
    st = ("Chef d'orchestre", f"Jusqu'à {par} sessions en même temps le {long(F['peak_parallel_at'])}, {fmt(ag)} sous-agents envoyés au charbon"
          + (f" et {fmt(F['reviews'])} revues de code" if F["reviews"] else "") + ". Tu ne codes plus, tu diriges.")
elif F["night_prompts"] >= .08 * P and ln:
    st = ("Oiseau de nuit", f"{fmt(F['night_prompts'])} prompts envoyés entre minuit et 5h. Le plus tardif est parti à {ln['when'][11:16]}, sur {wb(ln['project'])}.")
elif F["best_streak"] >= 30:
    st = ("Increvable", f"{F['best_streak']} jours d'affilée avec Claude, {F['days_active']} jours en tout, dont {F['weekend_days']} de week-end.")
elif F["skills_runs"] >= 100:
    st = ("Accro aux skills", f"{fmt(F['skills_runs'])} lancements de skills, {F['skills_distinct']} différents. Tu as une méthode pour tout.")
elif F["polite"] >= .1 * P:
    st = ("Politesse incarnée", f"{fmt(F['polite'])} «&nbsp;merci&nbsp;» et «&nbsp;stp&nbsp;» en {fmt(P)} prompts. Claude s'en souviendra.")
else:
    st = ("Duo inséparable", f"{F['days_active']} jours ensemble et {fmt(P)} prompts. Ça ressemble à une belle équipe.")
T["status"], T["status_line"] = st
bits = ([f"{fmt(F['polite'])} «&nbsp;merci&nbsp;» et «&nbsp;stp&nbsp;»"] if F["polite"] else []) + \
       ([f"{fmt(F['interrupts'])} interruptions"] if F["interrupts"] else [])
T["status_aside"] = f"Mention spéciale&nbsp;: {', et '.join(bits)}." if bits else ""

# projects
PR = F["projects"]
T["project_count"] = str(F["project_count"])
maxmin = max((p["minutes"] for p in PR), default=0)
for k, (key, line) in enumerate([
        ("p1", lambda p: f"Tu l'as ouvert le {long(p['first'])} et depuis, {fmt(p['prompts'])} prompts sur {p['days']} jours. Toujours un plaisir&nbsp;!"),
        ("p2", lambda p: f"Ouvert le {long(p['first'])}, il a gardé Claude occupé {fmt(p['minutes'] / 60)} heures."
                         + (" Le plus gourmand de l'année." if p["minutes"] == maxmin else "")),
        ("p3", lambda p: f"{fmt(p['prompts'])} prompts sur {p['days']} jours, depuis le {long(p['first'])}.")]):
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
tiles = [(v, lab) for v, lab in ((F["lines_written"], "lignes écrites"), (F["files_touched"], "fichiers modifiés"),
                                  (F["commits"], "git commit lancés"), (F["prs"], "pull requests créées"),
                                  (F["sessions"], "sessions ouvertes"), (F["days_active"], "jours actifs")) if v][:4]
tiles = tiles[:len(tiles) // 2 * 2]
T["shipped_tiles"] = "".join(f'<div style="--k:{k}"><b data-count="{v}" data-ms="2000">{fmt(v)}</b><span>{lab}</span></div>'
                             for k, (v, lab) in enumerate(tiles))
T["shipped_aside"] = f"Et près de {near(F['tool_calls'])} appels d'outils" + (
    f", dont plus de {near(F['bash_calls'], True)} en ligne de commande." if F["bash_calls"] else ".")
if not tiles:
    drop.add("shipped")

# skills (plugin prefix dropped: superpowers:brainstorming -> brainstorming)
sk = Counter()
for n, v in F["skills"]:
    sk[n.split(":")[-1]] += v
T["skills_title"] = f"En parlant de skills, tu en as lancé {F['skills_distinct']}"
T["skills_aside"] = f"{fmt(F['skills_runs'])} lancements au total."
if len(sk) < 3:
    drop.add("skills")

# video club: short command names only, they have to fit on a tape spine
cmds = [c for c in F["commands"] if len(c[0]) <= 9 and not re.match(r"[A-Z][a-z]+-[A-Z]", c[0])][:26]
c0 = cmds[0] if cmds else ("", 0)
T["club_line"] = (f"Il y a des <b>cd</b> qu'on n'oublie pas&nbsp;: {fmt(c0[1])}, pour être précis." if c0[0] == "cd"
                  else f"Ta cassette la plus usée&nbsp;: <b>{esc(c0[0])}</b>, lancée {fmt(c0[1])} fois.")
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
    tk = f"{o / 1e6:.1f} M".replace(".", ",") if o >= 1e6 else f"{round(o / 1e3)} k" if o >= 1e3 else str(o)
    pct = round(100 * o / tot_out)
    txt = blurbs.get(x["name"]) or (
        f"Ton binôme de l'année. Arrivé le {long(x['first'])}, il a écrit {pct} % de tout ce que Claude a produit pour toi." if r == 1
        else f"Ton tout premier modèle de l'année, le {long(x['first'])}. Le début de l'histoire." if x["name"] == earliest
        else f"{x['days']} jours à tes côtés depuis le {long(x['first'])}.")
    return {"f": f, "v": v, "g": PALS.get(f, ["#f3efe3", "#b4a8ff"]), "first": short(x["first"]), "days": x["days"], "tok": tk, "pct": pct, "txt": plain(txt)}


cards = [card(x, k + 1) for k, x in enumerate(top5)]
n = len(cards)
T["models_title"] = f"Tu as travaillé avec {len(MS)} modèles" if len(MS) > 1 else "Tu as travaillé avec un seul modèle"
T["models_sub"] = "Ton préféré se cache à l'intérieur." if n == 1 else f"Tes {['', '', 'deux', 'trois', 'quatre', 'cinq'][n]} préférés se cachent à l'intérieur."
T["models_range"] = "N° 1" if n == 1 else f"N° 1 à {n}"
T["models_dur"] = "2800,0" + ",0" * n
if not n:
    drop.add("models")

# summary
T["note"] = (f"Calculé depuis tes transcripts Claude Code locaux, du {long(F['first_day'])} au {long(F['last_day'])} {Y}."
             + (" Une partie de l'année vient de l'historique des prompts et du cache de stats, les plus vieux transcripts ayant été purgés." if F["filled_days"] else "")
             + f" Conversations claude.ai non incluses. Fait avec <a href=\"{REPO}\">claude-wrapped</a>.")

for k, v in story.items():  # story.json overrides any slot (values are HTML)
    if k in T:
        T[k] = v

proj5 = [[p["name"], p["prompts"], p["days"]] for p in PR[:5]]
W = {"year": Y, "langs": langs[:21], "projects": proj5, "skills": sk.most_common(5), "hours": H, "cmds": cmds, "models": cards,
     "summary": [f"Mon Claude Wrapped {Y}", f"{fmt(m)} minutes avec Claude au travail",
                 f"{big(total)}{' de' if total >= 1e6 else ''} tokens échangés",
                 "Top projets : " + ", ".join(f"{k + 1}. {p[0]}" for k, p in enumerate(proj5)),
                 "Top modèles : " + ", ".join(f"{k + 1}. {c['f']} {c['v']}" for k, c in enumerate(cards)),
                 f"{T['kp_label']} : {plain(T['kp_value'])}", f"Statut : {plain(T['status'])}", REPO]}
T["data"] = json.dumps(W, ensure_ascii=False).replace("</", "<\\/")

if "--list" in args:
    for k, v in T.items():
        if k != "data":
            print(f"{k:16} {v[:150]}")
    print("drop:", ", ".join(sorted(drop)) or "-")
    sys.exit()

tpl = open(os.path.join(HERE, "..", "assets", "template.html"), encoding="utf-8").read()
for sid in drop:
    tpl = re.sub(r'<section\b[^>]*\bdata-id="%s"[^>]*>.*?</section>\s*' % re.escape(sid), "", tpl, flags=re.S)
if opt("--custom"):
    tpl = tpl.replace("<!--CUSTOM-->", open(opt("--custom"), encoding="utf-8").read())
missing = sorted(set(re.findall(r"\{\{(\w+)\}\}", tpl)) - set(T))
if missing:
    sys.exit(f"unknown slots: {missing}")
page = re.sub(r"\{\{(\w+)\}\}", lambda x: T[x.group(1)], tpl)
open(opt("--out") or "wrapped.html", "w", encoding="utf-8").write(page)
print(f"{opt('--out') or 'wrapped.html'}: {page.count('<section')} slides" + (f", dropped {sorted(drop)}" if drop else ""))
