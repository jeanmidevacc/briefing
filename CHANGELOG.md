# Changelog

All notable changes to `briefing` are documented here.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

<!-- At release time: rename [Unreleased] to the version, add the date, and
     open a fresh [Unreleased] section above it. -->

## [Unreleased]

## [0.19.2] - 2026-12-14

### Fixed

- `validate file.md --theme theme.json` reports the theme file's palette warnings
  (`palette-too-close`, …) at `--theme/palette`, as it does for a JSON file; it reported none
  for a Markdown file (#365).

## [0.19.1] - 2026-12-14

### Added

- Eleven new theme presets (#350): `afterglow`, `afterglow-night`, `dungeon-ledger`,
  `neon-arcade`, `orbital-hud`, `pixel-meadow`, `frostbound`, `ink-and-vermilion`, `pit-lane`,
  `handheld` and `close-quarters`, by name everywhere a preset goes:
  `bf.Formatting.preset("pit-lane")`, `{"preset": "pit-lane"}` in a theme file, `theme: pit-lane`
  in a Markdown file and `--theme pit-lane`. `bf.Formatting.presets()` lists every preset with
  its mood and whether it is dark, and `python -m briefing theme --list` prints them. Every
  preset passes the colour checks: text, muted text and accent at 4.5:1 on the background and
  the surface, and chart series and up/down colours that colour-blind readers tell apart.
- Two theme tokens (#350). `palette` is the colours charts draw their series in, in order:
  `plotly_template()`, `mpl_style()` and a Markdown file's charts use it, and a theme without
  one derives its palette from the accent, as before. `validate` checks it against the
  background, with warnings that don't stop the render: `palette-low-contrast`,
  `palette-too-close` and `palette-colour-blind`. `cover` is `"accent"` (the default) or
  `"quiet"`: a deck's cover, closing and section slides keep the page's background, with the
  title in the text colour over an accent rule; the dark new presets use it. Both go in theme
  files, the JSON form and Markdown front matter like any token.
- The theming page opens with every built-in look (#350): a card each, with a report and a
  deck's cover and chart slide, its mood, its colours and the three ways to use it, a filter for
  light or dark looks, and a section per look with the same report live and its tokens. The
  Designs page shows the same deck in every look.

### Changed

- The first five presets have slightly different shades so they pass the same checks (#350):
  `dark`'s up colour is lighter (`#3ab95f`), and `corporate`, `minimal`, `ocean` and `warm` have
  a darker or lighter up, down or muted colour (each a small step in lightness from the old one),
  so up and down stay apart for colour-blind readers and muted text reads at 4.5:1.

## [0.19.0] - 2026-12-14

### Added

- Skills on the Markdown format (#321). `python -m briefing reference --markdown --as deck`
  (or `report`, or `email`) prints the format alone, as that output makes it: its front matter,
  structure, directives and charts, its rules as `validate` gives them, and a complete example,
  in about 200 lines. `python -m briefing skill --markdown --install` writes three skills that
  follow the Agent Skills standard and name no agent, `briefing-deck`, `briefing-report` and
  `briefing-email`, into `.claude/skills/`; `--as deck` writes one. Each reads the reference,
  checks the source and never invents a number, a comparison or a source, outlines by its
  output's rules, then validates and renders with briefing. A new page, "Build a skill on
  briefing", shows three skills built on them: `notes-to-deck`, `weekly-email` and
  `report-to-deck`.
- Guidelines for the source a skill transforms (#324). `python -m briefing reference --source`
  prints what makes a report or notes easy to turn into a deck, a report or an email (the
  purpose first, findings as headings, numbers with their comparison, period and unit, data as
  tables with their source, named parts such as `## Decision`), and what a skill checks before
  outlining. Each briefing skill now checks its source against it and lists what's missing.
  `python -m briefing new my-notes --template source-notes` writes a `notes.md` with those
  parts, and a new page, "Writing a source briefing can transform", explains each.
- The skills in any agent (#325). `python -m briefing skill --markdown --install --agent codex`
  (or `gemini`, `copilot`; `claude` is the default) writes the three skills where that agent
  reads them (`.codex/skills/`, `.gemini/skills/`, `.github/skills/`), `--to path/to/skills` in
  any folder, and `python -m briefing skill --agents-md` prints the same workflow as a section
  for `AGENTS.md`. CI checks every skill with the Agent Skills standard's own checker
  (`skills-ref`).
- A third way to write each template of the gallery: Markdown only (#322).
  `python -m briefing new my-deck --template quarterly-review --markdown-only` writes `deck.md`
  and a README, nothing else: every number, table and chart's rows typed in the file, which
  `python -m briefing validate` checks and `python -m briefing render` draws. All sixteen
  templates have one, reports and emails as well as decks, and each template's page shows it
  as a third tab. It holds the other variants' headline numbers and headings; a few things are
  drawn as Markdown can hold them (a table of the last runs, a line of text for status chips).
- A docs section, "briefing with agent skills" (#323), after the guides: a quick start built on
  one real run (an agent with `briefing-deck`, a page of notes with three gaps, the draft,
  what `validate` said, the fix, the deck and its PDF, and the reply listing the gaps); the
  Markdown format, now showing one file as a deck, a report and an email in tabs; the three
  skills, with every rule and error `validate` gives and its fix; building your own skill;
  where the skills run (each agent, uploaded to an app, `validate` in CI); and
  troubleshooting. The README gains a "Use it from an AI agent" section. The guide "One
  Markdown file" is now "The Markdown format", in that section.

### Fixed

- A project's README from an email template begins "An email", not "A email" (#322).
- A slide or an email counts only the words a reader sees (#358). HTML tags and their
  attributes, link targets and `{#anchor}` names no longer count towards `long-slide` or
  `long-email`, so a slide holding a raw-HTML layout with a few words is no longer called long.

## [0.18.0] - 2026-12-13

### Added

- The same Markdown file as an email (#319): `output: email`, or `render q4.md --as email`, writes
  an email digest from the file a deck is written in, as a preview (`q4.html`) and a message to
  send (`q4.eml`), its subject the front matter's `title` and its button the front matter's
  `link:`. Numbers stay numbers, `::: message` is a short paragraph, layouts set their parts one
  after another, tables keep their first 30 rows, and charts are drawn with Matplotlib as
  pictures; pictures, steps, timelines and the deck's agenda and closing are left out with a
  `left-out` note. `bf.email.from_markdown` reads the whole format too, and gives the same email
  for a file of prose and slots as before. `validate --as email` checks the email's rules:
  `long-email`, `missing-link`, `long-subject`, `long-table` and `left-out`.
- `bf.email.Digest(subject=..., formatting=...)`: the subject `to_message`, `to_eml` and
  `to_preview` use when given none, and the theme `to_html` uses (#319).
- The same Markdown file as a report (#318): `output: report` in the front matter, or
  `python -m briefing render q4.md --as report` (which wins over it), makes a report from the
  file a deck is written in, with no Python. The front matter makes the report's title, header,
  footer and theme; headings, prose, numbers, tables, charts, pictures and the layout directives
  make what they make on a slide; `::: message` is a callout; `pages: true` makes each `#`
  section a page; a `Source: …` line or `source:` captions the section's charts and tables;
  `::: agenda` and `::: closing` are left out. `bf.from_markdown` reads the whole format too, and
  gives the same report for a file of prose and slots as before. `validate --as report` checks
  the report's own rules as warnings: `answer-first`, `label-heading`, `missing-source`,
  `long-table` and `left-out`.
- `bf.Briefing(title=...)`: the report's title, in its header and the browser tab when `save`
  is given no `name=` (#318).
- Themes outside Python (#320): a theme is a preset's name or a `theme.json` file of
  `bf.Formatting`'s tokens, with `preset`, `accent` (a whole theme from one colour) and `logo`
  as shortcuts, and no CSS. A Markdown deck takes `theme:` in its front matter; a report's or
  deck's JSON takes `"formatting"` (`bf.from_spec`, `bf.to_spec`, `validate` and `render` read and
  write it); `bf.Briefing(formatting=...)` and `bf.deck.Deck(formatting=...)` take the same forms.
  `render --theme brand.json` (or `--theme warm`) wins over the file's own theme, and
  `validate --theme` checks it. `validate` reports unknown tokens, unreadable colours and text
  under 4.5:1 contrast, with the new codes `unknown-token`, `invalid-color` and `low-contrast`.
  `python -m briefing theme --accent "#0f766e"` (or `--preset warm`) prints a theme file to start
  from, and `python -m briefing reference --theme` the tokens and the rules. The token table in the
  reference and on the theming page is generated from `bf.Formatting`; a new "Designs" page shows
  the same deck in every built-in look.

### Fixed

- A `BigNumber` whose change is computed from `prev_value`, or set with `is_positive_intent`,
  showed the default green and red whatever the theme said; it now takes the theme's `up_color`
  and `down_color`, in reports, slides and emails (#343).
- A `Steps` label too wide for its box broke at any letter ("prototyp" / "e" on a slide). Labels
  now break only between words, and a row's labels shrink together, down to 60%, so its longest
  word fits; a slide stops growing before they would shrink (#344).

## [0.17.0] - 2026-12-13

### Added

- A deck in one Markdown file (#313): `python -m briefing render q4.md` makes the slides with no
  Python written, and `bf.deck.from_markdown("q4.md")` gives the same HTML. Front matter
  (`title`, `subtitle`, `by`, `date`, `logo`, `footer`, `source`, `accent`) makes the title
  slide and sets the deck's footer, source and theme colour; pipe tables become tables;
  `::: kpis`, `::: number`, `::: message`, `::: agenda` and `::: closing` make numbers and
  special slides; a `Source: …` line gives a slide its source. `python -m briefing validate
  q4.md` reports problems at their line (`q4.md:12`), with the new codes `invalid-markdown`,
  `unknown-directive`, `unknown-key` and `missing-file`. See the guide "One Markdown file".
- A `charts` extra (#317): `pip install "briefing[charts]"` installs Plotly and Matplotlib, which
  draw the charts written in a Markdown file (Plotly in decks and reports, Matplotlib in emails).
  `pip install briefing` doesn't change, and `import briefing` still imports neither. A Markdown
  file with a chart and no library to draw it stops `validate` and `render` at that chart, before
  anything is drawn, with the install line (new code `missing-library`).
- Layouts in a Markdown deck (#314): `::: takeaway` sets a card beside the chart or table just
  before it (2:1), `::: columns` splits two or three columns at `+++` lines, `::: compare` makes
  two cards from `### Heading` parts, `::: steps` a process (the current step ends with ` *`),
  `::: timeline` milestones from `when: what` lines (`now: Oct` places the marker), and
  `![alt](picture.png "caption")` alone on its line an image. Each error names its line.
- Charts in a Markdown deck (#315): a ```` ```chart bar|line|area|scatter ```` fence of CSV rows, or
  `data: sales.csv` (a file next to the Markdown file, or `render --data sales=file.csv`), is a
  Plotly chart in the deck's theme at the slide's font sizes. `x:` and `y:` choose the columns,
  and `highlight: Nov` draws a value (or a series) in the accent colour and the rest in a tint.
  Numbers may be written `5,020`, `"$2,430"` or `12%`, and the axis keeps the `$` or `%`. A
  wrong row, a column of text or a missing file is an error at its line. `bf.deck.from_markdown`
  takes `data=`.
- The slide-layout rules as `validate` warnings (#316), for any deck and pointed at their line in a
  Markdown file: `long-slide` (over about 120 words of text), `missing-source` (a chart, a table
  or numbers with no source from the slide or the deck), `long-table` (over 7 rows) and
  `long-title` (over 12 words). Each code says what to do, so a script or an agent can act on it.

### Changed

- `validate` reports a deck slide with too much text as `long-slide`, no longer as the general
  `block-warning` (#316).
- The `project-status` template cites the source of its status table: the workstream leads'
  updates (#316).

## [0.16.2] - 2026-12-13

### Fixed

- A deck's controls (‹ 2/8 › ■ ⛶) no longer mix with the footer's text (#334). Since the
  footer grew in 0.16.1 a long one runs under them, and they were drawn half-transparent:
  they now show opaque, as a control laid over it, and still fade two seconds after the mouse
  last moved.

## [0.16.1] - 2026-12-13

### Fixed

- A `bf.deck.Section` without `number=` shows its number, the one the agenda gives it: 1, 2, 3…
  in turn (#307). It used to leave its block of colour empty. `number=False` keeps it empty, and
  a quiet section (the appendix) stays unnumbered.
- Charts on slides read from the back of the room (#308): a Plotly chart's ticks and legend are
  drawn at 14 px and its axis titles at 16 px, unless the figure or its template sets a size.
  The same figure in a report keeps its own sizes. Text or a `Card` beside a chart in a `Group`
  now grows as short text does, and the chart takes the room left beside it.
- A slide's footer reads when presenting (#309): it is drawn at `0.75rem` (16 px on a slide), up
  from `0.55rem`, with the source line in the text colour and the rest muted. A long source
  wraps to two lines at most, then ends with "…", its whole text in a tooltip. Fitting measures
  the room the footer leaves.
- Numbers are right-aligned in tables (#310): in a `bf.Table`, a `DataTable` and an email's
  table, a column of numbers is right-aligned, header included, with digits of one width so
  they line up. A column counts when its type is a number, before any format, or when every
  cell is text that reads as one (`"$4,716"`, `"25%"`, `"+0.8 pt"`), as in tables formatted
  before they reach briefing. A pandas `Styler` is aligned by its frame, and its own
  `text-align` still wins.
- `python -m briefing new my-folder --template kpi-review` titles the project "KPI review", the
  template's own name, instead of the folder's name capitalised ("My folder") (#311). `--title`
  still wins, and without `--template` the folder's name stays the default.

## [0.16.0] - 2026-12-13

### Added

- Five email templates in the gallery (#286), each written two ways, `email.md` and
  `build_email.py`, both making the same email:
  - `daily-digest` and `weekly-summary` (`sales`);
  - `pipeline-alert` (`collection_log`);
  - `experiment-decision` (`experiment`);
  - `release-note` (`evals`).

  `python -m briefing new my-email --template daily-digest` writes one.
- `bf.email.to_preview(digest, name=, formatting=)` (#286): the email as one HTML page to open in
  a browser, its images written in and a `<title>` given.
- `bf.run` saves an email when the build returns one (#286): the preview as `.html` and the
  message as `.eml` beside it. `--spec`, `--diff` and `--deck`, which are for reports, are errors.
- Six deck templates in the gallery (#285), each written two ways, `deck.md` and
  `build_deck.py` or `build_deck.py` alone, both making the same deck:
  - `quarterly-review` (`sales`);
  - `project-status` (rows written in the script);
  - `experiment-results` (`experiment`);
  - `model-review` (`evals`, with a live `SliceCompare` on a slide);
  - `five-findings` (`recsys`);
  - `slide-layouts`, one slide per layout, all 18.

  `python -m briefing new my-deck --template quarterly-review` writes one. A new guide page,
  "Slide layouts", shows each layout with what it's for, its code and how to design it.
- `bf.run` saves a deck when the build returns one (#285). `--spec` writes the deck's JSON;
  `--diff` and `--deck`, which are for reports, are errors.
- Decks and emails written in Markdown (#284), as `bf.from_markdown` writes a report: the words
  in Markdown, filled from `values=`, and a `::: block <name>` slot for each block Python
  supplies. Unlike `from_report`, both are stable and give no `ExperimentalWarning`.
  - `bf.deck.from_markdown(markdown, values, blocks, footer=, source=)`: a `# Heading` makes a
    `bf.deck.Section` slide, a `## Heading` starts a slide (`{#name}` names it), a `---` line
    starts a slide that keeps the title, and a slot may hold a whole slide (a `Cover`, a
    `KeyMessage`…); a `Banner` in the first slot is the title slide.
  - `bf.email.from_markdown(markdown, values, blocks, link=, footer=)`: a slot holds only what
    an email shows (`Text`, `BigNumber`, `Alert`, `Group`, `Plot`, a `Table` of up to 30 rows;
    a dataframe becomes a `Table`), and any other block is an error that names the slot.
- Special slides (#273), each a `bf.deck.Slide` whose arguments are what goes on it, with its
  own `"type"` in the JSON form:
  - `bf.deck.Cover(title, subtitle=, by=, date=, logo=, image=)` opens the deck: the title large
    and left-aligned on the theme's accent colour, or on a full-bleed `image=` darkened under it;
  - `bf.deck.Section(title, number=, note=, quiet=)` starts a part of the talk: its number on a
    block of the accent colour beside its title; `quiet=True` is the appendix divider;
  - `bf.deck.KeyMessage(message, note=)`: one sentence, large and centred;
  - `bf.deck.Closing("Questions?", note=, contact=)` ends the talk in the cover's look;
  - `bf.deck.Agenda(current=)` lists the deck's sections, numbered in the accent colour, each a
    link to its slide; placed again between sections, `current=` marks where the talk is.

  Text on the accent is white or dark, whichever contrasts more with it. A `BigNumber` alone
  on a slide, or with one line of text, now takes an extra-large size in the accent colour.
- A source line on slides (#273): `bf.deck.Slide(..., source="Sales sample, 2025")` starts the
  slide's footer with "Source: …", and `bf.deck.Deck(..., source=...)` sets it for every slide
  that holds blocks. Inline Markdown, so it can be a link.
- `bf.Steps` and `bf.Timeline` (#273), two drawings in HTML and CSS, for reports, fragments and
  slides alike. `bf.Steps(["Data", "Features", "Model", "Output"], current=4)` lays out a
  process: equal boxes joined by arrows, one highlighted, stacked on a narrow screen.
  `bf.Timeline([("Jan", "Discovery"), ("Mar", "Pilot"), ...], now=2.5)` spaces milestones
  evenly on a line, marks those before `now` done, and puts a "Today" marker between two
  milestones (or marks one current). Emails leave them out.

### Changed

- Slides fill the slide (#273). Short content grows, up to 1.5 times its size, until it fills
  about 85% of the room under the title, and sits in the middle of it rather than at the top.
  A row of `BigNumber`s grows no further than lets every value keep its size. A Plotly chart
  alone on a slide takes the room left, and a `Card` beside it is as tall as it. Content too
  tall still shrinks, down to 70%. `bf.deck.Slide(..., align="top")` keeps a slide as it was,
  at its size and at the top. Every deck looks different after this: check yours.

## [0.15.2] - 2026-12-13

### Added

- A template gallery in the docs (#278): whole reports to copy, each written two ways that make
  the same HTML, byte for byte. "Markdown + Python" keeps the words in `report.md`; "Python"
  writes everything in `build_report.py`. Each template's page shows both as tabs over a live
  preview, with a zip of the files. The first two are the KPI review (`sales`) and pipeline
  health (`collection_log`), which replace the two report recipes.
- `python -m briefing new --template NAME` writes a template, `--python-only` its Python
  variant, and `--list` lists them. Without `--template`, `new` writes the pipeline-health
  template, which now draws with Plotly (`pip install briefing plotly`) and keeps its theme in
  `build_report.py` rather than a `theme.py`.
- `bf.datasets.load("experiment")` (#279): an A/B test of a new checkout, one row per user
  (20,000 by default), with `variant`, `assigned_at`, `platform`, `new_user`, `converted`,
  `revenue` and two guardrails, `latency_ms` and `refunded`. Three effects are planted and show
  at any seed from 10,000 users: the treatment wins overall, loses on Android, and leaves the
  guardrails as they were.
- Three more report templates in the gallery (#281), each written two ways like the first two:
  - **experiment readout** (`experiment`): the decision first, the lift with its interval,
    conversion day by day, the segments where the change loses, and the guardrails;
  - **model evaluation** (`evals`): the scores, `SliceCompare` with the queries it selects,
    `ResponseCompare` and `Threshold`;
  - **dataset card** (`train_test`): a glossary of the columns, `DataProfile`, train against test
    with `DataCompare`, and `DataDive`.

### Changed

- `bf.datasets.load("evals")`: the prompts read like questions a reader asks a library, in English
  and French ("Can you recommend a murder mystery set in Paris?", "Je cherche un livre sur les
  dragons pour un enfant de six ans."), rather than lists of keywords (#280). Each answer is now
  about what its question asks for. The columns, the sizes and the planted patterns don't change,
  and neither do `scores` and `predictions`; `words` now runs from 5 to 20, and the answers cite
  other made-up titles.
- The lab guide is a page per block (#282). `guides/lab.html` is an overview: a table of the ten
  blocks with the question each answers, and a short section per block that links to its page,
  so links to the old sections still land. The pages sit under Data, Models and evals, and Time
  in the sidebar, plus one on linked selection, and each follows the same outline: a live
  example, the data it takes, what you see and do, options, linked selection, limits, its JSON
  form, and see also. The `RankTracker` example follows sixteen sites that drift a little each
  day and reshuffle once, after an update, rather than dozens of one-day entries.

### Fixed

- `bf.BigNumber` with `prev_value`: a change too small to show at its precision reads as no change,
  in grey and without an arrow (`0.0 pt`), as two equal values do (#291). It used to show `▲ +0.0 pt`
  in red, saying a number went up when both read `5.0%`.
- `bf.run(... --diff)` no longer fails with a traceback when the saved JSON can't hold the whole
  report (a pandas `Styler`, a Matplotlib figure): it says which blocks are missing and how to
  keep them (#278). `--spec`'s warning names a `Styler` among the blocks JSON can't hold.

## [0.15.1] - 2026-12-13

### Fixed

- `bf.lab.RankTracker`: the last date's label no longer overlaps the one before it (#267). The
  last date keeps its label, and a regular label closer to it than the usual spacing is left out.
- `bf.lab.ResponseCompare`: when an answer cites several pages of one site, their chips name the
  page too (`readers.example.org · Cold Machine`, or its path when it has no title), so they no
  longer read as duplicates (#268). A site cited once keeps its name alone, and every chip's
  tooltip now gives the full address.
- `bf.BigNumber`: a long value no longer runs out of its tile (#271). It stays on one line and
  shrinks to fit, down to 60% of its size, in reports, fragments and slides alike. In a `Group`,
  the values share one size, the one the widest needs, so a row of tiles reads evenly. Short
  values keep their size. This works without a script: Python writes each value's width
  (`--bf-value-ems`) and CSS sizes it from its tile's width.
- `bf.lab.Threshold`: the charts now have values on their y axis (#269). The precision–recall
  and ROC curves are labelled at 0, 0.5 and 1 on both axes, and the score histogram at 0 and at
  a round count near its tallest bar (written short, as `2k`).
- `bf.Table` from a pandas `Styler` now gets briefing's table styling: cell padding, the header
  style and the row dividers (#270). Its header cells used to run together. The Styler's own
  rules still win where they set the same property, so a highlighted cell keeps its colour, and
  a `class` set with `set_table_attributes` is kept.
- Decks: the footer of a title slide (a `Banner` alone) can be read over the banner, whatever
  its colour or image (#272). Each part of it sits on a backdrop of the page's own colours, in
  the body text colour. Other slides don't change.
- Plotly's outline maps (`px.scatter_geo`, `px.line_geo`, `px.choropleth`) now draw offline
  (#257). plotly.js downloaded their outlines from its CDN as the report opened, so offline the
  map stayed blank; briefing now embeds the outlines each map needs, once per report, from
  Natural Earth (about 55 KB for the world at 1:110m, 300 KB at 1:50m). Tile maps
  (`px.scatter_map`, `px.density_map`, `px.choropleth_map`, the `*_mapbox` ones) and Bokeh tile
  sources still need the internet: `bf.Plot` now warns `bf.OnlineMapWarning` for them, and
  `bf.validate` reports them as `online-map`.

## [0.15.0] - 2026-12-06

### Added

- `bf.inputs` (#259, experimental): fields declared in Python whose values your own `bf.HTML`
  uses in the browser, offline. `Slider`, `Range`, `Number`, `Text`, `Switch` and `Choice`,
  laid out in a row by `Bar` (`sticky=True` keeps it at the top). The HTML uses them three
  ways: `<b data-bf-value="price"></b>` shows a value in the input's `format` (Python writes
  the starting value in, so the file reads right before any script runs and in a PDF); CSS
  variables such as `var(--price)`; and `briefing.inputs.watch(element, fn)` for a script.
  `format` takes the part of Python's format specification the browser repeats exactly (`{}`,
  or text around `{:[+][,][.N][f|%]}`). An input reaches the whole report or deck, or one
  embedded fragment. Names are unique across the report. They have a JSON form (`inputs.Slider`…),
  and `bf.validate` gains the `unknown-input` code for a binding that names no input. See the
  new Inputs guide.

### Changed

- `report.js` adopts parts registered before it loads, so a script in the `<head>` can register
  one (#259). Reports without inputs are otherwise unchanged.

## [0.14.0] - 2026-11-28

### Added

- `bf.lab.RankTracker` (#243): rankings over time. A bump chart of the top positions (○ where
  an item enters, × where it leaves), and above it how much the order changed from one step
  to the next, `1 − RBO` (rank-biased overlap, extrapolated, `p = 0.9`), with the largest
  reshuffles flagged. Hover or focus an item to follow it and read its card (best, median and
  worst rank, time in the top, link). Fixed columns `date` (or `run`), `item`, `rank`, and
  an optional `url`. With `selects=`, an item selects its rows.

## [0.13.0] - 2026-11-28

### Added

- `bf.datasets.load("evals")` gains `responses` (each answer, in Markdown, over two runs, with
  the judge's rationale) and `sources` (the links each answer cites) (#239). The other tables
  keep the same rows.
- `bf.lab.ResponseCompare` (#242): answers side by side. A list of test cases, searchable
  (prompts and answers) and sorted by the largest score gap to the baseline; the case
  picked shows its prompt and each model's answer, with score chips, the sites of the links
  it cites and the judge's rationale. Answers are untrusted: Markdown with raw HTML escaped,
  images as text, and only http(s) links. With runs, each model's latest shows.

## [0.12.0] - 2026-11-28

### Added

- `bf.datasets.load("evals")` (#239): a library assistant's evaluation, as `cases`, `scores`
  and `predictions`, with planted patterns for the evaluation blocks to find: `v2` better
  overall but worse on children's books, mostly French and short; a calibrated `score`.
- `bf.lab.Threshold` (#240): choose a yes-or-no model's threshold. A slider (and the arrow
  keys) moves it; the confusion matrix, precision, recall, F1 and accuracy, the
  precision–recall and ROC curves and the scores' histograms by label follow, and a button
  jumps to the best F1. Fixed columns `score` (0 to 1) and `label`. With `selects=`, a cell
  of the matrix selects its rows in a DataDive or a DataTable, and follows the slider.
- `bf.lab.SliceCompare` (#241): where a model does worse. One row per slice of the test
  cases (a value of a column of `cases`; numbers and dates in bins), each model's mean as a
  dot with a seeded 95 % bootstrap interval, next to its overall mean. Sort by the largest
  drop from the baseline, the lowest mean, the furthest from the overall mean or size; search,
  a minimum size, metric and model switches. Fixed columns: `cases` (`case`, then slice
  columns) and `scores` (`case`, `model`, `metric`, `value`). With `selects=`, a slice selects
  its cases.

## [0.11.0] - 2026-11-28

### Added

- Linked selection reaches a `DataTable` (#238): `selects=` on a `DataProfile` or a
  `DataCompare` names a `DataDive` or a `DataTable`. A table keeps only the selected rows,
  shows the selection as a chip, and its search, sort, paging and CSV button work within
  it. A table that receives a selection carries its values for it, packed when it is big.
- `CalendarHeatmap` and `TimeHeatmap` take `selects=` (#238): a day selects its rows,
  midnight to midnight in the calendar's time zone; a time-pattern cell selects the rows
  that share its parts (every Monday at 09:00), read in its time zone; with `group=`, the
  group's column must match too.

### Fixed

- A `TimeHeatmap` with `tz=` and an hour axis no longer fails on data across the autumn DST
  change, whose repeated hour it couldn't place (#238).
- With pandas 2, a `CalendarHeatmap` or `TimeHeatmap` grouped by a categorical column drew a
  group's days without rows as zeros, not as "no data" (#238).

## [0.10.0] - 2026-11-26

### Added

- A prompt for coding agents (#234): `prompts/briefing-agent.md`, shown in the docs with a
  copy button. Tick the outputs (HTML report, slide deck, email digest, embed) and the
  freedom (strict, the default: briefing's blocks only; or open: `bf.HTML` and custom CSS
  where no block fits), fill in the reader, and paste it into `AGENTS.md`, `CLAUDE.md` or a
  system prompt. It keeps the code that reads data sources in `extract.py`, apart from
  `report.py`, and gives design rules: the answer first, headings that state a finding.
- `bf.lab.RecInspector` (#18): recommendations next to each user's history, one column per
  model. A summary per model (the share already seen, coverage, popularity against the
  history, overlap between models), then one user at a time, picked from a searchable list,
  with items marked **seen** (already in the history) and **shared** (another model
  recommends it too). Fixed columns: `history` (`user`, `item`, `timestamp`), `recs`
  (`user`, `item`, `rank`, `model`) and optional `items` (`item`, `title`), with a switch
  between titles and ids. Models and users come from `recs`: up to 4 and 100.

## [0.9.0] - 2026-11-26

### Added

- `bf.lab.DataCompare` (#17): two or more datasets compared column by column, such as train
  and test. Each column gets a line of statistics per dataset and their distributions
  overlaid (histograms on shared bins, top values, or a cumulative curve above 20 values),
  with badges for a column only some datasets have, a type that differs, and drift. Drift
  is the Jensen–Shannon distance from the first dataset by default; `distance=` takes
  `"hellinger"`, `"total_variation"`, `"psi"` or a function of your own. Rows sort by name,
  missing values, zeros, non-uniformity or distance. Statistics are computed in Python, so
  the report's size doesn't grow with the data. Controls above the rows sort them, search
  and filter them by type, and redraw the charts as percentages or counts, on a log scale,
  with each dataset's deciles.
- Linked selection (#21): `selects="dive"` on a `DataProfile` or a `DataCompare` names a
  `DataDive` in the same page, and a click on a bar highlights its rows there, joined on the
  column's name. Shift+click adds a bar of the same column; clicking it again, × on the
  chip in the DataDive, or Esc clears. A number's bar selects exactly the rows the chart
  counted in it. A target that isn't a DataDive in the page is an error (`unknown-target`
  in `bf.validate`). The script ships only with a block that sets `selects=`.

## [0.8.1] - 2026-11-26

### Added

- `export="snapshot"` takes more than one block (#226). A row of blocks side by side (a
  `Group` with `columns=2` or more, or `min_width=`) has its own camera, even without a
  `label=`. On a text that starts with a heading, the camera takes the whole section: the
  heading and the blocks after it, up to the next heading of the same or a higher level.
  The `</>` button of `export="embed"` is on rows too.

## [0.8.0] - 2026-11-25

### Added

- `bf.datasets` (#46): sample data generated on your machine from a seed, the same rows for
  the same name, size and seed everywhere, with no download or data file.
  `bf.datasets.load(name, n=, seed=, engine=)` returns a pandas, polars or pyarrow table, or a
  `bf.datasets.Tables` of several; `bf.datasets.names()` lists them: `sales`,
  `collection_log`, `corpus`, `train_test`, `recsys` and `embeddings`. A new guide shows each
  one with its columns. The project that `python -m briefing new` makes now starts from
  `collection_log`.
- `bf.Briefing(..., export="snapshot")`: a camera button on each page, labelled group,
  chart, table, text, number, alert, banner and lab block copies that block, as it is on
  screen, as a PNG image at 2× to the clipboard, ready to paste into a slide or a message
  (#215). When the clipboard is refused, the image downloads instead, named after the report
  and the block. With `export="embed"` too, both buttons sit side by side in one toolbar.
  Images, from the header's "Save as PNG" too, now leave out Plotly's own toolbar.

### Changed

- `bf.lab.DataDive` draws its dots on a canvas, from data packed by column, and stays quick
  up to 100,000 rows: the new `DataDive.MAX_ROWS` (was 10,000), measured at 0.3 s to open a
  100,000-row report and under 0.1 s to redraw (#16). Under its controls, a legend colours
  the dots and filters them: a click hides or shows a category, Alt+click shows it alone.
  New `colors=` takes a `bf.Scale`, categorical or numeric, so the dots match the report's
  other charts; without it, categories take the theme's palette. Dates read as dates on an
  axis, and categories spread their dots across their band. In prints and `save_pdf`, up to
  5,000 dots stay vector; more print as a picture.
- `bf.lab.DataDive` draws `facet_row=` and `facet_col=` (#16), which until now were accepted
  with a warning (#6): small multiples, one panel per value, on scales shared by every panel,
  in both layouts, and two more dropdowns to change them. New `buckets=` (5 by default, or
  `{"age": 4}` per column) sets how many groups a column makes: a number is cut into bins
  with round edges, and a category keeps its most frequent values plus an "other". It also
  sets the cells of a `"tile"` layout.
- Clicking a dot in a `bf.lab.DataDive` opens a card with its whole row, under the chart, with
  web addresses as links (#16). **Pin** keeps a card so two rows compare side by side; × or
  Esc closes them, and the chart rings the dots whose cards are open. New `title=` names the
  column that heads each card and tooltip; without it, a card is headed by its row number.
  Four-digit numbers such as years no longer get a thousands separator.
- A `bf.lab.DataDive` has a search box and filters, all in the page (#16). The search finds
  rows by any text in them and lists the first matches, which open their card; **+ Filter**
  adds a filter on a column, with a category's values to untick or a range for a number or
  a date. **Highlight** dims the rows that don't match, **Filter** hides them; with 100,000
  rows, a search or a filter redraws in under 0.1 s. An embedding map (precomputed `x`,
  `y` and a cluster column) is now one call: colour by cluster, search, click for the record.
- In a `bf.lab.DataDive`, changing an axis or a facet moves the dots to their new places in
  about 300 ms (up to 30,000 dots; none with `prefers-reduced-motion`) (#16). Ctrl or ⌘ +
  scroll, or a trackpad's pinch, zooms in around the pointer; dragging pans; a double-click,
  or the **+ / − / Reset** buttons, zoom from the keyboard too. A plain scroll still scrolls
  the page, with a hint on how to zoom. Zoom is shared by every panel, ticks follow it, and
  close up the dots carry their `title=`.
- `bf.lab.DataDive(thumbnails=)` names a column of pictures: data URIs, paths to PNG, JPEG,
  GIF, WebP or SVG files, or their bytes (#16). In the `"tile"` layout, dots become their
  pictures when the cells have room, framed in their colour; the tooltip and the card show
  them too. Each distinct picture is embedded once. Web addresses are refused, so the report
  still works offline. Tiles now size their dots so the fullest cell fits whole.
- The copy-embed `</>` button (and the new camera button) moved to the bottom-right corner
  of its block, clear of the toolbar Plotly draws at a chart's top right; a labelled group's
  sits just below the group, and a page's just above it, under its tab (#215). While hidden,
  the buttons no longer catch clicks meant for what is under them.

### Removed

- `CalendarHeatmap(center=)` and `TimeHeatmap(center=)`, deprecated since 0.6.0 (#196).
  Passing it raises a `BriefingError` that says what to use instead:
  `colors=bf.Scale([below, at, above], center=...)`, the same diverging scale, which every
  block can share. It is gone from the JSON schema too.

### Fixed

- Documentation: the live examples with a calendar no longer make the whole page shake in
  some browsers. A scrollbar coming and going inside an example changed its width, the
  calendar re-fitted to a new height, and the example's frame resized, over and over; the
  frames now never show a scrollbar.

## [0.7.1] - 2026-11-22

### Added

- `bf.deck.from_report(report, title=)` (experimental): a first draft of a deck from a
  report, an ordinary `Deck` to adjust before saving (#199). Each page starts a slide; in a
  `Text`, `# Heading` makes a section slide, `## Heading` starts a slide (its `{#name}`
  names it) and a `---` line starts one that keeps the title; every other block stays whole.
  A `Banner` that opens the report becomes the title slide.
- `bf.email.from_report(report, link=, page=)` (experimental): a first draft of an email
  digest from one page of a report, an ordinary `Digest` (#199). Text, numbers, alerts and
  charts stay; a `DataTable` becomes a `Table` of its first 30 rows with its formats, a
  `Select` its first panel, a `Card`, `Banner` or `Chips` their text; toggles, images, files,
  code, raw HTML and lab blocks are left out, named in one warning. Without `link=`, links
  into the report keep only their words.
- `bf.run(..., argv=["--deck"])` also writes a first draft of a slide deck from the report
  (`<out>-deck.html`), and `python -m briefing render report.json --deck deck.html` does the
  same from JSON; both experimental (#199). The decks and email guides each gain a "From a
  report" section, marked experimental.
- `bf.ExperimentalWarning`: experimental functions warn once per session that what they
  return may change in any release, without a deprecation period (#199).

### Changed

- The documentation is grouped into sections (Get started, Blocks, Reports, Slide decks,
  Email digests, Ways to write it, Look, Examples, API reference). Its landing page shows the
  three outputs side by side, and five pages are new: "How briefing works", "Links",
  "Reports", "Coding agents" and "Colours and scales" (#206).
- The README presents briefing as one grammar with three outputs (report, slide deck, email
  digest), with a quick start for each, the ways to write a report (Python, Markdown, a
  project, JSON for agents) and what's new since 0.4; its screenshot shows the current look
  (#200).

## [0.7.0] - 2026-11-22

### Added

- `bf.deck`: slide decks written from briefing's blocks (#197). `bf.deck.Deck(*slides,
  footer=)` holds `bf.deck.Slide(*blocks, title=, name=)` objects, each holding any block
  but a `Page`; a slide with only a title is a section slide. A deck has a JSON form,
  `{"briefing": 1, "slides": [{"title": ..., "blocks": [...]}]}`: `bf.to_spec(deck)` writes
  it, `bf.deck.from_spec(spec, data)` reads it, and `bf.validate` and
  `python -m briefing validate` check it. A named slide scopes names as a page does
  (`#summary/margin`).
- `bf.deck.save(deck, path)` and `bf.deck.to_html(deck)`: a deck as one self-contained HTML
  page in the report's theme, every block drawn by its own renderer (#197). Slides are
  drawn at 1280 × 720 and scaled to the window; the arrow keys, space and Page Up/Down move
  between them, `O` shows every slide, `F` goes full screen, and the address bar holds the
  slide's number (`#3`) or a name. What doesn't fit a slide shrinks, down to 70%, then
  scrolls with a "Doesn't fit" mark; a slide with more than about 120 words of text warns.
  A DataTable on a slide shows 10 rows a page.
- Printing a deck gives one slide per page, each 1280 × 720 (13.33 × 7.5 in, a 16:9
  slide), every slide as it shows: its chosen tab, its table's page (#197).
  `bf.deck.save_pdf(deck, path, slide=)` writes that PDF and `bf.deck.save_image(deck,
  path, slide=, scale=)` one image per slide (`q3_01.png`, …), from a `Deck` or a saved
  deck. `python -m briefing render` builds a deck from JSON with `"slides"`, and
  `python -m briefing pdf` and `image` export a saved deck, picking slides with `--slide`.
- A "Slide decks" guide, with a live deck; the docs show a deck example in a 16:9 frame (#197).

### Changed

- The JSON Schema's root accepts a report or a deck: the report's definition moved to
  `$defs/report`, next to `$defs/deck` and `$defs/slide`. Report JSON is unchanged and still
  format 1.

## [0.6.1] - 2026-11-22

### Added

- `bf.from_markdown(path_or_text, values=, blocks=, pages=)`: a report written in Markdown,
  with `::: block <name>` slots that Python fills and `{name}` values; errors name their
  line, and `pages=True` starts a page at each `# Heading` (#191).
- `python -m briefing new <folder>`: a small report project that runs as it is (a build
  script, its Markdown and its theme), and `bf.run(build, out=...)`, which gives a build
  script its command line: `--open`, `--max-size`, `--spec` to save its JSON, and `--diff`
  to show what changed since a saved run (#193).

## [0.6.0] - 2026-11-22

### Added

- `bf.Scale(colors, domain=, center=, steps=)`: a colour scale whose colours mean the same
  values in every block that uses it, mixed in OKLab so equal steps in value look like
  equal steps in colour; the heatmaps take it as `colors=`, and calling it with a value
  gives that value's colour. `bf.color` has the OKLab helpers (`ramp`, `mix`,
  `lightness`, …) (#175).
- `bf.Legend(scale, title=, events=)`: one legend for the blocks that share a `Scale`, and
  `legend=False` on `CalendarHeatmap` and `TimeHeatmap` to hide their own (#177).
- `bf.color.check(colors, background=, kind=)`: what makes a palette hard to read (low
  contrast, colours too close, colour-blind clashes, lightness that doesn't rise), with
  `bf.color.contrast`, `simulate` and `distance`; and `Formatting.from_accent(colour,
  dark=)`, a whole theme from one brand colour at WCAG contrast levels (#179).
- Charts in the report's theme: `Formatting.plotly_template()` and `Formatting.mpl_style()`
  give Plotly and Matplotlib the theme's font, colours and a categorical palette
  (`Formatting.categorical()`, checked for colour-blind readers). A `Scale` whose domain
  names categories is a named palette, such as party colours: `scale.mapping` feeds
  Plotly's `color_discrete_map`, and a `Legend` lists it (#39).
- `Text(text, values={...})` fills `{name}` and `{name:spec}` fields, each value shown exactly
  as written; `bf.fmt.date`, `span`, `percent` and `number` format values for prose; a
  heading ending in `{#auto}` links by a slug of its text, and `bf.slug` is public (#184).
- `Image` and `Banner` take `max_width=`, `format=` (`"webp"`, `"jpeg"`, `"png"`) and
  `quality=` to scale a picture down and re-encode it on the way in, with Pillow from a new
  extra, `briefing[pillow]`; the size warning suggests them when a picture is the heaviest
  part (#186).
- `bf.diff(old, new, keys=)`: what changed between two runs, as a report: numbers with their
  change, table rows added, removed and changed, text line by line, and blocks added or
  removed, matched by their link names. A run can be a `Briefing` or the JSON an earlier
  run saved (#30).
- `bf.email.Digest(...)` and `bf.email.to_message(digest, subject=...)`: a short digest of a
  few blocks built for mail apps (inline styles, charts as attached PNG images, a plain-text
  part, a button to the full report), as a standard `EmailMessage` you send your own way;
  `to_eml` writes it to a file to preview (#42).

### Changed

- The agent reference (`python -m briefing reference`, `llms-full.txt`) may now grow to
  100 KB, up from 25 KB, so every block keeps its full option list as the grammar grows.

### Deprecated

- The heatmaps' `center=`: pass `colors=bf.Scale([below, at, above], center=...)` instead.
  It warns from 0.6.0 and goes in 0.8.0 (#175).

## [0.5.0] - 2026-11-22

### Added

- `DataTable(wrap=["Note"])` (or `wrap=True`): long text wraps within a readable width
  instead of making the table scroll sideways (#151).
- `CalendarHeatmap` events take an optional `color` column (any CSS colour) for their dot,
  band, outline and legend entry; without it they keep the theme's accent (#152).
- `CalendarHeatmap(start=, end=)`: the first and last day shown, whatever the data covers,
  so calendars side by side line up week for week. Rows outside the span are left out with
  a warning naming how many; events outside it aren't drawn (#153).
- `group_order=[...]` on `CalendarHeatmap` and `TimeHeatmap`: the listed groups first, in
  that order, then the others by name (#154).
- `Banner(kicker="Data through Nov 20, 2026")`: one short muted line of plain text above
  the banner's text (#155).
- `bf.TabStyle(layout=, full_width=, sticky=, size=, variant=)`: how tabs look, for the
  page tabs (`Briefing(tabs=...)`) or one Select (`Select(style=...)`). Tabs can be
  centred or stretched to equal shares, run their line edge to edge, stay at the top while
  scrolling, come in three sizes, and be underlined, pills or boxed. Reports that set no
  style render as before (#22).
- `Briefing(header=bf.Header(subtitle=, author=, logo=, as_of=, tz=))`: a subtitle with
  inline Markdown, an author, an embedded logo, a "Data as of" date beside the render time,
  and a time zone for the times shown (#25).
- `BigNumber(prev_value=, change_as=, higher_is_better=, format=, sparkline=)`: the change,
  its arrow and its colour computed from the previous value (as a percent, an absolute
  difference or percentage points), the numbers formatted, and a small trend line (#35).
- `Group(min_width="16rem")`: as many cells per row as fit, each at least that wide, up to
  `columns` (#27).
- `bf.Chips([...])`: a wrapping row of pills, each text or a `bf.Chip(text, tooltip=, color=)`;
  `BigNumber(accent=)` puts a colour stripe on the card. Both take `"up"`, `"down"`,
  `"accent"` or a CSS colour; `Formatting(up_color=, down_color=)` set the theme's up and
  down colours, which a BigNumber's ▲ and ▼ now use too (#27).
- `bf.Card(*blocks, title=, icon=, tags=, link=)`: a framed box with a heading line around
  blocks stacked in one column; with `link=` the whole card leads to a block or heading
  (#27).

### Changed

- Captions, `Alert` titles and messages, and `BigNumber` headings render inline Markdown
  (bold, italics, code, links); raw HTML in them stays escaped, and block syntax stays text.
  A caption that already holds `*`, backticks or `[…](…)` may now be formatted: write `\*`
  to keep it literal (#26).
- The default report name, "Report", is no longer shown as a title: a report with an export
  menu and no name shows only the date and the menu (#25).
- On tablets (641–960 px wide, on screen), a `Group` of three or more columns shows two per
  row instead of squeezing every column; phones still stack, and print keeps every column
  (#27).
- Theme presets use only fonts every system has, so a preset looks the same to every reader
  (#28). Inter, DM Sans, IBM Plex Sans and Lora were named but never embedded, so most
  readers saw a fallback. The default is now the system UI font; `corporate()` a
  Helvetica-style sans, `minimal()` a geometric sans (Avenir, Corbel, URW Gothic),
  `ocean()` a humanist sans (Seravek, Calibri, Ubuntu) and `warm()` a serif (Charter,
  Cambria). Each stack names a font from macOS, Windows and Linux.

### Removed

- `CalendarHeatmap`'s hour view (`views=("hours",)` or `("days", "hours")`), deprecated
  since 0.2.2: it raises an error that points to `bf.lab.TimeHeatmap(df, date=...,
  rows="weekday", columns="hour")`. `views=("days",)` still works (#111).

### Fixed

- Alerts in dark themes: their backgrounds and text were fixed light colours; each level now
  keeps its hue mixed with the theme's background and text, readable (4.5:1) in every preset
  (#167).
- Dropdown Selects are accessible: the menu is named after the Select's `label` ("Choose a
  view" without one, not "Select view"), each panel is a region named after its option and
  tied to the menu with `aria-controls`, the keyboard switches panels as it moves through
  the options, and nested dropdowns keep to their own panels (#29).
- Tables read in dark themes: their stripes and the DataTable header hover were fixed light
  greys (`#fafafa`, `#f0f0f0`); they now take the theme's surface and border colours (#150).
- `CalendarHeatmap`: a multi-day event no longer outlines every day it covers, which hid the
  data under it; its band says where it runs, and its days still name it in their tooltip (#152).

## [0.4.1] - 2026-11-20

### Fixed

- A wide `DataTable` (long text, many columns) inside a `Group` or a `Page` widened the
  whole report instead of scrolling in its own box, since every page is a `Group`; a
  `Group`'s cells may now shrink below their content's width.
- `lab.TimeHeatmap`'s legend said "no such date" for grids with no blank cell, such as month
  by year; it now does only when a cell can't exist.

## [0.4.0] - 2026-11-20

### Added

- A copy-embed button for readers (#124). `bf.Briefing(..., export="embed")` puts a `</>`
  button on each page, labelled group, chart, table, text, number, alert, banner and lab
  block: it copies that part as an embed fragment (as `bf.stringify(..., full_html=False)`
  makes), CSS, scripts and chart runtime included, to paste into another page. What is
  copied is the report as it was made, not as clicks left it: the report carries a
  compressed copy of its untouched blocks. Where copying is refused, the code shows in a
  dialog. The buttons never print or export. A report without `"embed"` is unchanged.
- Reports as JSON (#31). `bf.to_spec(report)` gives a report's JSON form (each block as
  `{"type": "Text", ...}` with the constructor's parameters as keys) and the dataframes and
  figures it names by reference; `bf.from_spec(spec, data)` builds the report back, byte for
  byte the same. With `to_spec(..., inline=True)`, tables, Plotly and Altair charts and
  images go into the JSON when they come back exactly the same. `bf.validate(spec, data)`
  (or `bf.validate(report)`) returns every problem as a `bf.Diagnostic` with a code, a JSON
  Pointer to where it is, a message and a hint, and never raises: unknown types and
  options, wrong types, unknown references, duplicate names, empty containers, a block's
  own checks and warnings, and whatever stops the report from rendering. `bf.schema()`
  returns the format's JSON Schema, which also ships as `briefing/schema/v1.json`. A
  `Select`'s `type` is written `"select_type"` in JSON, since `"type"` names the block.
- A reference for agents, shipped with the package (#32). `python -m briefing reference`
  prints it: how to write, check and render a report's JSON, every block and option with
  its type, default and description, the diagnostic codes and a complete example. It is
  generated from the block classes, so it matches the installed version. The command line
  gains `validate` (exit status 1 on an error, `--json` for a JSON list) and `render` for
  report JSON, both taking referenced tables as `--data name=file.csv` (or `.parquet`), and
  `skill --install`, which writes a Claude Code skill pointing to the reference into
  `.claude/skills/briefing/`. The docs publish the reference as `llms-full.txt`, with an
  `llms.txt` index.
- A size budget (#38). `bf.save` and `bf.stringify` warn when a report is bigger than
  `max_size`, 10 MB by default, and name its largest parts with their place in the
  report: `DataTable "orders" at /blocks/2 (9.1 MB), the Plotly runtime (2.0 MB)`. Chart
  runtimes and the copy-embed data count. `max_size="25 MB"` or a number of bytes changes
  it, `None` turns it off. `bf.validate` and `python -m briefing validate --max-size`
  report it as a `too-big` warning.
- Big tables weigh less (#38). A `DataTable` of more than 1,000 rows keeps its first page
  in the HTML and its rows compressed, unpacked by the page's script as the report opens:
  10,000 rows × 10 columns of decimals go from 5.0 MB to 1.8 MB, of whole numbers from
  1.3 MB to 0.3 MB. It sorts, searches, pages and prints as before; without JavaScript it
  shows its first 25 rows and says how many more there are. Up to 1,000 rows, nothing
  changes.
- Chart runtimes are compressed (#38). Plotly's and Vega's runtimes are stored deflated
  and unpacked by the report as it opens, before any chart draws, with no network and no
  newer browser feature: a report with one Plotly chart goes from 4.9 MB to 2.0 MB, one
  with an Altair chart from 0.9 MB to 0.5 MB. Fragments, `embed_assets` and copy-embed
  copies carry them the same way, and charts look and behave as before.
- Number formats and links in `DataTable` cells (#33). `formats={"revenue": "€ {:,.0f}",
  "share": "{:.1%}", "day": "{:%d %b %Y}"}` shows a column with a Python format string or a
  function, while cells still sort by their value. `links={"doi": "https://doi.org/{}",
  "title": "{url}"}` makes a column's cells links, from the cell's value or another column
  of the row; only `http(s)://` and `mailto:` URLs become links (the rest stays text, with
  a warning), and they open in a new tab. Big tables pack the formatted text and the links.
- A CSV download for `DataTable` (#34). `download=True` puts a "CSV" button above the table:
  it downloads the rows matching the reader's search, in their order, every page, with raw
  values rather than the formatted text, as UTF-8 with a byte-order mark; formula-like text
  is escaped. Off by default; it never prints or appears in exports.
- `Image` and `Attachment` blocks (#36). `bf.Image(path_or_bytes, caption=, alt=, width=)`
  embeds a PNG, JPEG, GIF, WebP or SVG as a data URI, at its natural size or `width`,
  described by `alt` or its caption. `bf.Attachment(path)`, `bf.Attachment(data,
  filename=)` or `bf.Attachment(dataframe, filename="orders.csv")` puts a file in the report
  for readers to download, with no server: any file type, text files stored compressed, a
  dataframe as the same CSV as a `DataTable`'s button. Both have a JSON form, a copy-embed
  button, and count towards the size budget.
- `lab.TimeHeatmap`, for time patterns (#111). `bf.lab.TimeHeatmap(df, date=, rows="weekday",
  columns="hour")` crosses two units of one date column (`hour`, `weekday`, `day`, `week`,
  `month`, `quarter`, `year`): when runs happen, seasonality, month-end effects, year over
  year. Counts and sums are averaged per occurrence of their cell, so a weekday that
  appears more often doesn't count double; cells that can't exist (31 February) are left
  blank. It shares the calendar's options, legend, tooltip, width fitting and
  `on_click="rows"`.

### Changed

- pandas is a core dependency (#40): `Table`, `DataTable`, the lab blocks and tables written
  in JSON need it, even for polars data. `import briefing` still imports it only when a
  table needs it. A chart from a library older than briefing supports (Plotly 5, Altair 5,
  Matplotlib 3.7, Bokeh 3) shows which version it needs in place of the chart.

- `Banner` no longer warns about images over 2 MB on its own: the size budget names a
  heavy image when the report is over it (#38). `Banner.MAX_IMAGE_BYTES` is gone.

### Deprecated

- `CalendarHeatmap`'s hour view (`views=("hours",)`), deprecated since 0.2.2, now has its
  replacement, `lab.TimeHeatmap(rows="weekday", columns="hour")`, and goes in 0.5.0 (#111).

### Removed

- The extras that added nothing (#40): `[pandas]` (pandas is in the core), `[plotly]`, `[bokeh]`,
  `[matplotlib]` and `[charts]` (`Plot` uses the library you already have), and `[email]`
  (there is no email feature yet; it comes back with it). An old `pip install
  "briefing[plotly]"` still installs briefing, with a warning from pip. `[altair]`, `[lab]`,
  `[image]`, `[docs]` and `[dev]` stay.

- `Briefing(export="pdf")`, deprecated since 0.2.4, now raises an error that says what to use
  instead: Ctrl+P (or ⌘P) to print, with the same print layout, or `bf.save_pdf` for a file.

## [0.3.0] - 2026-11-20

### Added

- Every report says which version of briefing made it: a footer line, "Made with briefing
  0.3.0", and `<meta name="generator">` in the page head. `Briefing(footer="Analytics team")`
  puts text before that line; the line itself can't be turned off (#23).
- Fragments to embed in other pages, like Plotly's `full_html=False` (#122).
  `bf.stringify(chart, full_html=False)` (and `bf.save(..., full_html=False)`) gives one
  `<div class="bf-embed">` that carries its theme, scopes every CSS rule to itself, starts
  every id with its `embed_id` and initialises only its own scripts, so several fragments,
  dark and light, share a page. `include_assets=False` with `bf.embed_assets(blocks)` sends
  the CSS, scripts and chart runtimes once. A host's rules for plain elements and a changed
  root font size don't reach the fragment. New guide: "Embed in other pages".
- Links to pages, tabs and headings (#24). A block's `name=` is now its link:
  `report.html#detail` opens the page named `detail`, `#detail/by-region` a tab or block
  named `by-region` in it, and `## Methodology {#methodology}` names a heading
  (`#detail/methodology`). Opening a link selects its page and tab, opens any toggle around it
  and scrolls to it, also offline. Choosing a tab puts its link in the address bar without a
  history entry, so a reload keeps it open. Named headings show a copy-link icon on hover. A
  name used twice in one page raises an error.
- `Formatting.to_css_vars(selector=":root")` takes the selector to put the theme on, so a
  theme can apply to one element instead of the whole page (#123).

### Changed

- The report's scripts now work inside the root they are given instead of on the whole page:
  `window.briefing.init(root)` wires up tabs, toggles, tables, calendars and the export menu
  in that root, once. A full report calls `briefing.init(document)`, so it behaves as before;
  this lets two briefing outputs share a page later (#123).

### Removed

- The names deprecated in 0.2 are gone, as their warnings announced: `bf.Blocks`,
  `bf.BaseBlock`, `bf.save_report` and `bf.stringify_report` (use `bf.Briefing`, `bf.Block`,
  `bf.save` and `bf.stringify`), and `bf.DataProfile` / `bf.DataDive` at the top level (use
  `bf.lab.DataProfile` / `bf.lab.DataDive`). Each old name now raises an `AttributeError` that
  says what to use instead. `Plot(scale=...)`, which had no effect, is removed too: size the
  figure in its plotting library.

### Fixed

- A `Text` or `HTML` block that leaves a comment, a tag or a `<script>`, `<style>` or
  `<textarea>` open, such as a line starting with `<!-- draft note`, no longer hides
  everything after it: the later blocks, the footer and the report's script, so tabs stopped
  working. briefing closes what is left open at the end of the block. Found by the new
  property tests (#45).
- `bf.lab.DataProfile` no longer fails with "cannot convert float NaN to integer" on a
  numeric column whose values span more than the largest float, such as -1e308 and 1e308.
  The new property tests found it (#45).

## [0.2.4] - 2026-11-17

### Fixed

- The export menu's "Save as PNG" keeps a 32 px margin of page background around the report,
  so content no longer touches the edge of the image (#119).

### Deprecated

- `bf.Briefing(..., export="pdf")` no longer adds a "Print" button: it only opened the
  browser's print dialog, which Ctrl+P / ⌘P opens with the same print layout. It still runs,
  with a `DeprecationWarning`; from 0.4.0 it raises an error. Use `export="png"` for the
  "Save as PNG" button, and `bf.save_pdf` for a PDF file (#119).

## [0.2.3] - 2026-11-07

### Fixed

- `Group` rejects a `columns` that isn't a whole number of 1 or more, and `widths` that
  aren't positive numbers, with a `BriefingError`. They used to be accepted and wrote invalid
  CSS, so the browser dropped the layout without saying so (#98).
- `Table` with a pandas `Styler` gives the same bytes on every run: its ids and CSS selectors
  come from the report instead of the random uuid pandas picks. The `Styler` you pass keeps
  its own uuid (#101).

## [0.2.2] - 2026-11-04

### Added

- `lab.CalendarHeatmap`: hovering a day, an hour or an event band shows a tooltip at once,
  styled with the theme: the date (now with its weekday) in bold, the exact value, "below
  target …" and the day's events. It also opens on keyboard focus and on tap, stays inside
  the window, and never prints. The browser's slower built-in tooltip no longer doubles up;
  without JavaScript it is still there (#109).

### Changed

- `lab.CalendarHeatmap` names every weekday row of the day calendar, not just Mon, Wed
  and Fri (#113).

### Deprecated

- `lab.CalendarHeatmap`'s hour view, `views=("hours",)` or `("days", "hours")`, raises a
  `DeprecationWarning`. It still works; a dedicated time-pattern heatmap (weekday × hour,
  weekday × month, …) is planned to replace it, and the hour view will be removed in 0.4.0
  at the earliest, never before that replacement ships (#111).

### Fixed

- `lab.CalendarHeatmap(week_start="sunday")` put each weekday label one row off ("Sun"
  on the Monday row); every label now sits on its own row (#113).
- `lab.CalendarHeatmap` shows values exactly: a non-integer of 10,000 or more read
  `1.235e+04` in the tooltip and the legend; it now reads `12,345.67` (#109).

## [0.2.1] - 2026-11-04

### Changed

- `lab.CalendarHeatmap` fits the width available to it, the report's or its `Group`
  column's, instead of a fixed size: a year fills a full-width report, and in a column it
  shrinks to fit instead of widening the column and overflowing the page. Cells stay
  between 0.6× and 2× their natural 11 px (a short range stops at 2×; below 0.6× the
  calendar scrolls inside its block); labels change size at half that rate and legend
  swatches follow the cells. When printed it shrinks to fit the sheet instead of being cut
  off (#106).

## [0.2.0] - 2026-11-04

### Added

- Printing a report (or saving it as PDF from the browser) shows everything: every
  page and tab prints under its label, with each top-level `Page` on a new sheet;
  toggles print open; search boxes, pagination, tab bars, dropdowns and DataDive
  selectors are hidden; a `DataTable` prints up to 1,000 rows matching its search,
  with a note giving the total; charts are resized to the paper's width and KPI
  groups, charts and alerts avoid splitting across sheets; colours print. The
  screen layout is restored afterwards (#37).
- `bf.save_image(report, "q1.png", page="all")` renders report pages as PNG, JPEG or
  WebP in headless Chromium, offline: one image per top-level `Page` (named after it),
  or one page by title, `name` or index; `width` and `scale` set the pixel size;
  `size="og" | "square" | "portrait"` shrinks the page to fit a social-card size
  without cropping; `expand=True` opens toggles first. Accepts a `Briefing` or a saved
  `.html`. New extra: `pip install "briefing[image]"` (Playwright), then
  `playwright install chromium` (#49).
- `bf.save_pdf(report, "q1.pdf", page="all", paper="a4", landscape=False)` writes the
  report as one PDF with the print layout: each top-level page on a new sheet, text
  selectable, links clickable, charts vector. One page by title, `name` or index;
  `paper` is `a4`, `letter`, `legal`, `a3` or `a5` (#49).
- Command line for saved reports: `python -m briefing image report.html --page all -o out/`
  and `python -m briefing pdf report.html -o report.pdf`, with the same options as
  `save_image` / `save_pdf` and `--help` (#49).
- Opt-in export menu: `bf.Briefing(..., export=("png", "pdf"))` adds "Save as PNG" (the
  open page, drawn in the reader's browser at 2×, no library, no network) and "Print"
  to the report header. Reports without `export=` contain no export code. Best effort:
  Bokeh's iframe charts and WebGL Plotly traces come out blank in the PNG. The menu
  never appears in prints, PDFs or `save_image` images (#49, #100).
- `bf.lab.CalendarHeatmap(df, date="run_at", value=None, agg="sum")`: a GitHub-style
  calendar, one cell per day and weeks as columns, drawn as SVG in Python. It counts
  rows or aggregates a value per day; runs continuously across year boundaries with
  month labels and a year marker; shows days without data differently from zeros;
  `group=` stacks one calendar per group on a shared scale; `colors=` replaces the
  GitHub greens and `center=` gives a diverging scale; `expected=` (a number, a
  date-indexed Series or a DataFrame) flags days below target; `events=` marks single
  days and multi-day spans; each day has a tooltip (#19).
- `CalendarHeatmap(views=("days", "hours"))` adds a 7 × 24 weekday-by-hour grid, with
  tabs between the views, and `tz="America/Montreal"` converts timezone-aware timestamps
  (naive timestamps and plain dates are left on their own day) (#19).
- `CalendarHeatmap(on_click="rows")`: clicking a day or an hour (or pressing Enter on
  it) lists the rows behind it in a panel, shown as plain text, up to 50 per cell with a
  note when there are more (#19).
- `bf.Banner(md, image=..., text_position=50, opacity=80, side="right", fade=True)`: markdown
  text over a background image, as a report cover or section opener. The text sits on a
  veil of the theme background that eases in over 20 % of the width; `height`, `focus`
  and `alt` are optional; at phone width the image stacks above the text. The image (a
  path or bytes) is embedded once; files over 2 MB warn. `Formatting` gains a
  `--bf-bg-rgb` token for the veil (#50).
- `bf.Banner(..., fade=False)`: one uniform veil at `opacity` over the whole image, for
  full-width backgrounds and textures; the text still follows `text_position` (#50).
- API reference documentation, built with Sphinx (`nox -s docs`): every public block
  and function in `briefing` and `briefing.lab` documents each argument and gives an
  example. New extra: `pip install "briefing[docs]"` (#41).
- Documentation guides with a live gallery: a quick start, one guide per block family,
  themes, notebooks, printing and export, the lab, recipes and the changelog. Every
  example runs when the docs are built and is embedded as the report it saves; a test
  runs the same examples against the report contract (#41).
- The documentation is at https://briefing.readthedocs.io; the README is now a short
  pitch and quick start that links to it, and the package metadata gains a
  `Documentation` URL (#41).

## [0.1.2] - 2026-11-03

Bug fixes after 0.1.1, plus one rendering change: a `BigNumber` change with no
direction is now shown neutral.

### Changed

- `BigNumber`: a `change` without `is_upward_change` is now shown neutral (no arrow, muted
  colour) instead of a red ▼, matching what the docs and the warning said; the warning is
  gone. `is_positive_intent` alone now colours a change without adding an arrow (#71).

### Fixed

- A hovered `Toggle` header is readable in dark themes: its background now comes from the
  theme instead of a hard-coded light grey (#73).
- Two Matplotlib figures in one report no longer share DOM ids: each inline SVG's ids
  (and the clip-path, marker and glyph references to them) get the figure's own prefix,
  so no reference resolves into another figure (#56).
- `bf.preview(...)` has a readable `repr` instead of one with a memory address, so
  notebook outputs are stable from one run to the next (#82).

## [0.1.1] - 2026-11-03

Makes the README true: every feature it describes now works as described,
offline, and is covered by HTML contract tests and browser tests. Also fixes
two script-injection bugs and two crashes on infinite values found by those
tests. New core dependencies: Pygments and latex2mathml.

### Security

- The report `name` (tab title and header) is now HTML-escaped. Before, markup in it
  was inserted as-is, so a name such as `<img src=x onerror=...>` ran script (#54).
- `DataDive` escapes the JSON it embeds, so a column name or value containing
  `</script>` or `<!--` can no longer end its `<script>` tag and inject markup (#55).

### Added

- Notebook previews: every block and `Briefing` has a `_repr_html_`, so it displays itself
  as the last expression of a cell, as a complete report in its own `srcdoc` iframe that
  grows to fit its content. Previews no longer share ids, CSS or scripts with each other
  or the notebook. `bf.preview(blocks, name=, formatting=)` previews with a name or
  theme (#12).
- `BigNumber(is_positive_intent=...)` sets the change colour apart from the arrow, so
  "went up, and that's bad" shows ▲ in red. Calls without it render as before (#14).

### Deprecated

- `Plot(scale=...)` never had an effect. It now emits a `DeprecationWarning` and will be
  removed after 0.2: size the figure in its plotting library instead, for example
  Matplotlib's `figsize` (#7).

### Fixed

- `DataTable` no longer crashes on infinite values: `inf` and `-inf` display as such and
  sort at the ends of the column (#60).
- `DataProfile` no longer crashes on infinite values: min/max show `inf` / `-inf`, an
  `infinite` row counts them, and the histogram is built from the finite values (#79).
- `mypy src/briefing tests` passes again with beautifulsoup4's own type hints;
  the `dev` extra now requires `beautifulsoup4>=4.14` (#48).
- pandas 3: `DataDive` trims long strings to 64 characters again. pandas 3's
  default `str` dtype (and the `"string"` dtype on pandas 2) skipped the trim,
  which only looked at `object` columns. CI now tests pandas 2 and 3 (#11).
- `DataTable`: clicking a column header now reorders the rows. Before, sorting only
  changed which rows landed on the current page, in their original order (#1).
- `DataTable` sorts by value: dates chronologically, numbers by their full value
  (also when shown as `1.23457e+06` or with thousands separators), and empty cells
  last in both directions. Cells carry a `data-sort` key where the text isn't enough (#2).
- Reports with Plotly or Matplotlib charts are now byte-identical from one render to
  the next (with `now=` or `SOURCE_DATE_EPOCH`): Plotly div ids and Matplotlib SVG
  id salts come from the render, and the SVG no longer embeds its creation date (#10).
- `Text` renders markdown pipe tables, styled like `Table` blocks (#4).
- `HTML` blocks get the same paragraph, list, heading, link, code, blockquote and
  table spacing as `Text`, instead of none at all; inline styles still win (#47).
- `Code` blocks are syntax-highlighted with Pygments (new core dependency). Token
  colours and the block itself follow the theme, light or dark, instead of a fixed
  dark palette; an unknown language shows plain text (#5).
- A Plotly chart inside a `Toggle` fills its width when the toggle opens, instead of
  staying at Plotly's 700 px default. Charts are also resized when a tab or dropdown
  panel is shown (#9).
- Altair charts work offline: the Vega runtime is embedded once per report (about
  880 KB) and charts are drawn in the page instead of a CDN-loading iframe. The
  `altair` and `charts` extras now include `vl-convert-python`, which supplies the
  runtime; without it an Altair chart shows an install hint. The offline warning is
  gone (#8).
- `DataDive` warns when `facet_row` or `facet_col` is passed: they were validated, then
  silently ignored. Faceting is planned for DataDive v2; the README no longer lists them (#6).
- The README and docstrings match the code (#13):
  - `HTML` (and raw HTML in `Text`) is inserted as-is; scripts run.
  - `[email]` is reserved for the upcoming email digest; there is no email feature yet.
  - `DataProfile` lists the stats it actually shows (median, not quartiles; no gap
    detection).
  - The missing `demo/` section is replaced by `examples/`.
  - No docstring uses the old `fl.` prefix.
  - Every README example now runs as written, offline, in the test suite.
- `Formula` now displays typeset math: LaTeX is converted to MathML when the report is
  rendered, with no JavaScript. Before, readers saw the raw `\(...\)` source.
  LaTeX that can't be converted shows its source with a visible note and a
  `UserWarning`. New core dependency: `latex2mathml` (#3).

## [0.1.0] - 2026-09-09

First public release.

### Added

- **Block grammar + self-contained HTML renderer.** `Briefing` document root
  composed of blocks: `Text`, `HTML`, `Code`, `Formula`, `BigNumber`, `Alert`,
  `Group`, `Select`, `Toggle`, `Page`, `Plot`, `Table`, `DataTable`. Output is
  a single `.html` file with all CSS/JS inlined — no CDN, works offline.
- **`briefing.lab`** subpackage for richer custom visualisations —
  `DataProfile` (per-column stats, inline SVG) and `DataDive` (Facets-style
  interactive dot explorer). `pip install briefing[lab]`.
- **Zero visualisation-library dependencies in the core.** `Plot` accepts a
  Plotly / Altair / Matplotlib / Bokeh figure and imports that library only
  when handed one of its figures. Opt-in extras: `briefing[plotly]`,
  `[altair]`, `[bokeh]`, `[matplotlib]`, and `[charts]` for all four.
- **Dataframe-agnostic intake.** `Table` / `DataTable` accept polars, pyarrow,
  `__dataframe__` objects and plain dicts; pandas is an optional extra
  (`pip install briefing[pandas]`) used as the internal engine.
- **Theming** — five presets plus full CSS-token control via `Formatting`.
- **Byte-reproducible output** — `render_report(now=...)` /
  `SOURCE_DATE_EPOCH`, so rendered files diff cleanly.
- **Renderer registry** (`@renderer_for` + MRO lookup) so a block subclass
  inherits its base's renderer.
- Ships inline type hints (`py.typed`). Python 3.11+.

[Unreleased]: https://github.com/jeanmidevacc/briefing/compare/v0.19.2...HEAD
[0.19.2]: https://github.com/jeanmidevacc/briefing/compare/v0.19.1...v0.19.2
[0.19.1]: https://github.com/jeanmidevacc/briefing/compare/v0.19.0...v0.19.1
[0.19.0]: https://github.com/jeanmidevacc/briefing/compare/v0.18.0...v0.19.0
[0.18.0]: https://github.com/jeanmidevacc/briefing/compare/v0.17.0...v0.18.0
[0.17.0]: https://github.com/jeanmidevacc/briefing/compare/v0.16.2...v0.17.0
[0.16.2]: https://github.com/jeanmidevacc/briefing/compare/v0.16.1...v0.16.2
[0.16.1]: https://github.com/jeanmidevacc/briefing/compare/v0.16.0...v0.16.1
[0.16.0]: https://github.com/jeanmidevacc/briefing/compare/v0.15.2...v0.16.0
[0.15.2]: https://github.com/jeanmidevacc/briefing/compare/v0.15.1...v0.15.2
[0.15.1]: https://github.com/jeanmidevacc/briefing/compare/v0.15.0...v0.15.1
[0.15.0]: https://github.com/jeanmidevacc/briefing/compare/v0.14.0...v0.15.0
[0.14.0]: https://github.com/jeanmidevacc/briefing/compare/v0.13.0...v0.14.0
[0.13.0]: https://github.com/jeanmidevacc/briefing/compare/v0.12.0...v0.13.0
[0.12.0]: https://github.com/jeanmidevacc/briefing/compare/v0.11.0...v0.12.0
[0.11.0]: https://github.com/jeanmidevacc/briefing/compare/v0.10.0...v0.11.0
[0.10.0]: https://github.com/jeanmidevacc/briefing/compare/v0.9.0...v0.10.0
[0.9.0]: https://github.com/jeanmidevacc/briefing/compare/v0.8.1...v0.9.0
[0.8.1]: https://github.com/jeanmidevacc/briefing/compare/v0.8.0...v0.8.1
[0.8.0]: https://github.com/jeanmidevacc/briefing/compare/v0.7.1...v0.8.0
[0.7.1]: https://github.com/jeanmidevacc/briefing/compare/v0.7.0...v0.7.1
[0.7.0]: https://github.com/jeanmidevacc/briefing/compare/v0.6.1...v0.7.0
[0.6.1]: https://github.com/jeanmidevacc/briefing/compare/v0.6.0...v0.6.1
[0.6.0]: https://github.com/jeanmidevacc/briefing/compare/v0.5.0...v0.6.0
[0.5.0]: https://github.com/jeanmidevacc/briefing/compare/v0.4.1...v0.5.0
[0.4.1]: https://github.com/jeanmidevacc/briefing/compare/v0.4.0...v0.4.1
[0.4.0]: https://github.com/jeanmidevacc/briefing/compare/v0.3.0...v0.4.0
[0.3.0]: https://github.com/jeanmidevacc/briefing/compare/v0.2.4...v0.3.0
[0.2.4]: https://github.com/jeanmidevacc/briefing/compare/v0.2.3...v0.2.4
[0.2.3]: https://github.com/jeanmidevacc/briefing/compare/v0.2.2...v0.2.3
[0.2.2]: https://github.com/jeanmidevacc/briefing/compare/v0.2.1...v0.2.2
[0.2.1]: https://github.com/jeanmidevacc/briefing/compare/v0.2.0...v0.2.1
[0.2.0]: https://github.com/jeanmidevacc/briefing/compare/v0.1.2...v0.2.0
[0.1.2]: https://github.com/jeanmidevacc/briefing/compare/v0.1.1...v0.1.2
[0.1.1]: https://github.com/jeanmidevacc/briefing/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/jeanmidevacc/briefing/releases/tag/v0.1.0
