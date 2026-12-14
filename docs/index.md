# briefing

**briefing** turns analysis into one self-contained HTML file, built from a small grammar of
blocks (text, numbers, charts, tables and layout) that people and coding agents both write.
The same blocks make a **report**, a **slide deck** or an **email digest**, and each one
works offline, forever: no CDN, no server, no account.

```bash
pip install briefing
```

```python
import briefing as bf

bf.save(
    [
        bf.Text("# Weekly sales"),
        bf.Group(bf.BigNumber("Revenue", 1.2e6, prev_value=1.1e6, format="${:,.0f}"),
                 bf.BigNumber("Orders", 8_421), columns=2),
    ],
    "sales.html",
)
```

## One grammar, three outputs

|  | Report | Slide deck | Email digest |
| --- | --- | --- | --- |
|  | ![A report: three numbers above a chart](_static/export/page.png) | ![A slide: a title, two numbers and a chart](_static/export/deck.png) | ![An email digest: two numbers and a button to the report](_static/export/email.png) |
| **For** | Exploring and reference | Presenting, or sending round as a PDF | A short summary in the inbox |
| **Interactive** | Yes | Yes in the browser, as it shows in a PDF | No: mail apps run no script |
| **Made with** | `bf.Briefing` → `bf.save` | `bf.deck.Deck` → `bf.deck.save` | `bf.email.Digest` → `bf.email.to_message` |
| **Start here** | {doc}`quickstart` | {doc}`guides/decks` | {doc}`guides/email` |

{doc}`concepts` explains how the pieces fit: blocks, names and links, the theme, and the
three outputs. To start from a whole report, pick one in the {doc}`gallery/index`: each
template runs as it is, written in Markdown and Python, in Python alone, or in Markdown alone.

## Find your way

- **Get started:** install, a first report, how briefing works, a report project.
- **Templates:** whole reports to copy, each written three ways, with a live preview.
- **Blocks:** every block, shared by the three outputs: text and numbers, tables, charts,
  images and files, banners, layout, links, inputs for your own HTML, and the lab's custom
  views.
- **Reports:** saving, the header and footer, size, printing and PDF, embedding, comparing runs.
- **Slide decks** and **email digests:** each output's own guide.
- **Ways to write it:** Markdown-first reports, notebooks, JSON, and coding agents.
- **briefing with agent skills:** a deck, a report or an email from one Markdown file, written by
  an agent with briefing's skills: a quick start on a real run, the format, the three skills and
  every rule they check, your own skill on top, where it runs, and troubleshooting.
- **Look:** themes, and colours and scales.
- The **API reference**.

```{toctree}
:caption: Get started
:maxdepth: 1
:hidden:

quickstart
concepts
guides/project
guides/datasets
```

```{toctree}
:caption: Templates
:maxdepth: 1
:hidden:

gallery/index
```

```{toctree}
:caption: Blocks
:maxdepth: 1
:hidden:

guides/text
guides/tables
guides/charts
guides/assets
guides/banner
guides/layout
guides/links
guides/inputs
guides/lab
```

```{toctree}
:caption: Reports
:maxdepth: 1
:hidden:

guides/reports
guides/export
guides/embed
guides/diff
```

```{toctree}
:caption: Slide decks
:maxdepth: 1
:hidden:

guides/decks
guides/slide-layouts
```

```{toctree}
:caption: Email digests
:maxdepth: 1
:hidden:

guides/email
```

```{toctree}
:caption: Ways to write it
:maxdepth: 1
:hidden:

guides/markdown
guides/notebooks
guides/json
guides/agents
guides/agent-prompt
```

```{toctree}
:caption: briefing with agent skills
:maxdepth: 1
:hidden:

agent-skills/index
guides/markdown-deck
agent-skills/skills
guides/build-a-skill
agent-skills/where-it-runs
agent-skills/troubleshooting
guides/sources
```

```{toctree}
:caption: Look
:maxdepth: 1
:hidden:

guides/theming
guides/designs
guides/colours
```


```{toctree}
:caption: API reference
:maxdepth: 1
:hidden:

api/blocks
api/layout
api/formatting
api/output
api/json
api/inputs
api/lab
api/datasets
```

```{toctree}
:caption: Project
:maxdepth: 1
:hidden:

changelog
GitHub <https://github.com/jeanmidevacc/briefing>
```
