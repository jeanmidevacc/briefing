"""The built-in looks as the theming page shows them (#350): the same report and deck in each.

``docs/_ext/briefing_example.py`` runs :func:`report_code` for each look's live example, and
``docs/make_export_assets.py`` screenshots :func:`report_code` and :data:`DECK` for the
gallery's thumbnails, so a look's card and its section show the same report.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

THUMBNAILS = Path(__file__).resolve().parents[1] / "_static" / "looks"

#: The report every look's section runs: KPIs going both ways, a chart of several series, an alert.
_REPORT = '''import briefing as bf
import plotly.graph_objects as go

theme = {formatting}
regions = {{"North": [52, 74, 66], "South": [41, 58, 47], "East": [30, 36, 39], "West": [22, 29, 31]}}
fig = go.Figure([go.Bar(name=name, x=["Oct", "Nov", "Dec"], y=values) for name, values in regions.items()])
fig.update_layout(template=theme.plotly_template(), height=320, margin={{"t": 24}}, yaxis_title="Revenue ($k)")

report = [
    bf.Text("# Q4 review\\n\\nRevenue fell 11% in December; November was the year's best month."),
    bf.Group(
        bf.BigNumber("Revenue", "$183k", change="-11.4%", is_upward_change=False),
        bf.BigNumber("New customers", 95, change="+6", is_upward_change=True),
        columns=2,
    ),
    bf.Plot(fig, caption="Revenue by region"),
    bf.Alert("January usually recovers.", title="Outlook"),
]
bf.save(report, "{look}.html", name="Q4 review", formatting=theme)
'''

#: The deck behind each card's thumbnail: its cover and a chart slide.
DECK = """---
title: Q4 review
subtitle: Revenue and what's next
by: Data team · 12 Dec 2026
---

## Revenue by region

```chart bar
month, North, South, East, West
Oct, 52, 41, 30, 22
Nov, 74, 58, 36, 29
Dec, 66, 47, 39, 31
```
"""


@dataclass(frozen=True)
class Look:
    """A built-in look: its name, its mood and whether it's dark."""

    name: str
    mood: str
    dark: bool


def looks() -> list[Look]:
    """The default look, then every preset, as ``Formatting.presets()`` lists them."""
    import briefing as bf

    return [Look("default", "The default: white, a quiet indigo accent", False),
            *(Look(p.name, p.mood, p.dark) for p in bf.Formatting.presets())]


def formatting_code(name: str) -> str:
    """How Python gives a report the look *name*."""
    return "bf.Formatting()" if name == "default" else f'bf.Formatting.preset("{name}")'


def report_code(name: str) -> str:
    """The sample report's code, in the look *name*."""
    return _REPORT.format(look=name, formatting=formatting_code(name))
