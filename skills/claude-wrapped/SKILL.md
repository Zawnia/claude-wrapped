---
name: claude-wrapped
description: "Builds a personal, Spotify-Wrapped-style year in review of someone's Claude Code usage: a self-contained interactive HTML story (tap/swipe, counting numbers, collectible model cards, a video-store shelf of their shell commands) generated from local ~/.claude data (transcripts, history.jsonl, stats-cache.json). Universal slides that work for anyone (tokens, what the year would cost at API prices, first prompt, minutes, peak hour, months, longest streak, languages, status, projects, what shipped, skills, connectors, models, summary) plus custom slides written for that person from their own fun facts. Use when the user asks for their Claude Wrapped, a Claude Code year in review, « mon wrapped Claude », « bilan de mon année avec Claude », or wants one for a friend or for a past year. Not for the token cost of the current session, and not for team usage dashboards."
license: MIT
---

A vertical 9:19 story, one idea per screen, talking to the reader directly, in French (« tu ») or English. The engine, the design and the universal slides are fixed in `assets/template.html`. Your job: collect the data, find the person's gems, rewrite the texts where the defaults are flat, and write 2 to 4 custom slides.

## Files

| File | Role |
|---|---|
| `scripts/analyze.py` | Reads `~/.claude` and writes `facts.json`. Python 3.10+, stdlib only, everything stays local. `--prompts` also exports the deduplicated prompt corpus. |
| `scripts/build.py` | Merges template + `facts.json` + `story.json` + `custom.html` into one standalone page. `--list` prints every text slot with its default value and the slides that will be dropped. |
| `assets/template.html` | Engine, styles and universal slides. Texts are `{{slot}}` placeholders. |
| `assets/i18n/*.json` | Every text of the page, one file per language. |
| [references/slides.md](references/slides.md) | How to write a custom slide: which component and composition fit a fact's shape, skeleton, steps, themes, how to check it. |
| [gallery/](gallery/README.md) | Example custom slides, one file each, indexed by fact shape. |
| [references/gems.md](references/gems.md) | Where to find what makes this person unique, and the tact it takes. |

## Workflow

**1. Collect.** Work in a throwaway folder (`$W` below, e.g. a temp dir). Use `python` instead of `python3` on Windows. On a large history this takes 1 to 3 minutes; run it in the background.

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/analyze.py" "$W/facts.json" --prompts "$W/prompts.jsonl"   # --year 2025 for another year
python3 "${CLAUDE_SKILL_DIR}/scripts/build.py" "$W/facts.json" --lang en --list   # --lang fr (default) or en
```

- **When it exits with "No Claude Code data":**
  - the data lives elsewhere: pass `--claude-dir`, e.g. a colleague's copied `.claude` folder;
  - or the person only uses claude.ai: say so; this skill reads Claude Code data only.
- **What `--list` tells you:** what the page will say untouched, and which slides drop for lack of data. Slides drop when the person has fewer than 3 distinct skills, 8 commands, 3 projects or 3 active months, fewer than 2 named connectors, a best streak under 3 days, when no files were edited, and when the year comes to under a dollar at API prices or more than 20% of its tokens come from models with no known price. Non-developers get a shorter story: that is expected.

- **Language:** the language the user writes to you in, French or English. Pass the same `--lang` to every `build.py` call, and write `story.json` and the custom slides in that language.

**2. Read the numbers, dig for gems.** Read `facts.json` in full, then dig with [references/gems.md](references/gems.md). A gem earns a slide when it is true (recounted), specific to this person, and makes them smile or raises an eyebrow. Keep 2 to 4.

- **Where facts come from:** `facts.json`, the prompt corpus (`prompts.jsonl`), the user's memory or project files (CLAUDE.md, auto-memory, a project they name), or the user directly (« add a slide about my three hackathons »).
- **A classic fact**, one a universal slide already shows: keep that slide, and rewrite its copy in `story.json` if it is flat.
- **A unique fact**: name its shape, then take the component and the composition on its row of "Pick by fact shape" in [references/slides.md](references/slides.md). Look in `gallery/` for an example of that shape, reuse it or not, and write the slide.
- **A new metric** that `facts.json` lacks may be computed. Recount every number with a script.
- **Facts from memory or project files** go through the sharing question in step 3, like prompts and project names.

**3. Ask the user once**, using your question tool if you have one, otherwise in plain text:
- **First name** for the intro. `git_user` is often a handle; don't guess from it.
- **Gems**: the ones you picked, as a multiple choice, each with its number in one line.
- **Sharing**: whether the page will be shared. The first prompt is shown verbatim, project names are visible, and so are facts taken from memory or project files; offer to hide anything that should not leave the machine, such as client or employer names and private paths.

**4. Write `story.json`.** Only what differs from the defaults:

```json
{
  "name": "Camille",
  "club_line": "Entre deux <b>npm</b>, tu as surtout parlé à git&nbsp;: 2&#8239;104 fois.",
  "model_blurbs": {"Sonnet 5.5": "Ton binôme de la rentrée. Arrivé le 29 septembre, il a écrit plus d'un tiers de tout ce que Claude a produit pour toi."},
  "drop": ["busy"]
}
```

- **Which keys:**
  - any key printed by `--list` can be overridden;
  - `drop` removes universal slides;
  - `model_blurbs` sets the back of each model card.
- **Format:** values are HTML, so escape `<`, `&` and `"`.
- **What to rewrite:** at least `club_line` and the model blurbs, using what the data says about this person (their tools, projects, seasons). The defaults are accurate but generic.

**5. Write `custom.html`.** One `<section>` per gem. Place each with `data-after="<id>"` after the universal slide it fits best.

- **Start from the gallery:** open the example for the fact's shape in [gallery/](gallery/README.md), read it and adapt it. Every number and label becomes the user's own, recounted, and the copy is rewritten.
- **No example for that shape:** "Pick by fact shape" in [references/slides.md](references/slides.md) names the component and the composition, with a snippet for each.

**6. Build and check.**

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/build.py" "$W/facts.json" --lang en --story "$W/story.json" --custom "$W/custom.html" --out claude-wrapped-2026.html
```

- **The build checks `custom.html` first.** It stops with the list of problems to fix, such as a missing `aria-label`, an unknown `data-after`, an id the template already uses or a network call. It warns when a slide would land after the summary or shares its neighbour's colour, or when a component sits outside a step and would stay hidden. `build.py --check "$W/custom.html"` runs the check alone.
- **Serve it** over http (`python3 -m http.server`) rather than `file://`. Some preview browsers have no network on `file://`, so the Archivo font falls back.
- **Look at it** with whatever browser tool you have: every custom slide and a few universal ones.
  - Check a phone size (375×812) and a desktop size.
  - Nothing should overflow or get cut, and the console should be clean.
  - Recipe in [references/slides.md](references/slides.md).
  - With no browser tool, ask the user to open the page and tell you what looks off.

**7. Deliver and clean up.**
- **Deliver:** hand over the HTML file. It is self-contained and works offline, apart from the web font.
- **Before any publishing:** the page contains prompts and project names, so ask before publishing it anywhere.
- **Clean up:** delete `$W`, since `facts.json` and `prompts.jsonl` hold the prompts. Then say what is left.

## Universal slide ids

For `data-after` and `drop`, in story order:

`intro` `tokens` `cost` `first` `busy` `minutes` `hour` `months` `streak` `cloud` `langs` `status` `projects` `p3` `p2` `p1` `top-projects` `shipped` `skills` `connectors` `club` `models` `summary`

## Copy

- **Shape:**
  - one short sentence per idea;
  - a precise number beats an adjective;
  - talk to the reader: « tu » in French, « you » in English.
- **Tone:**
  - flatter and tease, never mock;
  - the humour comes from the data itself (« 311 fois pourquoi », « continue ×35 »).
- **Typography:** `build.py` formats numbers, dates and hours for the language. In what you write:
  - French: `&nbsp;` before `: ? !` and inside « », thousands as `2&#8239;104`, hours as `21h`;
  - English: thousands as `2,104`, hours as `9&nbsp;PM`, US spelling;
  - no all-caps labels.
- **Gender:** statuses and texts stay gender-neutral unless the person genders themselves.

## Known limits

- **Purged transcripts.** Claude Code deletes transcripts older than `cleanupPeriodDays` (30 days by default).
  - What fills the gap: earlier months come from `history.jsonl` (prompts) and `stats-cache.json` (tokens per model, prorated to the year when the cache spans several years).
  - What is lost: minutes, tools and commands for that period.
  - The summary note says so.
  - Suggest raising `cleanupPeriodDays` in `~/.claude/settings.json` for next year.
- **claude.ai not included.** claude.ai conversations are missing unless the user provides their data export; treat it as a gem source.
- **Languages.** French and English. Another language is one more file in `assets/i18n/`, copied from `en.json`.
- **Font.** It comes from Google Fonts; offline it falls back to Arial.
