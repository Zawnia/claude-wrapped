# Writing a custom slide

One slide is one `<section class="s">` in `custom.html`. `build.py` inserts the file into the page. The engine then moves each section right after the universal slide named in its `data-after`. Slots such as `{{year}}`, and any other slot shown by `--list`, also work in `custom.html`.

You write HTML and data only. Every component below is already in the engine: pick the one that fits your fact's shape and give it its data. Don't write JavaScript for a component.

## Skeleton

```html
<section class="s" data-after="hour" data-c="lime" data-bg="side" data-dur="2600,7500" aria-label="Tes mots magiques">
  <div class="stack">
    <div class="x" data-in="0" data-out="1"><h2 class="t1 xl">Certains mots relancent tout.</h2><p class="p">Tu les connais par cœur.</p></div>
    <div class="x" data-in="1">…the answer…</div>
  </div>
</section>
```

- **Timing** (`data-dur`):
  - one duration in ms per step; `0` waits for a tap, so use it only on interactive slides;
  - aim for 5 to 9 s in total and 3 steps at most.
- **Entrances:**
  - a `.x` element shows from step `data-in` and leaves (upwards) at step `data-out`;
  - `style="--d:.8s"` delays it.
- **Question then answer:** `.stack` piles its children in the same spot.
- **Theme** (`data-c`):
  - `lime` `violet` `coral` `cyan` `pink` `warm`;
  - never repeat the colour of the slide before or after.
- **Background** (`data-bg`):
  - `rings`: rings top and bottom;
  - `side`: slanted rings;
  - `low`: one ring, at the bottom;
  - `dim`: faint rings, for slides with a list or a grid.
- **Text:** `aria-label` names the slide for screen readers. All copy is in the page language, HTML-escaped.

## Text classes

| Class | Renders as |
|---|---|
| `t1`, `t1 xl`, `t1 huge` | Expanded headline in the theme colour, rises word by word |
| `t2` | List heading |
| `big`, `big huge` | Giant number; `huge` for a short number alone on its step (add `fit` past 3 characters) |
| `num` | Long big number (billions) |
| `lbl` | Strong label above or below a number |
| `p` | Paragraph; `<b>` for emphasis |
| `p mut` | Grey aside |
| `hint` | Discreet instruction |
| `fit` | Shrinks the text until it fits; use it on `big` and `num` |

Words inside `.t1` that are joined by `&nbsp;` stay together, so « 311&nbsp;fois » never breaks.

## Motions

A motion is a class next to `.x`. It plays when the element's step starts, or when it leaves for `zoom`. With reduced motion on, every motion jumps to its end state.

**burst**: sparks fly out of the element as it lands. It also plays when the element sits inside an entering `.x`.

```html
<p class="x big burst" data-in="1">486</p>
```

**draw**: the strokes of an inline SVG draw themselves.

```html
<svg class="x draw" data-in="0" viewBox="0 0 100 40" aria-hidden="true"><path d="M2 30 Q 50 0 98 30" fill="none" stroke="currentColor" stroke-width="3"/></svg>
```

**slam**: lands like a rubber stamp, slightly tilted.

```html
<p class="x t1 huge slam" data-in="1">Shipped.</p>
```

**deal**: slides in from the right like a dealt card, and leaves to the left at its `data-out`. Use one per step for a set of cards.

```html
<div class="x deal" data-in="1" data-out="2">…first card…</div>
<div class="x deal" data-in="2">…second card…</div>
```

**zoom**: rushes through the screen when its step ends. Give it a `data-out`.

```html
<div class="x zoom" data-in="0" data-out="1"><p class="t1 huge">3</p></div>
```

## Pick by fact shape

Name your fact's shape, then take the component and the composition on its row.

| Shape | Components | Composition | Gallery example |
|---|---|---|---|
| A big number | counting number, 2×2 grid | full-screen word or number | |
| A ranking | ranking | question then answer | |
| A prompt or a command | typing terminal | question then answer | |
| A name: project, file | generated cover | full-screen word or number | |
| A breakdown with a total | receipt | question then answer | [receipt-api-bill](../gallery/receipt-api-bill.html) |
| A comparison: A against B | versus | versus | [versus-sundays](../gallery/versus-sundays.html) |
| One word or name | split-flap board | reveal | [splitflap-top-word](../gallery/splitflap-top-word.html) |
| A surprise number | scratch card | reveal | [scratch-tool-errors](../gallery/scratch-tool-errors.html) |
| Days: a streak, a break, a special day | year grid | full-screen word or number | [yeargrid-streak](../gallery/yeargrid-streak.html) |
| A rhythm: when in the week | week heatmap | question then answer | [heatmap-week](../gallery/heatmap-week.html) |
| A moment: a time of day | clock | full-screen word or number | [clock-latest-night](../gallery/clock-latest-night.html) |
| A journey: things in the order they happened | metro line | question then answer | [metro-projects](../gallery/metro-projects.html) |
| A ratio or score, with named ranges | gauge | question then answer | [gauge-parallel](../gallery/gauge-parallel.html) |
| A share: N in 100 | 100 dots | question then answer | [dots-cache](../gallery/dots-cache.html) |
| A threshold crossed: 400 commits, 100 merged PRs | badge | question then answer | [badge-commits](../gallery/badge-commits.html) |
| A word repeated N times | marquee | full-screen word or number | [marquee-continue](../gallery/marquee-continue.html) |
| A top 3: days, files, projects | big number per step | countdown | [countdown-big-days](../gallery/countdown-big-days.html) |
| A set to collect: agents, models, tools | cards, a pack to open first | collection | [collection-agents](../gallery/collection-agents.html) |
| Names with counts: commands, tools, files | video-store shelf | question then answer | |
| Words with weights: languages, words | word cloud | full-screen word or number | |
| Many things: projects, files | mosaic tiles behind the title | full-screen word or number | |
| A label: a status, a title | floating sparks behind it | question then answer | |

## Components

A component plays when its step starts: give it `class="x"` and a `data-in`, as in the snippets below, or put it inside a `.x[data-in]`. Outside one it stays hidden, and the check warns.

### Counting number

A counting number, with a label that changes on the way (optional):

```html
<p class="x lbl" data-in="0" id="pq-lab">Une fois</p>
<p class="x big fit" data-in="0"><span data-count="311" data-ms="2400" data-lab="pq-lab" data-labels="0:Une fois|20:Souvent|150:Tout le temps">311</span></p>
<p class="x lbl" data-in="0">«&nbsp;pourquoi&nbsp;» dans tes prompts</p>
```

- The span's initial text is the final value, already formatted. It is what shows without JavaScript and what `fit` measures.
- `id`s must be unique across the whole page, so prefix them.

### Ranking

3 to 5 rows, with optional proportion bars:

```html
<h2 class="x t2" data-in="0">Tes mots magiques</h2>
<ol class="x rank" data-in="0">
  <li style="--k:0"><span class="n">1</span><span class="nm">continue<small>35 fois</small><i class="lb" style="--w:100%"></i></span></li>
  <li style="--k:1"><span class="n">2</span><span class="nm">vas-y<small>28 fois</small><i class="lb" style="--w:80%"></i></span></li>
</ol>
```

`--k` sets the order of appearance and `--w` the bar width (value ÷ max).

### Typing terminal

It types a prompt. Read the prompt first: no secret, no client, colleague or private name.

```html
<div class="term"><div class="tb"><i></i><i></i><i></i><span>my-project</span></div>
  <p><span class="pr">&gt;</span> <span data-type="on en est où ?"></span><span class="caret"></span></p></div>
```

### 2×2 grid

Four numbers:

```html
<div class="x g4" data-in="0">
  <div style="--k:0"><b data-count="4387" data-ms="2000">4&#8239;387</b><span>erreurs encaissées</span></div>
  …
</div>
```

### Generated cover

A cover for a name (project, file): `<div class="x cvbig" data-in="0" data-cover="styles.css"></div>`. The pattern and colours come from a hash of the name.

### Video-store shelf

Names with counts as VHS tapes on two rows, tallest for the biggest count (on a log scale). People scroll it with a swipe, a mouse drag, or the left and right arrows once it has focus.

```html
<div class="stack">
  <div class="x" data-in="0" data-out="1"><h2 class="t1 xl">Welcome to your video store.</h2></div>
  <div class="x" data-in="1">
    <div class="shelf" tabindex="0" aria-label="Your most-run commands: git 2,104 times, npm 1,190, python 860." data-items='[["git", 2104], ["npm", 1190], ["python", 860]]'></div>
    <p class="p">Between two <b>npm</b> runs, you mostly talked to git.</p>
  </div>
</div>
```

- `data-items`: `[[name, count], …]`, biggest first; 8 to 20 tapes read best.
- One shelf per slide. It is wider than the text column: put it in a `.stack` or another full-width parent, inside or on a `.x[data-in]`.
- Buttons with `data-shelf="-1"` and `data-shelf="1"` scroll the shelf of their own slide.
- `aria-label`: the top names with their counts.

### Word cloud

Up to 21 words around the slide's title, bigger and brighter for the heavier ones; the five heaviest take the theme colour.

```html
<div class="x cloud" data-in="0" aria-hidden="true" data-items='[["Python", 812], ["TypeScript", 640], ["SQL", 210]]'></div>
<h2 class="x t1 xl" data-in="0">You speak 11 languages.</h2>
```

- `data-items`: `[[word, weight], …]`, heaviest first.
- It fills the whole slide behind the text and is hidden from screen readers: the title says what it shows.

### Floating sparks

Eight sparks in the palette drift behind the slide. They fade to a third at step 1, so the answer stands out.

```html
<div class="x flo" data-in="0" aria-hidden="true"></div>
```

### Mosaic tiles

120 tiles in the palette fade in, slanted, behind a title; `.over` puts a dark halo behind the title so it stays readable.

```html
<div class="tiles" aria-hidden="true"></div>
<h2 class="x t1 xl over" data-in="0">27 projects, one year.</h2>
```

### Card

A collectible card that flips on a tap: a front with a portrait, a name and two or four stats, and a back with one line.

```html
<button class="card tilt" type="button" data-nonav aria-label="Plan card, subagent number 3: 26 runs. Tap to flip it." style="--g1:var(--a);--g2:var(--c3)"><span class="in3">
  <span class="face"><span class="vert">Subagents 2026</span><span class="cbody">
    <span class="por">PL</span><span class="cn fit">Plan</span>
    <span class="cs"><span>Runs<b>26</b></span><span>Share<b>12%</b></span><span>All subagents<b>210 runs</b></span><span>Rank<b>3 of 3</b></span></span>
  </span></span>
  <span class="face back"><span class="no">No. 3</span><span class="bt">Your architect: 26 times you asked for a plan first.</span></span>
</span></button>
```

- `--g1` colours the name and the portrait, `--g2` the portrait's other half: use theme colours.
- `.por`: two or three characters. `.cs`: two or four stats, each a label then a `<b>` value.
- `aria-label`: the name, its rank and its main number, then « Tap to flip it ».
- `tilt` makes it lean towards the pointer.

### Pack

A booster pack to open: a tap goes to the next step, where the cards are dealt.

```html
<div class="x" data-in="0" data-out="1">
  <button class="pack tilt" type="button" aria-label="Open the pack of 3 subagent cards"><b class="fit">Subagents</b><i>Claude 2026</i><small>3 cards<br>Explore to Plan</small><span class="sh"></span></button>
  <p class="hint">Tap the pack to open it.</p>
</div>
```

- Give its step `0` in `data-dur`, so the slide waits for the tap.

A `.card`, a `.pack` and a `.scratch` must be `<button>`s: that is what makes them work with a keyboard and a screen reader.

### Receipt

A breakdown with a total. It prints out of a slot, one line at a time, and adds up the total at the bottom.

```html
<div class="x receipt" data-in="0" data-items='[["Opus 5.5", 1307.21], ["Sonnet 5.5", 812.78], ["Haiku 4.5", 30.4]]' data-cur="USD" data-total="Total"></div>
```

- `data-items`: `[[label, amount], …]`, in the order to print. Up to 8 lines fit at 375×812.
- `data-cur`: a currency code (`USD`, `EUR`) to format amounts as money in the page's language. Leave it out for plain numbers.
- `data-total`: the label of the total line, in the page's language.
- The lines are real text, so screen readers read the receipt as it is.
- With reduced motion, it shows printed.

### Versus

Two numbers face to face: the screen splits in two, the bars race up and the numbers count.

```html
<div class="x vs" data-in="0" data-items='[["Sundays", 623], ["Mondays", 311]]'></div>
```

- `data-items`: exactly two `[label, number]` pairs, numbers 0 or more; the left one first.
- The bars are scaled to the bigger number. Keep labels short: one or two words.
- The labels and numbers are real text.
- With reduced motion, the bars and numbers show at their final values.

### Split-flap board

One word or a short name. Its letters spin like an airport departures board, then land one after the other.

```html
<p class="x flap" data-in="0">page</p>
```

- The text is the word, 12 characters at most. It shows in capitals; screen readers read the word as written.
- The letters spin when its step starts.
- With reduced motion, the word shows at once.

### Scratch card

A surprise number under a foil. A finger or the mouse scratches the foil off. A tap, Enter, or clearing half of the foil reveals the whole card.

```html
<button class="x scratch" data-in="0" type="button" aria-label="Scratch to reveal the number"><b>1,390</b><small>failed tool calls</small></button>
```

- `<b>`: the number, already formatted. `<small>`: what it counts.
- `aria-label`: the instruction, in the page's language. Once revealed, the card is read by its own text.
- Give its step `0` in `data-dur`, so the slide waits while the user scratches.
- With reduced motion, the foil vanishes at once when the card is revealed.

### Year grid

Every day of the year as a cell, Monday to Sunday down each column, lit by how much the user prompted that day. Marks pick out a streak, a break or a special day.

```html
<div class="x yeargrid" data-in="0" data-items="{{by_day_json}}" data-marks='[["glow", "2026-09-14", "2026-10-17", "34 days in a row"], ["dark", "2026-08-04", "2026-08-19", "16 days off"]]' role="img" aria-label="…"></div>
```

- `data-items`: one number per day from January 1. `{{by_day_json}}` gives the user's own.
- `data-marks` (optional): `[kind, "YYYY-MM-DD", "YYYY-MM-DD", label]`, first and last day included. `glow` lights a streak, `dark` outlines a break, `dot` rings a day (give the same date twice). Each label is pinned over its first week; keep it to a few words.
- `data-year` (optional): the year the days belong to; it defaults to the wrapped's year.
- `aria-label`: say what the grid shows, with the marked dates, in the page's language.
- The cells light up day by day. With reduced motion, the grid shows at once.

### Week heatmap

The week as a calendar's week view: a column per day, a row per hour, hotter where the user prompts more. The hottest hour pulses.

```html
<div class="x heat" data-in="0" data-items="{{week_hours_json}}" role="img" aria-label="…"></div>
```

- `data-items`: 7 rows of 24 numbers, Monday first, midnight first. `{{week_hours_json}}` gives the user's own.
- Name the hottest hour in the slide's text and in `aria-label`: the grid only shows it.
- The cells sweep in from Monday at midnight. With reduced motion, the grid shows at once and the hottest hour doesn't pulse.

### Clock

A time of day on a clock face. The hands spin, then settle on the time.

```html
<div class="x clock" data-in="0" data-time="02:47"><b>2:47&nbsp;AM</b></div>
```

- `data-time`: `HH:MM`, 24-hour. Any other value shows the face without hands.
- `<b>`: the time as people read it in the page's language (`2:47&nbsp;AM`, `02:47`). It is the text screen readers get.
- With reduced motion, the hands are on the time from the start.

### Metro line

The year as a metro line, top to bottom, with a station for each thing on the day it happened: projects, firsts, launches.

```html
<div class="x metro" data-in="0" data-items='[["studio-site", "2026-01-05"], ["recipe-app", "2026-04-22"]]' role="img" aria-label="…"></div>
```

- `data-items`: `[[name, "YYYY-MM-DD"], …]`, in any order; the stations are sorted by date. Dates that don't exist or fall outside the year are left out.
- `data-year` (optional): the year of the line; it defaults to the wrapped's year.
- 3 to 7 stations read best. Stations a few days apart can overlap: keep one of them.
- `aria-label`: list the stations with their dates, in the page's language.
- The line draws itself, then the stations pop in date order. With reduced motion, it shows at once.

### Gauge

A value on a half dial cut into named ranges. The needle swings past the value and settles on it; the name of its range shows under the number.

```html
<div class="x gauge" data-in="0" data-value="1.44" data-min="1" data-max="3" data-items='[["one at a time", 1.2], ["side by side", 2], ["orchestra", 3]]' role="img" aria-label="…"><b>1.4</b></div>
```

- `data-value`, `data-min`, `data-max`: numbers; the dial runs from min to max.
- `data-items`: the ranges, `[[name, upper bound], …]`, lowest first; the first range starts at min. Names in the page's language, two or three words.
- `<b>`: the value as people read it.
- `aria-label`: the value and the name of its range.
- With reduced motion, the needle is on the value from the start.

### 100 dots

A share as 100 dots: the first N light up, the rest stay faint.

```html
<div class="x dots" data-in="0" data-pct="94" role="img" aria-label="…"></div>
```

- `data-pct`: the share, 0 to 100; it is rounded to a whole dot.
- Say the share in the text too: « 94 in 100 » reads faster than a count of dots.
- With reduced motion, the dots are lit from the start.

### Badge

A round sticker with a scalloped edge, in the slide's colour, slightly tilted: for a count worth celebrating. Give it `slam` and `burst` to stamp it on with sparks.

```html
<div class="x badge slam burst" data-in="1"><b>486</b><span>commits</span></div>
```

- `<b>`: the number, four characters at most. `<span>`: what it counts, one or two words.
- Its text is its alternative: screen readers read « 486 commits ».

### Marquee

A decorative background: the word runs in three slanted bands, in turn left and right, behind the slide's text.

```html
<div class="marquee" data-word="continue"></div>
```

- `data-word`: one word or a short phrase, in the language the person typed it in.
- It is hidden from screen readers, so the slide's own text must say the word and its count.
- Put it first in the section, before the `.x` elements; it fills the whole slide behind them.
- With reduced motion, the bands stand still.

## Compositions

A composition is how a slide unfolds over its steps. The table above gives one for each shape, and each has an example in the gallery.

**Question then answer.** A question at step 0, the answer at step 1, piled in a `.stack`: the answer lands better after a guess. Example: [dots-cache](../gallery/dots-cache.html).

```html
<div class="stack">
  <div class="x" data-in="0" data-out="1"><h2 class="t1 xl">How much of it was new?</h2><p class="p">Every token Claude read this year, out of 100.</p></div>
  <div class="x" data-in="1">…the component, then one line that says the number…</div>
</div>
```

**Countdown.** No. 3, No. 2, then No. 1, one step each in a `.stack`. `zoom` rushes each step out through the screen and `burst` crowns No. 1. Example: [countdown-big-days](../gallery/countdown-big-days.html).

```html
<h2 class="x t1 xl" data-in="0">Your busiest days</h2>
<div class="stack">
  <div class="x zoom" data-in="0" data-out="1"><p class="lbl">No. 3</p><p class="big huge" data-count="58" data-ms="900">58</p><p class="p">prompts on <b>April 12</b></p></div>
  <div class="x zoom" data-in="1" data-out="2">…No. 2…</div>
  <div class="x burst" data-in="2">…No. 1…</div>
</div>
```

**Versus.** Both sides in one step: a headline that names the winner, the `vs` bars, then one line with the gap. Example: [versus-sundays](../gallery/versus-sundays.html).

```html
<h2 class="x t1 xl" data-in="0">Sunday is your Monday.</h2>
<div class="x vs" data-in="0" style="--d:.4s" data-items='[["Sundays", 623], ["Mondays", 311]]'></div>
<p class="x p" data-in="0" style="--d:2.6s">Twice as many prompts on Sundays as on Mondays.</p>
```

**Reveal.** A teaser at step 0, then the answer hidden until it lands: a split-flap board that spins, or a scratch card. Examples: [splitflap-top-word](../gallery/splitflap-top-word.html), [scratch-tool-errors](../gallery/scratch-tool-errors.html).

```html
<div class="stack">
  <div class="x" data-in="0" data-out="1"><h2 class="t1 xl">One word came back more than any other.</h2></div>
  <div class="x" data-in="1"><h2 class="t1 xl">Your word of the year</h2><p class="flap">page</p><p class="p">You typed it <b>412</b> times.</p></div>
</div>
```

**Collection.** One card per step, dealt in with `deal`; a tap flips the card to its back. A `.pack` can open the set. Steps that wait for a tap get `0` in `data-dur`. Example: [collection-agents](../gallery/collection-agents.html).

```html
<div class="stack">
  <div class="x deal" data-in="0" data-out="1">
    <p class="lbl">Subagent No. 3</p>
    <button class="card tilt" type="button" data-nonav aria-label="…">…front and back: see Card above…</button>
    <p class="hint">Tap the card to flip it, then the right side for the next one.</p>
  </div>
  <div class="x deal" data-in="1">…the next card…</div>
</div>
```

**Full-screen word or number.** One step, no question: a label, then the word, the number or a component that fills the screen, then one line. Examples: [clock-latest-night](../gallery/clock-latest-night.html), [marquee-continue](../gallery/marquee-continue.html), [yeargrid-streak](../gallery/yeargrid-streak.html).

```html
<p class="x lbl" data-in="0">Your latest night</p>
<div class="x clock" data-in="0" style="--d:.3s" data-time="02:47"><b>2:47&nbsp;AM</b></div>
<p class="x p" data-in="0" style="--d:2.6s">September 21, still on family_budget.</p>
```

## Script

A `<script>` inside the section is allowed to generate content, for example 12 monthly bars.
- It runs before the engine and must only touch its own section.
- For bars, reuse `.hist` with `<i style="--i:k;--h:NN%">` children. Don't use `id="hist"`: it is taken.

## Checking

A slide's script cannot use the network: the page's Content-Security-Policy blocks every request except the web font, so no `fetch`, remote image or remote script.

1. Run `python3 build.py --check custom.html` and fix everything it lists.
2. Serve the page's folder over http: `python3 -m http.server 8765 --bind 127.0.0.1`.
3. Open it in your browser tool at 375×812. Reload, then inject this helper:

```js
window.k = key => dispatchEvent(new KeyboardEvent('keydown', {key}));
window.goTo = async (n, step = 0, wait = 1800) => {
  if (document.getElementById('pause').getAttribute('aria-pressed') !== 'true') k('p');
  for (let g = 0; g < 120; g++) {
    const s = document.querySelector('.s.on'), idx = [...document.querySelectorAll('.s')].indexOf(s), cur = +(s.dataset.step || 0);
    if (idx === n && cur === step) break;
    k(idx < n || (idx === n && cur < step) ? 'ArrowRight' : 'ArrowLeft');
  }
  await new Promise(r => setTimeout(r, wait));
  return document.getElementById('pos').textContent;
};
```

4. For each slide, call `goTo(index, step)`, wait 1 s, then screenshot. A screenshot can show the previous frame; when in doubt, wait and take it again.
5. Check that:
   - no text is cut off or overflows;
   - neighbouring slides have different colours;
   - the console shows no errors.
6. Do one pass at desktop size.
7. Do one pass with reduced motion on (in DevTools: Rendering, then « Emulate CSS prefers-reduced-motion »; in Playwright: `page.emulateMedia({reducedMotion: 'reduce'})`). Reload, then check every custom slide: each component shows its final state at once, and nothing moves.
8. Stop the server and delete anything you created to serve it.
