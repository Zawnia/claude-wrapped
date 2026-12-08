"""End-to-end check on a synthetic ~/.claude: analyze -> facts.json -> build -> page. Run: python -m unittest discover -s tests"""
import json, os, re, subprocess, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "skills", "claude-wrapped", "scripts")
EXAMPLES = os.path.join(ROOT, "examples")
EN_FACTS = os.path.join(EXAMPLES, "en", "facts.json")
GALLERY = os.path.join(ROOT, "skills", "claude-wrapped", "gallery")
CSP = ("""<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; """
       """style-src 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; img-src data:; """
       """base-uri 'none'; form-action 'none'">""")


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def write(path, text):
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


def run(script, *args):
    return subprocess.run([sys.executable, "-I", os.path.join(SCRIPTS, script), *args], capture_output=True, text=True, encoding="utf-8")


def entry(uuid, ts, kind, content, **extra):
    e = {"uuid": uuid, "timestamp": ts, "type": kind, "sessionId": "s1", "cwd": "/home/ada/recipes-app", "message": {"content": content}}
    e["message"].update(extra.pop("message", {}))
    e.update(extra)
    return json.dumps(e, separators=(",", ":"))  # compact, like real transcripts


def fake_claude_dir(root):
    proj = os.path.join(root, "projects", "-home-ada-recipes-app")
    os.makedirs(proj)
    lines = [
        entry("u1", "2025-03-04T09:00:00.000Z", "user", "make the recipe list sortable"),
        entry("a1", "2025-03-04T09:01:00.000Z", "assistant", [
            {"type": "tool_use", "id": "t1", "name": "Edit", "input": {"file_path": "/home/ada/recipes-app/app.py", "new_string": "a\nb\nc"}},
            {"type": "tool_use", "id": "t2", "name": "Bash", "input": {"command": "git commit -m 'sort recipes'"}},
            {"type": "tool_use", "id": "t3", "name": "Skill", "input": {"skill": "superpowers:brainstorming"}},
            {"type": "tool_use", "id": "t4", "name": "mcp__github__create_issue", "input": {}},
            {"type": "tool_use", "id": "t5", "name": "mcp__ccd_turn__update_plan", "input": {}}],
            message={"id": "m1", "model": "claude-opus-4-8", "usage": {"input_tokens": 100, "output_tokens": 2000}}),
        entry("a2", "2025-03-04T09:02:00.000Z", "assistant", [], message={"id": "m2", "model": "claude-opus-5-5", "usage": {
            "input_tokens": 1000, "cache_read_input_tokens": 1_000_000, "cache_creation_input_tokens": 20_000, "output_tokens": 1000,
            "cache_creation": {"ephemeral_5m_input_tokens": 10_000, "ephemeral_1h_input_tokens": 10_000}, "speed": "fast"}}),
        entry("a3", "2025-03-04T09:03:00.000Z", "assistant", [], message={"id": "m3", "model": "claude-haiku-5-5", "usage": {
            "input_tokens": 150_000, "output_tokens": 1000}}),  # a prompt over 100k tokens: Haiku 5.5's higher tier
        entry("a4", "2025-03-04T09:04:00.000Z", "assistant", [], message={"id": "m4", "model": "claude-nova-1", "usage": {
            "input_tokens": 50_000, "output_tokens": 0}}),  # no price known for this model
        entry("u2", "2025-03-04T09:05:00.000Z", "user", "continue"),
        entry("u2", "2025-03-04T09:05:00.000Z", "user", "continue"),  # resumed sessions copy history: must count once
        entry("u3", "2025-03-05T22:10:00.000Z", "user", "merci, parfait"),
        entry("u4", "2025-12-25T10:00:00.000Z", "user", "y"),
        entry("u5", "2025-12-25T10:02:00.000Z", "user", "can you fix this asap"),
    ]
    with open(os.path.join(proj, "s1.jsonl"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")


class Pipeline(unittest.TestCase):
    def test_analyze_then_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            cd = os.path.join(tmp, ".claude")
            fake_claude_dir(cd)
            facts, page = os.path.join(tmp, "facts.json"), os.path.join(tmp, "page.html")
            r = run("analyze.py", facts, "--claude-dir", cd, "--year", "2025", "--prompts", os.path.join(tmp, "p.jsonl"))
            self.assertEqual(r.returncode, 0, r.stderr)
            f = json.loads(read(facts))
            self.assertEqual(f["prompts"], 5)
            self.assertEqual((f["commits"], f["lines_written"], f["skills_runs"]), (1, 3, 1))
            self.assertEqual(f["langs"], [["Python", 1]])
            self.assertEqual(f["models"][0]["name"], "Opus 4.8")
            self.assertEqual(f["projects"][0]["name"], "recipes-app")
            self.assertEqual(f["polite"], 1)
            self.assertEqual(f["mcp"], [["github", 1]])  # the desktop app's ccd_* servers are not connectors
            self.assertEqual((f["best_streak"], f["best_streak_from"]), (2, "2025-03-04"))
            # ready-made gems
            self.assertEqual(f["longest_break"], {"days": 294, "after": "2025-03-05", "back": "2025-12-25"})
            self.assertEqual(f["busiest_week"], {"from": "2025-03-03", "prompts": 3})
            self.assertIn(["can you", 1], f["openers"])
            self.assertEqual(f["urgent"], 1)
            self.assertEqual(f["special_days"], [{"day": "2025-12-25", "what": "christmas", "prompts": 2}])
            self.assertEqual(f["one_char_prompts"], [["y", 1]])
            self.assertEqual(f["prompt_langs"], {"en": 2})
            # API prices: Opus 4.8 0.0505 + Opus 5.5 fast (5m and 1h cache writes) 0.708 + Haiku 5.5 over 100k 0.0775
            self.assertEqual(f["api_cost_usd"], 0.84)
            self.assertEqual(f["api_cost_unpriced"], 0.041)  # 50,000 of 1,225,100 tokens
            # series for the slide kit
            self.assertEqual(len(f["by_day"]), 365)
            self.assertEqual((f["by_day"][62], f["by_day"][63], f["by_day"][358], sum(f["by_day"])), (2, 1, 2, 5))  # 4 Mar, 5 Mar, 25 Dec
            self.assertEqual([sum(r) for r in f["week_hours"]], f["by_weekday"])
            self.assertEqual([sum(c) for c in zip(*f["week_hours"])], f["by_hour"])
            self.assertEqual([m for m, _ in f["api_cost_by_model"]], ["Opus 5.5", "Haiku 5.5", "Opus 4.8"])
            for (_, usd), want in zip(f["api_cost_by_model"], (0.708, 0.0775, 0.0505)):
                self.assertAlmostEqual(usd, want, delta=.01)
            self.assertEqual((f["projects"][0]["first"], f["projects"][0]["last"]), ("2025-03-04", "2025-12-25"))
            r = run("build.py", facts, "--out", page)
            self.assertEqual(r.returncode, 0, r.stderr)
            html = read(page)
            self.assertNotIn("{{", html)
            self.assertNotIn('data-id="club"', html)  # one command is not a shelf: the slide drops
            for sid in ("months", "streak", "connectors", "cost"):  # one month, a two-day streak, no connector, under a dollar
                self.assertNotIn(f'data-id="{sid}"', html)
            self.assertIn("recipes-app", html)

    def test_demo_with_story_and_custom_slides(self):
        for lang, intro in (("fr", "Camille, installe-toi bien."), ("en", "Sam, get comfy.")):
            with self.subTest(lang=lang), tempfile.TemporaryDirectory() as tmp:
                ex, page = os.path.join(EXAMPLES, lang), os.path.join(tmp, "demo.html")
                r = run("build.py", os.path.join(ex, "facts.json"), "--lang", lang, "--story", os.path.join(ex, "story.json"),
                        "--custom", os.path.join(ex, "custom.html"), "--out", page)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertNotIn("same colour", r.stderr)
                html = read(page)
                self.assertIn(CSP, html.splitlines()[4])  # before the font links, so it covers them
                self.assertNotIn("{{", html)
                self.assertEqual(len(re.findall(r'<section class="s"', html)), 26)
                self.assertIn('data-id="cost"', html)
                self.assertIn(">Notion<", html)  # plugin_productivity_notion, under a readable name
                self.assertNotIn("0f1e2d3c", html)  # a connector known only by its id is left out
                self.assertIn(intro, html)
                self.assertIn(f'<html lang="{lang}">', html)
                self.assertIn('data-after="hour"', html)
                if lang == "en":  # the English persona writes in English: any accent left is untranslated interface text
                    self.assertIsNone(re.search(r"[àâçéèêëîïôûùüœ]", html))

    def test_cost_against_anthropic_average(self):
        f = json.loads(read(os.path.join(EXAMPLES, "en", "facts.json")))
        for per_day, unpriced, want, unwanted in (
                (40, 0, ["$40", "3.1× the average", "More than 90% of them."], []),
                (20, 0, ["1.5× the average"], ["More than 90%"]),
                (13, 0, ["Right on the average"], []),
                (6, 0, ["$6.00", "Below the average", "$13 a day"], []),
                (20, .5, [], ['data-id="cost"'])):  # half the tokens have no price: no slide
            with self.subTest(per_day=per_day, unpriced=unpriced), tempfile.TemporaryDirectory() as tmp:
                f.update(api_cost_usd=per_day * f["days_active"], api_cost_unpriced=unpriced)
                facts, page = os.path.join(tmp, "facts.json"), os.path.join(tmp, "page.html")
                with open(facts, "w", encoding="utf-8") as fh:
                    json.dump(f, fh)
                r = run("build.py", facts, "--lang", "en", "--out", page)
                self.assertEqual(r.returncode, 0, r.stderr)
                html = read(page)
                for s in want:
                    self.assertTrue(s in html, f"missing {s!r}")  # not assertIn: it would print the whole page
                for s in unwanted:
                    self.assertFalse(s in html, f"unexpected {s!r}")

    def test_leap_year(self):
        with tempfile.TemporaryDirectory() as tmp:
            proj = os.path.join(tmp, ".claude", "projects", "-home-ada-leap")
            os.makedirs(proj)
            with open(os.path.join(proj, "s1.jsonl"), "w", encoding="utf-8") as fh:
                fh.write(entry("u1", "2024-02-29T12:00:00.000Z", "user", "one more day this year") + "\n")
            facts = os.path.join(tmp, "facts.json")
            r = run("analyze.py", facts, "--claude-dir", os.path.join(tmp, ".claude"), "--year", "2024")
            self.assertEqual(r.returncode, 0, r.stderr)
            by_day = json.loads(read(facts))["by_day"]
            self.assertEqual((len(by_day), by_day[59]), (366, 1))

    def test_old_facts_still_build(self):
        f = json.loads(read(os.path.join(EXAMPLES, "en", "facts.json")))
        for k in ("by_day", "week_hours", "api_cost_by_model"):
            f.pop(k, None)
        for p in f["projects"]:
            p.pop("last", None)
        with tempfile.TemporaryDirectory() as tmp:
            facts = os.path.join(tmp, "facts.json")
            with open(facts, "w", encoding="utf-8") as fh:
                json.dump(f, fh)
            r = run("build.py", facts, "--lang", "en", "--out", os.path.join(tmp, "page.html"))
            self.assertEqual(r.returncode, 0, r.stderr)

    GOOD = ('<section class="s" data-after="hour" data-c="pink" data-bg="side" data-dur="2600" aria-label="Your magic words">'
            '<p class="x p" data-in="0">continue</p>{extra}</section>\n')

    def check(self, tmp, text):
        path = os.path.join(tmp, "custom.html")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
        return run("build.py", "--check", path)

    def test_check_custom_slides(self):
        good, g = self.GOOD.format(extra=""), lambda extra: self.GOOD.format(extra=extra)
        svg = "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg'%3E%3C/svg%3E"
        for name, text, code, said in (
                ("demo slides", read(os.path.join(EXAMPLES, "en", "custom.html")), 0, None),
                ("empty file", "", 0, None),
                ("no data-dur", good.replace(' data-dur="2600"', ""), 1, "Your magic words: data-dur"),
                ("unknown data-after", good.replace('"hour"', '"nope"'), 1, "Your magic words"),
                ("id taken by the template", g('<div id="hist"></div>'), 1, "Your magic words"),
                ("fetch", g('<script>fetch("x")</script>'), 1, "Your magic words"),
                ("remote image", g('<img src="https://evil.example/a.png" alt="">'), 1, "Your magic words"),
                ("protocol-relative image", g('<img src="//evil.example/a.png" alt="">'), 1, "Your magic words"),
                ("remote css image", g('<div style="background:url(//evil.example/a.png)"></div>'), 1, "Your magic words"),
                ("iframe", g("<iframe></iframe>"), 1, "Your magic words"),
                ("socket in a handler", g("<button type=\"button\" onclick=\"new WebSocket('x')\">go</button>"), 1, "Your magic words"),
                ("comment in a script", g('<script>// fill the bars\ndocument.querySelectorAll(".x")</script>'), 0, None),
                ("code commented out", g("<script>//console.log(x)\n//x.forEach(f)\n</script>"), 0, None),
                ("svg namespace", g('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1 1"></svg>'), 0, None),
                ("data: svg", g(f'<div style="background:url(&quot;{svg}&quot;)"></div>'), 0, None),
                ("api names in the text", g('<p class="p">Your WebSocket server, and a fetch (then parse) loop</p>'), 0, None),
                ("good data-items", g("<div class=\"cloud\" data-items='[[\"Rust\", 3], [\"Go\", 1.5]]'></div>"), 0, None),
                ("data-items in double quotes", g('<div class="shelf" data-items="[["git", 9]]"></div>'), 1, "Your magic words: data-items"),
                ("data-items not pairs", g("<div class=\"cloud\" data-items='[\"Rust\"]'></div>"), 1, "data-items"),
                ("NaN in data-items", g("<div class=\"cloud\" data-items='[[\"Rust\", NaN]]'></div>"), 1, "data-items"),
                ("ip url", g('<img src="http://127.0.0.1:8000/a.png" alt="">'), 1, "Your magic words"),
                ("localhost url", g('<img src="//localhost:8000/a.png" alt="">'), 1, "Your magic words"),
                ("peer connection", g("<script>new RTCPeerConnection()</script>"), 1, "Your magic words"),
                ("year numbers", g("<div class=\"yeargrid\" data-items='[0, 3, 1.5]'></div>"), 0, None),
                ("year not numbers", g("<div class=\"yeargrid\" data-items='[[\"a\", 1]]'></div>"), 1, "data-items"),
                ("year from a slot", g('<div class="yeargrid" data-items="{{by_day_json}}"></div>'), 0, None),
                ("heat grid", g(f"<div class=\"heat\" data-items='{json.dumps([[0] * 24] * 7)}'></div>"), 0, None),
                ("heat short row", g(f"<div class=\"heat\" data-items='{json.dumps([[0] * 23] * 7)}'></div>"), 1, "7 rows of 24"),
                ("metro dates", g("<div class=\"metro\" data-items='[[\"studio-site\", \"2026-01-05\"]]'></div>"), 0, None),
                ("metro bad date", g("<div class=\"metro\" data-items='[[\"studio-site\", \"Jan 5\"]]'></div>"), 1, "data-items"),
                ("vs two", g("<div class=\"vs\" data-items='[[\"Sundays\", 623], [\"Mondays\", 311]]'></div>"), 0, None),
                ("vs three", g("<div class=\"vs\" data-items='[[\"a\", 1], [\"b\", 2], [\"c\", 3]]'></div>"), 1, "exactly two"),
                ("vs negative", g("<div class=\"vs\" data-items='[[\"a\", -1], [\"b\", 2]]'></div>"), 1, "exactly two"),
                ("marks", g("<div class=\"yeargrid\" data-items='[1]' data-marks='[[\"glow\", \"2026-09-14\", \"2026-10-17\", \"34 days\"]]'></div>"), 0, None),
                ("bad mark kind", g("<div class=\"yeargrid\" data-items='[1]' data-marks='[[\"shine\", \"2026-09-14\", \"2026-10-17\", \"x\"]]'></div>"), 1, "data-marks"),
                ("script after the slides", good + '<script>fetch("https://evil.example")</script>', 1, "outside"),
                ("iframe before the slides", "<iframe></iframe>" + good, 1, "outside"),
                ("nested section", g('<section class="s"></section><div id="hist"></div>'), 1, "outside"),
                ("draft commented out", "<!-- " + good.replace(' data-dur="2600"', "") + " -->\n" + good, 0, None)):
            with self.subTest(name), tempfile.TemporaryDirectory() as tmp:
                r = self.check(tmp, text)
                self.assertEqual(r.returncode, code, r.stdout + r.stderr)
                if code == 0:
                    self.assertTrue(r.stdout.strip().endswith(": ok"), r.stdout)
                else:
                    self.assertIn(said, r.stderr)

    def test_gallery_build(self):
        one = self.GOOD.format(extra="")
        with tempfile.TemporaryDirectory() as tmp:
            g, page = os.path.join(tmp, "g"), os.path.join(tmp, "show.html")
            os.makedirs(g)
            build = lambda *more: run("build.py", EN_FACTS, "--lang", "en", "--gallery", g, "--out", page, *more)
            write(os.path.join(g, "b.html"), one.replace("Your magic words", "Second"))
            write(os.path.join(g, "a.html"), "<!--\nshape: a word\n-->\n" + one.replace("Your magic words", "First"))
            r = build()
            self.assertEqual(r.returncode, 0, r.stderr)
            html = read(page)
            self.assertEqual(len(re.findall(r'<section class="s"', html)), 2)
            self.assertLess(html.index('aria-label="First"'), html.index('aria-label="Second"'))
            self.assertIsNone(re.search(r"<section[^>]*\bdata-id=", html), "a universal slide is left")
            self.assertIn(CSP, html.splitlines()[4])
            self.assertEqual(build("--custom", os.path.join(g, "a.html")).returncode, 1)
            write(os.path.join(g, "c.html"), one + one)
            r = build()
            self.assertEqual(r.returncode, 1, r.stdout)
            self.assertIn("c.html", r.stderr)
            self.assertIn("exactly one", r.stderr)
            write(os.path.join(g, "c.html"), one.replace(' data-dur="2600"', ""))
            r = build()
            self.assertEqual(r.returncode, 1, r.stdout)
            self.assertIn("Your magic words", r.stderr)
            for f in os.listdir(g):
                os.remove(os.path.join(g, f))
            r = build()
            self.assertEqual(r.returncode, 1, r.stdout)
            self.assertIn("no .html file", r.stderr)

    def test_day_and_week_slots(self):
        f = json.loads(read(EN_FACTS))
        custom = self.GOOD.format(extra='<div class="x" data-items="{{by_day_json}}"></div><div class="x" data-items="{{week_hours_json}}"></div>')
        with tempfile.TemporaryDirectory() as tmp:
            c, page, facts = os.path.join(tmp, "custom.html"), os.path.join(tmp, "page.html"), os.path.join(tmp, "facts.json")
            write(c, custom)
            r = run("build.py", EN_FACTS, "--lang", "en", "--custom", c, "--out", page)
            self.assertEqual(r.returncode, 0, r.stderr)
            html = read(page)
            self.assertTrue('data-items="[0, 0, 0, 0, 12,' in html, "by_day")
            self.assertTrue('data-items="[[3, 1, 1, 0,' in html, "week_hours")
            f.pop("by_day"), f.pop("week_hours")
            write(facts, json.dumps(f))
            r = run("build.py", facts, "--lang", "en", "--custom", c, "--out", page)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(read(page).count('data-items="[]"'), 2)

    def test_gallery_examples(self):
        files = sorted(f for f in os.listdir(GALLERY) if f.endswith(".html"))
        index, colours = read(os.path.join(GALLERY, "README.md")), []
        self.assertTrue(files)
        for f in files:
            with self.subTest(f):
                text = read(os.path.join(GALLERY, f))
                head = re.match(r"\s*<!--(.*?)-->", text, re.S)
                self.assertTrue(head, "starts with a header comment")
                for k in ("shape:", "components:", "composition:", "facts:", "author:"):
                    self.assertIn(k, head.group(1))
                self.assertEqual(len(re.findall(r"<section\b", text)), 1)
                self.assertIn(f"({f})", index, "README.md links it")
                colours.append(re.search(r'<section[^>]*data-c="(\w+)"', text).group(1))
        same = [(a, b) for a, b, x, y in zip(files, files[1:], colours, colours[1:]) if x == y]
        self.assertEqual(same, [], "neighbours in the showroom share a colour")
        r = run("build.py", "--check", *[os.path.join(GALLERY, f) for f in files])
        self.assertEqual(r.returncode, 0, r.stderr)
        with tempfile.TemporaryDirectory() as tmp:
            page = os.path.join(tmp, "show.html")
            r = run("build.py", EN_FACTS, "--lang", "en", "--gallery", GALLERY, "--out", page)
            self.assertEqual(r.returncode, 0, r.stderr)
            html = read(page)
            self.assertEqual(len(re.findall(r'<section class="s"', html)), len(files))
            self.assertIsNone(re.search(r"<section[^>]*\bdata-id=", html), "a universal slide is left")

    def test_kit_classes_exist(self):
        skill = os.path.join(ROOT, "skills", "claude-wrapped")
        tpl, docs = read(os.path.join(skill, "assets", "template.html")), read(os.path.join(skill, "references", "slides.md"))
        gallery = os.path.join(skill, "gallery")
        html = "".join(re.findall(r"```html\n(.*?)```", docs, re.S))
        if os.path.isdir(gallery):
            html += "".join(read(os.path.join(gallery, f)) for f in sorted(os.listdir(gallery)) if f.endswith(".html"))
        used = {c for v in re.findall(r'class="([^"]*)"', html) if "{{" not in v for c in v.split()}
        missing = sorted(c for c in used if not re.search(r"\." + re.escape(c) + r"(?![\w-])", tpl))
        self.assertEqual(missing, [], "classes used in slides.md or the gallery that the template doesn't have")

    def test_gallery_covers_the_kit(self):
        gallery = os.path.join(ROOT, "skills", "claude-wrapped", "gallery")
        heads = [re.match(r"<!--(.*?)-->", read(os.path.join(gallery, f)), re.S).group(1)
                 for f in sorted(os.listdir(gallery)) if f.endswith(".html")]
        field = lambda key: {v.strip() for h in heads for line in h.splitlines() if line.startswith(key + ":")
                             for v in line[len(key) + 1:].split(",")}
        kit = {"receipt", "vs", "flap", "scratch", "yeargrid", "heat", "clock", "metro", "gauge", "dots", "badge", "marquee"}
        compositions = {"question-answer", "versus", "reveal", "full-screen", "countdown", "collection"}
        self.assertEqual(sorted(kit - field("components")), [], "components with no gallery example")
        self.assertEqual(sorted(compositions - field("composition")), [], "compositions with no gallery example")

    def test_skill_description_stays_short(self):
        skill = read(os.path.join(ROOT, "skills", "claude-wrapped", "SKILL.md"))
        desc = re.search(r"^description: (.*)$", skill, re.M).group(1)
        self.assertLessEqual(len(desc), 874, "the description is what Claude reads to pick the skill: keep it short")
        self.assertTrue("gallery/" in skill, "SKILL.md points the agent to the gallery")

    def test_kit_vars_do_not_shadow_the_theme(self):
        # an inline --f on an element would replace the page font for everything inside it
        tpl = read(os.path.join(ROOT, "skills", "claude-wrapped", "assets", "template.html"))
        theme = set(re.findall(r"(--[\w-]+):", "".join(re.findall(r"(?::root|body\[data-c=\w+\])\{([^}]*)\}", tpl))))
        self.assertTrue({"--f", "--a", "--bg"} <= theme, theme)
        inline = set(re.findall(r"setProperty\('(--[\w-]+)'", tpl))
        for style in re.findall(r"""style=["'`]([^"'`]*)""", tpl):
            inline |= set(re.findall(r"(--[\w-]+):", style))
        self.assertEqual(sorted(inline & theme), [], "the engine sets a theme variable inline")

    def test_check_needs_a_file(self):
        r = run("build.py", "--check")
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("usage", r.stderr)

    def test_cost_by_model_leaves_out_models_unused_this_year(self):
        with tempfile.TemporaryDirectory() as tmp:
            cd = os.path.join(tmp, ".claude")
            fake_claude_dir(cd)
            sc = {"lastComputedDate": "2025-03-01", "dailyActivity": [],  # Sonnet 4.5 only in 2024: all-time totals, share 0
                  "dailyModelTokens": [{"date": "2024-06-01", "tokensByModel": {"claude-sonnet-4-5-20250929": 1000}},
                                       {"date": "2025-02-01", "tokensByModel": {"claude-opus-4-8": 500}}],
                  "modelUsage": {"claude-sonnet-4-5-20250929": {"inputTokens": 1000, "outputTokens": 100},
                                 "claude-opus-4-8": {"inputTokens": 500, "outputTokens": 50}}}
            with open(os.path.join(cd, "stats-cache.json"), "w", encoding="utf-8") as fh:
                json.dump(sc, fh)
            facts = os.path.join(tmp, "facts.json")
            r = run("analyze.py", facts, "--claude-dir", cd, "--year", "2025", "--prompts", os.path.join(tmp, "p.jsonl"))
            self.assertEqual(r.returncode, 0, r.stderr)
            rows = json.loads(read(facts))["api_cost_by_model"]
            self.assertNotIn("Sonnet 4.5", [k for k, _ in rows], rows)
            self.assertTrue(all(v > 0 for _, v in rows), rows)

    def test_build_stops_on_bad_custom(self):
        with tempfile.TemporaryDirectory() as tmp:
            custom = os.path.join(tmp, "custom.html")
            with open(custom, "w", encoding="utf-8") as fh:
                fh.write(self.GOOD.format(extra="").replace(' data-dur="2600"', ""))
            r = run("build.py", os.path.join(EXAMPLES, "en", "facts.json"), "--lang", "en", "--custom", custom,
                    "--out", os.path.join(tmp, "page.html"))
            self.assertEqual(r.returncode, 1, r.stdout)
            self.assertIn("Your magic words", r.stderr)
            self.assertFalse(os.path.exists(os.path.join(tmp, "page.html")))

    def test_check_warns_on_hidden_components(self):
        # a kit component plays when the .x[data-in] it carries or sits in enters; outside one it stays blank
        g = lambda extra: self.GOOD.format(extra=extra)
        for name, extra, hidden in (
                ("bare dots", '<div class="dots" data-pct="94"></div>', "dots"),
                ("dots with data-in", '<div class="x dots" data-in="0" data-pct="94"></div>', None),
                ("receipt inside a step", "<div class=\"x\" data-in=\"0\"><img src=\"data:,\" alt=\"\"><div class=\"receipt\" data-items='[[\"a\", 1]]'></div></div>", None),
                ("gauge after a closed step", '<div class="x" data-in="0"><p class="p">a</p></div><div class="gauge" data-value="1"></div>', "gauge"),
                ("bare scratch", '<button class="scratch" type="button" aria-label="Scratch"><b>1</b></button>', "scratch"),
                ("marquee runs on its own", '<div class="marquee" data-word="go"></div>', None)):
            with self.subTest(name), tempfile.TemporaryDirectory() as tmp:
                r = self.check(tmp, g(extra))
                self.assertEqual(r.returncode, 0, r.stderr)
                if hidden:
                    self.assertIn(f"Your magic words: .{hidden} has no data-in", r.stderr)
                else:
                    self.assertNotIn("has no data-in", r.stderr)

    def test_component_snippets_play(self):
        # the agent copies these snippets: each must show once its step starts
        doc = read(os.path.join(ROOT, "skills", "claude-wrapped", "references", "slides.md"))
        blocks = [b for b in re.findall(r"```html\n(.*?)```", doc, re.S) if "<section" not in b]
        text = "".join(f'<section class="s" data-after="hour" data-c="pink" data-dur="0" aria-label="snippet {n}">{b}</section>\n'
                       for n, b in enumerate(blocks, 1))
        with tempfile.TemporaryDirectory() as tmp:
            r = self.check(tmp, text)
        self.assertGreater(len(blocks), 20)
        self.assertNotIn("has no data-in", r.stderr)

    def test_components_by_class(self):
        extra = ('<section class="s" data-after="club" data-c="lime" data-bg="dim" data-dur="0" aria-label="Second shelf">'
                 '<div class="x" data-in="0"><div class="shelf" tabindex="0" aria-label="Your tapes" data-items=\'[["git", 9], ["npm", 4]]\'></div>'
                 '<div class="look"><button class="ic" type="button" data-shelf="-1" aria-label="Left">&lt;</button>'
                 '<button class="ic" type="button" data-shelf="1" aria-label="Right">&gt;</button></div>'
                 '<div class="cloud" aria-hidden="true" data-items=\'[["Rust", 3]]\'></div></div></section>\n')
        with tempfile.TemporaryDirectory() as tmp:
            custom, page = os.path.join(tmp, "custom.html"), os.path.join(tmp, "page.html")
            with open(custom, "w", encoding="utf-8") as fh:
                fh.write(read(os.path.join(EXAMPLES, "en", "custom.html")) + extra)
            r = run("build.py", os.path.join(EXAMPLES, "en", "facts.json"), "--lang", "en", "--custom", custom, "--out", page)
            self.assertEqual(r.returncode, 0, r.stderr)
            html = read(page)
            ids = re.findall(r'(?<![\w-])id="([^"]+)"', html)
            self.assertEqual(len(ids), len(set(ids)), "duplicate ids")
            self.assertTrue(re.search(r'<div class="shelf"[^>]*data-items="\[\[&quot;git&quot;', html), "the club's shelf reads data-items")
            for i in ("shelf", "tapes", "cloud", "tiles", "flo", "ext"):
                self.assertNotIn(i, ids, f'id="{i}" is still there')

    def test_languages_have_the_same_keys(self):
        d = os.path.join(ROOT, "skills", "claude-wrapped", "assets", "i18n")
        keys = lambda x: {k + "." + s for k, v in x.items() for s in (keys(v) if isinstance(v, dict) else [""])}
        files = {f: keys(json.loads(read(os.path.join(d, f)))) for f in os.listdir(d)}
        ref = files.pop("fr.json")
        for f, k in files.items():
            self.assertEqual(k ^ ref, set(), f"{f} differs from fr.json")

    def test_unknown_language_is_a_clear_error(self):
        r = run("build.py", os.path.join(EXAMPLES, "fr", "facts.json"), "--lang", "xx", "--list")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("available: en, fr", r.stderr)

    def test_no_data_is_a_clear_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = run("analyze.py", os.path.join(tmp, "f.json"), "--claude-dir", tmp)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("No Claude Code data", r.stderr)


if __name__ == "__main__":
    unittest.main()
