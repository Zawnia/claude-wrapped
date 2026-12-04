"""End-to-end check on a synthetic ~/.claude: analyze -> facts.json -> build -> page. Run: python -m unittest discover -s tests"""
import json, os, re, subprocess, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "skills", "claude-wrapped", "scripts")
EXAMPLES = os.path.join(ROOT, "examples")


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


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
            r = run("build.py", facts, "--out", page)
            self.assertEqual(r.returncode, 0, r.stderr)
            html = read(page)
            self.assertNotIn("{{", html)
            self.assertNotIn('data-id="club"', html)  # one command is not a shelf: the slide drops
            for sid in ("months", "streak", "connectors"):  # one month, a two-day streak, no connector
                self.assertNotIn(f'data-id="{sid}"', html)
            self.assertIn("recipes-app", html)

    def test_demo_with_story_and_custom_slides(self):
        for lang, intro in (("fr", "Camille, installe-toi bien."), ("en", "Sam, get comfy.")):
            with self.subTest(lang=lang), tempfile.TemporaryDirectory() as tmp:
                ex, page = os.path.join(EXAMPLES, lang), os.path.join(tmp, "demo.html")
                r = run("build.py", os.path.join(ex, "facts.json"), "--lang", lang, "--story", os.path.join(ex, "story.json"),
                        "--custom", os.path.join(ex, "custom.html"), "--out", page)
                self.assertEqual(r.returncode, 0, r.stderr)
                html = read(page)
                self.assertNotIn("{{", html)
                self.assertEqual(len(re.findall(r'<section class="s"', html)), 25)
                self.assertIn(">Notion<", html)  # plugin_productivity_notion, under a readable name
                self.assertNotIn("0f1e2d3c", html)  # a connector known only by its id is left out
                self.assertIn(intro, html)
                self.assertIn(f'<html lang="{lang}">', html)
                self.assertIn('data-after="hour"', html)
                if lang == "en":  # the English persona writes in English: any accent left is untranslated interface text
                    self.assertIsNone(re.search(r"[àâçéèêëîïôûùüœ]", html))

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
