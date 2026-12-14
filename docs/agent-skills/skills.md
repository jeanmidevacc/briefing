# The three skills

briefing ships one skill per output. Each turns a source (a report, notes or data) into one
Markdown file, checks it with `validate` against that output's rules, and renders it:

| Skill | Makes | Its rules |
| --- | --- | --- |
| `briefing-deck` | A slide deck for a talk, and its PDF | About 120 words a slide, titles that state findings, a source on data slides, tables of 7 rows |
| `briefing-report` | A report to read, and its PDF | The answer first, headings that state findings, a source for each chart and table |
| `briefing-email` | An email to send: a preview and a `.eml` | About 200 words, a subject under 60 characters, a link to the full report |

```bash
python -m briefing skill --markdown --install            # the three
python -m briefing skill --markdown --as deck --install  # only briefing-deck
python -m briefing skill --markdown --as deck            # print it
```

Each skill holds the workflow and nothing else. The format and the rules live in briefing, and
the skill reads them from the version installed, every time, with
`python -m briefing reference --markdown --as deck` (or `report`, or `email`): the front matter,
the structure, every directive, the charts, that output's rules, and a complete example, in
about 200 lines. Quality comes from `validate`, not from the model, so every agent meets the
same rules.

## The workflow

Every skill has the same eight steps; the outline and the end change with the output. Step 3
matters most: **a skill never invents a number, a comparison or a source.** What the source
doesn't say stays out, and the skill ends by listing what was missing, so you can fill it in.

`briefing-deck`, as `python -m briefing skill --markdown --as deck` writes it:

```{briefing-skill} deck
```

Step 6 is where the rules below come in: the skill fixes every error and every warning, or
says why a warning stays ({ref}`a-warning-that-stays`).

(briefing-deck-rules)=
## briefing-deck

For a talk: about one slide a minute, one finding a slide, its title stating it. `validate`
points each warning at the line its slide starts on.

| Code | The slide… | What to do |
| --- | --- | --- |
| `long-slide` | holds more than about 120 words of text | Shorten it, or split it over two slides with a `---` line |
| `long-title` | has a title of more than 12 words | Say the point in fewer words, the rest on the slide |
| `long-table` | holds a table of more than 7 rows | Keep the rows that make the point; a whole table kept in an appendix (`# Appendix`) is a warning that stays |
| `missing-source` | shows a chart, a table or numbers, with no source from the slide (`Source: …`) or the front matter (`source:`) | Give its source; if the source gives none, ask for it rather than writing one |

(briefing-report-rules)=
## briefing-report

For reading: the answer first, then one heading per finding, each stating it.

```{briefing-skill} report
```

| Code | The report… | What to do |
| --- | --- | --- |
| `answer-first` | opens with something other than its answer | Open with a heading that states what was found, or with `::: kpis`, `::: number` or `::: message` |
| `label-heading` | has a `##` heading that names a topic ("Overview", "Revenue") | Say what was found: "Revenue fell 11% in December" |
| `missing-source` | shows a chart or a table with no source from its section (`Source: …`) or the front matter (`source:`) | Give its source; if the source gives none, ask for it rather than writing one |
| `long-table` | holds a table of more than 20 rows | Keep the rows that make the point; from Python, give the whole table as a `DataTable` (sortable and paged) |
| `left-out` | holds `::: agenda` or `::: closing`, which only a deck shows | Leave it, for the deck; or drop it |

(briefing-email-rules)=
## briefing-email

For the inbox: the answer and its numbers, and a button to the full report for the rest.

```{briefing-skill} email
```

| Code | The email… | What to do |
| --- | --- | --- |
| `long-email` | holds more than about 200 words | Keep the answer and the numbers; the full report has the rest |
| `long-subject` | has a title (its subject) of more than 60 characters | Say the point in fewer: mail apps cut the rest |
| `missing-link` | has no `link:` to the full report | Add `link: https://…` to the front matter |
| `long-table` | holds a table of more than 30 rows | Keep the rows that make the point; the email shows the first 30 |
| `left-out` | holds something an email can't show: a picture, `::: steps`, `::: timeline`, `::: agenda` or `::: closing` | Leave it, for the deck or the report; or drop it, and put the point in words |

## Errors, whatever the output

An error stops `render`, which then writes nothing; `validate` lists every one, each at its
line. They are the same for the three outputs:

| Code | What happened | What to do |
| --- | --- | --- |
| `invalid-markdown` | A line can't be read: a directive never closed, a `kpis` line without its parts, front matter that isn't `key: value`, a number's value line with a stray `\|` | Write it as the message says; the reference shows each directive's lines |
| `unknown-directive` | A `::: name` briefing doesn't have | Use the one the message suggests; `reference --markdown` lists them |
| `unknown-key` | A front-matter key briefing doesn't read | Use one the message lists |
| `missing-file` | A file the Markdown names (a logo, a picture, a CSV) isn't next to it | Put it next to the Markdown file, or fix its path |
| `missing-library` | A chart, and the library that draws it isn't installed | `pip install "briefing[charts]"` ({ref}`a-chart-library-missing`) |
| `invalid-value` | A block refuses a value: an `output:` that isn't deck, report or email, a chart row whose number isn't one, widths that don't match | Fix the value the message names |
| `unknown-ref` | A `::: block name` slot with no block passed from Python, or a block passed with no slot | From Python, pass `blocks={"name": …}`; in a Markdown-only file, write the content instead |
| `unknown-token` | A theme names a key that isn't one of `bf.Formatting`'s tokens | Use a token the message lists: themes take tokens, never CSS ({doc}`../guides/designs`) |
| `invalid-color` | A theme colour briefing can't read | Write it as hex, such as `#0f766e` |
| `low-contrast` | A theme's text has less than 4.5:1 contrast with what it sits on | Darken the text or lighten its background; `python -m briefing theme --accent` picks readable ones |
