<p align="center">
  <img src="docs/hero.webp" alt="Five screens of a Claude Wrapped story: the year's cost at API prices, the peak hour, the number one model card, the terminal video store and the summary poster" width="100%">
</p>

<h1 align="center">Claude Wrapped</h1>

<p align="center">
  Your year with Claude Code, told as a Spotify&nbsp;Wrapped–style story.<br>
  <a href="https://zawnia.github.io/claude-wrapped/en/"><b>See the live demo</b></a> (a fictional user, also <a href="https://zawnia.github.io/claude-wrapped/">in French</a>) · <a href="README.fr.md">Lire en français</a>
</p>

<p align="center">
  <a href="https://github.com/Zawnia/claude-wrapped/actions/workflows/ci.yml"><img src="https://github.com/Zawnia/claude-wrapped/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-d2f55a" alt="MIT license"></a>
  <img src="https://img.shields.io/badge/Claude%20Code-skill-a396ff" alt="Claude Code skill">
  <img src="https://img.shields.io/badge/python-3.10%2B-62eadf" alt="Python 3.10+">
</p>

---

**Claude Wrapped** is a [Claude Code](https://code.claude.com) skill. Ask Claude for your Wrapped and it will:
- read your local Claude Code history;
- find what makes your year yours;
- hand you a single HTML page to tap through, like the stories on your phone.

Everyone gets the classics: how many minutes, your peak hour, your top projects, your favourite models. Then Claude digs for the details only you have and writes a few slides just for you. That could be the word you typed 41 times, the file you never let go of, or the prompt you sent at 02:47.

Browse every component in the [slide gallery](https://zawnia.github.io/claude-wrapped/gallery/).

<p align="center">
  <img src="docs/yours.webp" alt="Three custom slides: the latest prompt of the year, the user's magic words and the file they never let go" width="100%"><br>
  <sub>Three slides Claude wrote for the demo user from their own history.</sub>
</p>

## What's in the story

| | |
|---|---|
| **The numbers** | Tokens exchanged, what your year would have cost at API prices next to the average Anthropic publishes, time spent with Claude (wall-clock and summed across parallel sessions), your busiest day |
| **Your rhythm** | Your first prompt of the year typed back to you, your peak hour on an interactive histogram, your year month by month, your longest streak |
| **Your craft** | The languages you touched, your top 5, lines written, files changed, commits and pull requests, the skills you ran, the connectors Claude called |
| **Your status** | "Conductor", "Night owl", "Skill collector"… picked from how you actually work |
| **Your projects** | All your projects as a mosaic, a countdown to your number one, generated cover art for each |
| **Your space** | Your most-run shell commands as VHS tapes on a video-store shelf you can browse |
| **Your models** | A booster pack to open and five collectible cards to flip, one per favourite model |
| **Your slides** | 2 to 4 custom slides about your own quirks, written by Claude from your data |
| **The poster** | A summary card with a "copy" button, ready to share |

<p align="center">
  <img src="docs/year.webp" alt="Four universal slides: the year month by month, the longest streak, the languages touched and the cover of the favourite project" width="100%"><br>
  <sub>A few of the universal slides: your year month by month, your longest streak, your languages and your favourite project's cover.</sub>
</p>

It works on a phone (tap, swipe, long-press to pause) and on a laptop (arrows, space, `P`). It respects reduced-motion settings and fits in one self-contained file.

The story comes in **English** and **French**: Claude writes it in the language you talk to it in.

## Install

You need [Claude Code](https://code.claude.com) and Python 3.10 or later. There is nothing else to install.

**As a plugin (recommended).** In Claude Code:

```
/plugin marketplace add Zawnia/claude-wrapped
/plugin install wrapped@claude-wrapped
```

**Or copy the skill folder** into your personal skills:

```bash
git clone https://github.com/Zawnia/claude-wrapped
mkdir -p ~/.claude/skills && cp -r claude-wrapped/skills/claude-wrapped ~/.claude/skills/
```

```powershell
# Windows
git clone https://github.com/Zawnia/claude-wrapped
New-Item -ItemType Directory -Force "$env:USERPROFILE\.claude\skills" | Out-Null
Copy-Item -Recurse claude-wrapped\skills\claude-wrapped "$env:USERPROFILE\.claude\skills\"
```

## Use

Open Claude Code in any folder and ask:

> Make my Claude Wrapped

or « Fais mon Claude Wrapped ». You can also call the skill directly with `/wrapped:claude-wrapped`, or `/claude-wrapped` if you copied the folder.

Claude then:
1. Crunches your history. It takes a minute or two on a big one.
2. Asks you one round of questions: your first name, which of the gems it found you want in the story, and whether you plan to share the page.
3. Writes your custom slides, builds the page, checks it on phone and desktop sizes, and hands you `claude-wrapped-2026.html`.

Want last year's? Ask for "my Claude Wrapped 2025". Making one for a friend? Copy their `.claude` folder somewhere and point Claude at it.

## Privacy

- **Everything runs on your machine.** The scripts use the Python standard library only and make no network calls. Your data is never uploaded anywhere.
- **The page is a plain HTML file.** It loads one web font from Google Fonts, and that's it.
- **The page can't load or send anything in the background.** A Content-Security-Policy blocks every request except the web font.
- **The page shows your first prompt word for word and your project names.** Before you share it, Claude asks whether anything should be hidden, such as a client name or a private path.
- **Claude deletes its working files when it's done.** These are the intermediate `facts.json` and `prompts.jsonl`, which contain your prompts.

## Under the hood

```
skills/claude-wrapped/
├── SKILL.md              what Claude follows, step by step
├── scripts/analyze.py    ~/.claude → facts.json (one year of stats + raw material for gems)
├── scripts/build.py      facts.json + story.json + custom.html → one standalone page
├── assets/template.html  the story engine, the design and the 23 universal slides
├── assets/i18n/          every text of the page, one JSON file per language
├── assets/prices.json    API prices per model, copied from pydantic/genai-prices
├── gallery/              example custom slides, one file each, by fact shape
└── references/           how to write a custom slide, where to find gems
examples/                 the demo personas, one per language: facts, story overrides, custom slides
docs/                     the live demos
tests/                    end-to-end test on a synthetic ~/.claude
tools/update_prices.py    refreshes assets/prices.json (maintainers)
```

You can also run the scripts yourself:

```bash
python3 skills/claude-wrapped/scripts/analyze.py facts.json            # --year 2025, --claude-dir PATH, --prompts prompts.jsonl
python3 skills/claude-wrapped/scripts/build.py facts.json --list       # every text slot and its default value; --lang en|fr
python3 skills/claude-wrapped/scripts/build.py facts.json --lang en --story story.json --custom custom.html --out wrapped.html
python3 skills/claude-wrapped/scripts/build.py --check custom.html     # check custom slides alone; the build does it too
```

`story.json` overrides any text slot, hides slides (`"drop"`) and sets the back of the model cards. `custom.html` holds your extra slides. See [examples/](examples) for both, and [references/slides.md](skills/claude-wrapped/references/slides.md) for the slide kit.

### How the numbers are computed

- **Sources.** Transcripts in `~/.claude/projects`, deduplicated by message id, because resumed sessions copy their history. They are completed by `history.jsonl` and `stats-cache.json` for months whose transcripts were already purged.
- **Minutes.** Time inside a session counts as long as there is less than 15 minutes of silence between two events. The headline figure is wall-clock (overlaps between parallel sessions merged); the summed figure adds them up.
- **Peak parallel sessions.** The most sessions active within the same 5-minute window.
- **Languages.** File extensions of the files Claude edited or wrote. **Commits and PRs** are the `git commit` and `gh pr create` commands Claude ran.
- **Times.** In your machine's local time zone.
- **API cost.** Each message's tokens at the public price of its model: input, 5-minute and 1-hour cache writes, cache reads, output, fast mode. The prices are a copy of [pydantic/genai-prices](https://github.com/pydantic/genai-prices). The comparison is with the average Anthropic publishes for Claude Code in companies: about $13 per developer per active day, and under $30 for 90% of them ([source](https://code.claude.com/docs/en/costs)).

### Known limits

- **Purged transcripts.** Claude Code deletes transcripts after `cleanupPeriodDays` (30 days by default). For older months, prompts and tokens survive in other files, but minutes, tools and commands don't. To get a complete Wrapped next year, keep more history in `~/.claude/settings.json`:
  ```json
  { "cleanupPeriodDays": 400 }
  ```
- **Claude Code only.** Conversations on claude.ai are not included, unless you hand Claude your data export as a source of gems.
- **Pages for developers drop out for other profiles.** If you don't code, the slides about languages, commands and commits are skipped. Your story is shorter, and Claude makes up for it with more custom slides.

## Contributing

Issues and pull requests are welcome. Start with [CONTRIBUTING.md](CONTRIBUTING.md); what changed in each release is in [CHANGELOG.md](CHANGELOG.md).

The roadmap lives in the [issues](https://github.com/Zawnia/claude-wrapped/issues). Ideas, roughly in order:
- more gallery examples: one file each, anyone can add one;
- more gem detectors in `analyze.py`;
- more languages: one JSON file in [`assets/i18n/`](skills/claude-wrapped/assets/i18n);
- one day, comparisons with other users ("more tokens than 87% of developers"), if we find honest data for it. Until then, the cost slide compares you with the average Anthropic publishes.

## License

[MIT](LICENSE). Unofficial fan project, not affiliated with Anthropic or Spotify. Claude is a trademark of Anthropic; Spotify Wrapped is a trademark of Spotify.
