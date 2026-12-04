# Finding the gems

A gem is a true number or detail, specific to this person, that makes them smile or raises an eyebrow. Universal slides say how much; gems say who.

## In facts.json

| Field | What it can tell | Example slide |
|---|---|---|
| `short_prompts` | Pet nudges: « continue », « vas-y », « on en est où ? » | Tes mots magiques (ranking) |
| `pourquoi`, `questions` | Curiosity | « 311 fois, tu as demandé pourquoi » |
| `most_edited_files` | The cursed file, touched 300 times | Cover `data-cover` + number |
| `tool_errors` | What Claude took without flinching | « 4 387 erreurs, zéro rancune » |
| `biggest_write_lines` | The biggest file written in one go | « 3 902 lignes d'une traite » |
| `latest_night` | The latest prompt, with time and project | Typing terminal at 01:58 |
| `longest_session` | The marathon session | Number in hours |
| `best_streak`, `weekend_days` | Consistency, sacrificed weekends | `g4` grid |
| `by_month` | The month on fire, the August break | 12-bar chart |
| `words` | Vocabulary: a project name, « data », « test » | Cloud or top 5 |
| `emoji` | Rare written emotions | Big emoji + count |
| `swears`, `exclaims`, `shouts` | Moments of tension | Only if the user says yes |
| `slash`, `mcp`, `agents` | Favourite tools: commands, MCP servers, sub-agent types | Ranking |
| `setup` | Self-written skills, plugins, hooks, lines of CLAUDE.md | « Tu as écrit 2 skills et 77 lignes de règles » |
| `polite`, `interrupts`, `ultrathink` | Character | Already in the status; dig if extreme |
| `models` | A one-day model, loyalty to an old one | Bonus card |

- **Put numbers in perspective.** « 6 094 prompts » is flat; « 33 par jour ouvré » is not.
- **Check outliers.** A 13 025-word prompt is probably a pasted document: check before making it a slide.

## In prompts.jsonl

The deduplicated corpus: one prompt per line with `t` (local time), `project` and `text`. Grep it or write a short Python script. Ideas:
- verbal tics (« en fait », « du coup », « nickel »);
- recurring typos;
- the French/English ratio;
- one-letter answers (« 1 », « y »);
- the longest thank-you;
- the first prompt of a flagship project;
- what was asked on 31 December or on a bank holiday;
- urgency words (« urgent », « vite », « asap »).

Before quoting a prompt, read it in full. It must contain no secrets and no client, colleague or other private names.

## Elsewhere, with permission

Ask before reading anything outside `~/.claude`.

- **Inside `~/.claude`:**
  - `~/.claude/projects/*/memory/` and `~/.claude/plans/`: what Claude remembered or planned;
  - `~/.claude/skills/` and `~/.claude/settings.json`: home-made tooling.
- **The `git log` of the top 5 projects:**
  - latest commit;
  - shortest message;
  - longest branch name;
  - merged PRs.
- **A claude.ai data export** (`conversations.json`), if the user provides it: number of conversations, favourite topic, first exchange of the year.

## Not a developer?

Writers, researchers, students and ops people get fewer universal slides: no languages, commands or commits. Their gems are elsewhere:
- the documents they produced (`most_edited_files`, `.md` and `.docx` in `langs`);
- the topics in `words`;
- their working hours;
- how they talk to Claude (`polite`, `short_prompts`, `questions`).

Give them 3 or 4 custom slides instead of 2.

## Choosing

- **How many:** 2 to 4 gems of different kinds, e.g. one about character, one about a project and one about tooling.
- **Where:** after the universal slide that gives it context, e.g. magic words after `hour`, the cursed file after `p1`.
- **Recount:** from `prompts.jsonl` or the transcripts. In transcripts, dedupe by `uuid`, because resumed sessions copy their history.
- **Off limits without consent:**
  - nothing humiliating (swearing, anger, beginner mistakes) without the user's explicit yes;
  - nothing that exposes a third party.
