# Gallery

Example custom slides, one file each, written against the English demo persona (Sam, in `examples/en/`). Each file holds one `<section>` and starts with a comment giving:
- the fact shape;
- the components and the composition it uses;
- the `facts.json` fields its numbers come from;
- its author.

To use one, find your fact's shape below and copy the section into `custom.html`. Then replace every number and label with your user's own, recounted with a script, and rewrite the copy.

Browse them all in the [showroom](https://zawnia.github.io/claude-wrapped/gallery/). The components are documented in [references/slides.md](../references/slides.md).

| Shape | Example | Components | Composition |
|---|---|---|---|
| A breakdown with a total | [Your year at API prices, model by model](receipt-api-bill.html) | receipt | question then answer |
| A comparison | [Sundays against Mondays](versus-sundays.html) | vs | versus |
| One word or name | [Your word of the year](splitflap-top-word.html) | flap | reveal |
| A surprise number | [How many tool calls failed](scratch-tool-errors.html) | scratch | reveal |
| Days: a streak, a break, a special day | [Your year, day by day](yeargrid-streak.html) | yeargrid | full-screen |
| A rhythm | [Your week, hour by hour](heatmap-week.html) | heat | question then answer |
| A moment | [Your latest night](clock-latest-night.html) | clock | full-screen |
| A journey | [Your year as a metro line](metro-projects.html) | metro | question then answer |
| A ratio or score | [How many sessions you ran at once](gauge-parallel.html) | gauge | question then answer |
| A share | [How much of your input came from the cache](dots-cache.html) | dots | question then answer |
| A threshold crossed | [How many times you committed](badge-commits.html) | badge, slam, burst | question then answer |
| A word repeated N times | [Your favourite prompt](marquee-continue.html) | marquee | full-screen |
| A top 3 | [Your three busiest days](countdown-big-days.html) | zoom, burst | countdown |
| A set to collect | [Your subagents, as cards](collection-agents.html) | card, deal | collection |
