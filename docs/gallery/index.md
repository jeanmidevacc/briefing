# Template gallery

A template is a whole report or slide deck to copy: it runs as it is on a sample from
{doc}`../guides/datasets`, and once it runs you point `load()` at your own data. It's code you own, made of the blocks
the other guides describe, not a new kind of block or theme.

Each template is written two ways, and both make the same report or deck, byte for byte:

| | Markdown + Python | Python |
| --- | --- | --- |
| Files | `report.md`, the words with `{values}` and `::: block` slots ({doc}`../guides/markdown`), and `build_report.py`, which loads the data, works out the numbers and builds the blocks | `build_report.py` alone: the blocks and the words, in Python |
| For a deck | `deck.md` and `build_deck.py`, with {func}`bf.deck.from_markdown <briefing.deck.from_markdown>` | `build_deck.py` alone |
| Suits | Prose that someone else edits; long narratives | Code-first teams; reports built in loops |

Each template's page shows both, as tabs, over a live preview. Your choice of tab stays from page to page.

Start a project from one on the command line:

```bash
python -m briefing new my-report --template kpi-review                 # Markdown + Python
python -m briefing new my-report --template kpi-review --python-only   # Python
python -m briefing new my-deck --template quarterly-review             # a deck
python -m briefing new --list                                          # every template
```

The build script ends with {func}`briefing.run`, which gives it its options: `--open`,
`--spec`, `--diff` and the rest ({doc}`../guides/project`).

## Reports

```{briefing-gallery}
:output: report
```

The templates follow three rules, worth keeping when you change them:

- **Headings state the finding:** "Revenue fell 11% in December", not "Revenue". The numbers
  fill them in, so they stay true when the data changes.
- **Numbers are formatted,** in tables too: `DataTable(formats=)` or a pandas `Styler`.
- **Captions say what to look at.**

## Decks

```{briefing-gallery}
:output: deck
```

The deck templates follow the same rules, and the slides' own: a title that states the
finding, a few blocks a slide, and the source at the foot of each slide. Their special slides
(the cover, the key message, the closing) come from Python, into a slot of `deck.md`
({doc}`../guides/decks`).

```{toctree}
:hidden:

kpi-review
pipeline-health
experiment-readout
model-evaluation
dataset-card
quarterly-review
project-status
experiment-results
model-review
five-findings
slide-layouts
```
