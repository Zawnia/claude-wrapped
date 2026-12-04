# Changelog

All notable changes to this project are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses [semantic versioning](https://semver.org/).

## [Unreleased]

### Added

- Contributing guide, code of conduct, security policy, issue and pull request templates.

## [1.0.0] - 2026-12-04

### Added

- Skill workflow: collect, find gems, ask once, write story overrides and custom slides, build, check, clean up.
- `analyze.py`: one year of Claude Code usage from `~/.claude` into `facts.json`. It deduplicates resumed sessions and fills purged months from `history.jsonl` and `stats-cache.json`.
- `build.py`: the page from the template, with default copy, drop rules for missing data, `story.json` overrides and custom slides.
- 19 universal slides, the story engine, and the fictional demo persona.
- Plugin and marketplace manifests, end-to-end tests, CI on Linux, macOS and Windows.

[Unreleased]: https://github.com/Zawnia/claude-wrapped/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/Zawnia/claude-wrapped/releases/tag/v1.0.0
