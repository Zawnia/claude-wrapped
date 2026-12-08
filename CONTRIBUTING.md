# Contributing

Thanks for helping make Claude Wrapped better. This guide covers how the project is put together and how a change gets in.

## Ground rules

- **No personal data, ever.** Examples, tests and screenshots use the fictional persona in `examples/` or synthetic data built in the tests. Never commit a real `facts.json`, `prompts.jsonl`, transcript or wrapped page.
- **Standard library only.** The scripts must run on a fresh Python 3.10+ with nothing installed. The page must stay one self-contained HTML file, with Google Fonts as its only external request.
- **Small pull requests.** One issue, one branch, one PR. Open an issue first for anything bigger than a fix, so we can agree on the approach.

## Setup

```bash
git clone https://github.com/Zawnia/claude-wrapped
cd claude-wrapped
python -m unittest discover -s tests -v
```

To try a change on your own data without installing anything:

```bash
python skills/claude-wrapped/scripts/analyze.py /tmp/facts.json
python skills/claude-wrapped/scripts/build.py /tmp/facts.json --out /tmp/wrapped.html
python -m http.server --directory /tmp 8765   # then open http://localhost:8765/wrapped.html
```

To rebuild the demos after touching the template or the copy:

```bash
B=skills/claude-wrapped/scripts/build.py
python $B examples/fr/facts.json --lang fr --story examples/fr/story.json --custom examples/fr/custom.html --out docs/index.html
python $B examples/en/facts.json --lang en --story examples/en/story.json --custom examples/en/custom.html --out docs/en/index.html
python $B examples/en/facts.json --lang en --gallery skills/claude-wrapped/gallery --out docs/gallery/index.html
```

Custom slides must pass the check before a PR. The build runs it too, and stops on any problem:

```bash
python $B --check examples/fr/custom.html
python $B --check examples/en/custom.html
```

## Where things live

| Path | What to change there |
|---|---|
| `skills/claude-wrapped/scripts/analyze.py` | New facts read from `~/.claude`: new numbers, new gem detectors |
| `skills/claude-wrapped/scripts/build.py` | Default copy, rules for dropping slides, the status rules |
| `skills/claude-wrapped/assets/template.html` | The engine, styles and universal slides |
| `skills/claude-wrapped/assets/i18n/` | Every text of the page, one file per language |
| `skills/claude-wrapped/assets/prices.json` | API prices per model. Don't edit it by hand: run `python tools/update_prices.py` (needs PyYAML) to copy the latest [genai-prices](https://github.com/pydantic/genai-prices) data |
| `skills/claude-wrapped/SKILL.md`, `references/` | What Claude does when the skill runs |
| `examples/fr`, `examples/en` | The fictional demo personas |
| `tests/` | End-to-end tests on a synthetic `~/.claude` |

## Adding a universal slide

1. Add a `<section class="s" data-id="…">` to `template.html`, with `{{slot}}` placeholders for every text, fixed or not.
2. Put the texts in every file of `assets/i18n/`: fixed ones under `page` (slot `t_<key>`), the others at the top level, filled in `build.py`. Add a drop rule when a user may not have the data.
3. Add the id to the list in `SKILL.md`.
4. Add an assertion to the tests and rebuild the demo.
5. Check it at 375×812 and on desktop, with reduced motion on and off.

## Adding a gallery example

A gallery example is one custom slide that shows a component or a composition at work. Anyone can add one in a single pull request.

1. Name the file `<component>-<what it shows>.html` in `skills/claude-wrapped/gallery/`, and start it with the header comment the other files use: `shape`, `components`, `composition`, `facts` and `author`.
2. Put exactly one `<section>` in it, in English, about the demo persona in `examples/en/facts.json`. Recount every number from that file with a script.
3. Add its row to the table in `gallery/README.md`, under its fact shape.
4. Run `python $B --check skills/claude-wrapped/gallery/<file>.html`.
5. Rebuild the showroom: `python $B examples/en/facts.json --lang en --gallery skills/claude-wrapped/gallery --out docs/gallery/index.html`. Its neighbours in file-name order must use a different `data-c`.
6. Open the showroom at 375×812 and at desktop size, then once more with reduced motion on.

## Copy and design

- The story speaks to the reader directly, one idea per screen, with numbers rather than adjectives. It teases but never mocks.
- French copy follows French typography: `&nbsp;` before `: ? !` and inside « ». English copy uses US spelling and `&nbsp;` in `9&nbsp;PM`.

## Adding a language

Copy `assets/i18n/en.json` to `<code>.json` and translate every value; keep the keys and the `{placeholders}`. Set `locale` (for number formatting in the page), the date and hour formats, and the two books used as a scale for tokens. Then add a demo persona under `examples/<code>/` and a case to `test_demo_with_story_and_custom_slides`. The tests check that every language has the same keys.
- The design language is fixed: charcoal ground, neon double rings, Archivo, one accent colour per slide. New slides reuse the classes listed in [references/slides.md](skills/claude-wrapped/references/slides.md).

## Commits and pull requests

- Use a conventional prefix in commit and PR titles: `feat:`, `fix:`, `docs:`, `chore:`, `test:`.
- Add a line under **Unreleased** in [CHANGELOG.md](CHANGELOG.md) for anything a user would notice.
- CI runs the tests on Linux, macOS and Windows with Python 3.10 and 3.14. It must be green before merging.
- PRs are squash-merged.

## Releases

The project follows [semantic versioning](https://semver.org). To cut a release:
1. Move the Unreleased entries in `CHANGELOG.md` under the new version.
2. Bump `version` in `.claude-plugin/plugin.json`. Claude Code uses it to offer the update to plugin users.
3. Tag `vX.Y.Z` and publish a GitHub release with the changelog section as notes.
