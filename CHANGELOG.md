# Changelog

All notable changes to this project are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses [semantic versioning](https://semver.org/).

## [Unreleased]

## [1.2.0] - 2026-12-08

### Added

- **cost** slide, right after the tokens: what the year would have cost at API prices, and the cost per active day next to the average Anthropic publishes for Claude Code in companies ([#5](https://github.com/Zawnia/claude-wrapped/issues/5)).
  - Each message is priced with its own model's rates, including 1-hour cache writes, long-prompt tiers and fast mode.
  - The prices are a copy of [pydantic/genai-prices](https://github.com/pydantic/genai-prices) in `assets/prices.json`, refreshed with `tools/update_prices.py`.
  - The slide drops when the year comes to under a dollar, or when more than 20% of the tokens come from models with no known price.
- **Custom slide check** ([#12](https://github.com/Zawnia/claude-wrapped/issues/12)).
  - `build.py` checks `custom.html` before building and stops with the list of problems: a missing `aria-label`, an unknown `data-after` or colour, an id the template already uses, a forbidden tag, a network call, a `data-items` that isn't JSON, anything outside a `<section>`.
  - It warns when a slide would land after the summary or shares its neighbour's colour.
  - `build.py --check custom.html` runs the check alone.
- **Content-Security-Policy:** the page can't load or send anything in the background, except the web font ([#12](https://github.com/Zawnia/claude-wrapped/issues/12)).
- `facts.json` gains `by_day` (prompts per day of the year), `week_hours` (prompts per weekday and hour), `api_cost_by_model` and each project's `last` day, for the coming slide kit ([#12](https://github.com/Zawnia/claude-wrapped/issues/12)).
- **Slide kit** for custom slides ([#12](https://github.com/Zawnia/claude-wrapped/issues/12)).
  - 12 components, each fed by HTML attributes: receipt, versus, split-flap board, scratch card, year grid, week heatmap, clock, metro line, gauge, 100 dots, badge and marquee.
  - 5 motions, as classes next to `.x`: `burst`, `draw`, `slam`, `deal` and `zoom`. `.dk` and `.pw` are now `.deal` and `.zoom`.
  - 6 compositions, each with its skeleton in `references/slides.md`: question then answer, countdown, versus, reveal, collection, and full-screen word or number.
  - A gallery of example slides in `skills/claude-wrapped/gallery/`, one file each, indexed by fact shape.
  - A showroom that plays every gallery example: [zawnia.github.io/claude-wrapped/gallery](https://zawnia.github.io/claude-wrapped/gallery/).
  - `{{by_day_json}}` and `{{week_hours_json}}` slots, for the year grid and the heatmap.
  - The check knows what each component's `data-items` must hold, and names the expected shape when it is wrong. It warns when a component sits outside a step and would stay hidden.

### Changed

- Claude picks a slide for each fact by its shape: a classic fact keeps its universal slide, a unique fact gets a component, a composition and a gallery example ([#12](https://github.com/Zawnia/claude-wrapped/issues/12)).
- The command shelf, the word cloud, the model cards and the pack work in any slide, custom ones included. They read their data from a `data-items` attribute instead of fixed ids ([#12](https://github.com/Zawnia/claude-wrapped/issues/12)).

## [1.1.0] - 2026-12-04

### Added

- Three universal slides that work for every profile ([#3](https://github.com/Zawnia/claude-wrapped/issues/3)):
  - **months**: prompts per month, the busiest and the quietest;
  - **streak**: your longest run of consecutive days, with its dates;
  - **connectors**: the MCP servers Claude called most, under readable names.
- `facts.json` gains `best_streak_from`, the first day of the longest streak.
- Ready-made gems in `facts.json` for custom slides ([#4](https://github.com/Zawnia/claude-wrapped/issues/4)): `longest_break`, `busiest_week`, `openers`, `urgent`, `special_days`, `one_char_prompts`, `prompt_langs`. They are documented in `references/gems.md`.
- English version of the story: `build.py --lang en`. The skill writes the story in the language you talk to it in ([#2](https://github.com/Zawnia/claude-wrapped/issues/2)).
- Every text of the page now lives in `assets/i18n/<lang>.json`, so a new language is one file.
- English demo at [/en/](https://zawnia.github.io/claude-wrapped/en/), with its own fictional persona.
- Contributing guide, code of conduct, security policy, issue and pull request templates.

### Changed

- The "Unstoppable" status is gone: the streak now has its own slide, so the status picks the next rule that fits.
- The demo personas moved to `examples/fr/` and `examples/en/`.
- The pause button is a toggle (`aria-pressed`) with a fixed label, instead of a label that switched between two texts.

## [1.0.0] - 2026-12-04

### Added

- Skill workflow: collect, find gems, ask once, write story overrides and custom slides, build, check, clean up.
- `analyze.py`: one year of Claude Code usage from `~/.claude` into `facts.json`. It deduplicates resumed sessions and fills purged months from `history.jsonl` and `stats-cache.json`.
- `build.py`: the page from the template, with default copy, drop rules for missing data, `story.json` overrides and custom slides.
- 19 universal slides, the story engine, and the fictional demo persona.
- Plugin and marketplace manifests, end-to-end tests, CI on Linux, macOS and Windows.

[Unreleased]: https://github.com/Zawnia/claude-wrapped/compare/v1.2.0...HEAD
[1.2.0]: https://github.com/Zawnia/claude-wrapped/compare/v1.1.0...v1.2.0
[1.1.0]: https://github.com/Zawnia/claude-wrapped/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/Zawnia/claude-wrapped/releases/tag/v1.0.0
