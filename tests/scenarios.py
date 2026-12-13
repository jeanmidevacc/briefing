"""The reports the contract and golden tests render: every block type, alone, nested and over data.

``SCENARIOS`` maps a name to a builder that takes the ``request.getfixturevalue``
of a test, so data blocks can use the shared dataframes in ``conftest.py``.
Builders that need a chart library skip the test when it isn't installed.
"""
from __future__ import annotations

import typing as t
from collections.abc import Callable

import pandas as pd
import pytest

import briefing as bf
from briefing.blocks.base import Block
from tests.banner_images import RED_SVG
from tests.contract import PAYLOAD

Frames = Callable[[str], pd.DataFrame]
Build = Callable[[Frames], bf.Briefing]

#: Shared dataframes from ``conftest.py`` that the data blocks are rendered over.
FRAME_FIXTURES = ["df_mixed", "df_empty", "df_single_row", "df_all_null", "df_constant"]
REPORT_NAME = "Contract report"


# ── figures (imported lazily, skipped when the library is missing) ────────────


def matplotlib_figure(kind: str = "line") -> t.Any:
    figure = pytest.importorskip("matplotlib.figure")
    fig = figure.Figure(figsize=(4, 3))
    ax = fig.add_subplot()
    if kind == "line":
        ax.plot([1, 2, 3], [3, 1, 2], marker="o")
    else:
        ax.bar(["a", "b"], [2, 5])
    return fig


def plotly_figure() -> t.Any:
    go = pytest.importorskip("plotly.graph_objects")
    return go.Figure(go.Scatter(x=[1, 2, 3], y=[3, 1, 2]))


def altair_chart() -> t.Any:
    alt = pytest.importorskip("altair")
    return alt.Chart(pd.DataFrame({"x": [1, 2, 3], "y": [3, 1, 2]})).mark_point().encode(x="x", y="y")


# ── scenarios ─────────────────────────────────────────────────────────────────


def tabs(*blocks: Block) -> bf.Select:
    return bf.Select(*blocks)


#: Data blocks, each rendered over every fixture in FRAME_FIXTURES.
FRAME_BLOCKS: dict[str, Callable[[pd.DataFrame], Block]] = {
    "table": lambda frame: bf.Table(frame, caption="Table"),
    "datatable": lambda frame: bf.DataTable(frame, caption="DataTable"),
    "dataprofile": lambda frame: bf.lab.DataProfile(frame),
    "datadive": lambda frame: bf.lab.DataDive(frame),
    "datacompare": lambda frame: bf.lab.DataCompare({"a": frame, "b": frame.iloc[::-1]}),
}


def _rankings() -> pd.DataFrame:
    """RankTracker's frame (#243): ten days of a top 6 that shuffles a little each day, a lot on day 6."""
    names = ["alpha", "beta", "gamma", "delta", "epsilon", "zeta", "eta", "theta"]
    rows = []
    for day in range(10):
        shift = 3 if day == 6 else day % 2
        order = names[shift:] + names[:shift]
        rows += [{"date": pd.Timestamp("2026-03-01") + pd.Timedelta(days=day), "item": item, "rank": r + 1,
                  "url": f"https://{item}.example.org/"} for r, item in enumerate(order[:6])]
    return pd.DataFrame(rows)


def _predictions() -> pd.DataFrame:
    """Threshold's frame (#240): scores in steps of 1/64 (exact in binary), labels more often true high up."""
    scores = [((i * 37) % 65) / 64 for i in range(130)]
    return pd.DataFrame({"score": scores, "label": [s > 0.35 and i % 4 != 0 for i, s in enumerate(scores)]})


def _recs_frames() -> dict[str, t.Any]:
    """RecInspector's frames (#18): three models; seen and shared items; a user without history, one
    without a list from a model; an item without a title, one not in the catalogue; ties in time."""
    history = pd.DataFrame({
        "user": ["ana", "ana", "ana", "ben", "ben", "cy", "dee"],
        "item": ["i1", "i2", "i3", "i2", "i4", "i1", "i9"],  # dee isn't in recs: popularity only
        "timestamp": pd.to_datetime(["2026-01-03", "2026-01-05 14:30", "2026-01-05 14:30", "2026-02-01",
                                     "2026-01-20", "2026-03-01", "2026-03-02"], format="ISO8601"),
    })
    recs = pd.DataFrame({
        "user": ["ana"] * 6 + ["ben"] * 4 + ["eve"] * 2,
        "item": ["i4", "i2", "i5", "i5", "i6", "i4", "i1", "i3", "i1", "i7", "i8", "i1"],
        "rank": [1, 2, 3, 1, 2, 1, 1, 2, 1, 2, 1, 2],
        "model": ["base", "base", "base", "new", "new", "third", "base", "base", "new", "new", "base", "base"],
    })
    items = pd.DataFrame({"item": ["i1", "i2", "i3", "i4", "i5", "i6", "i7"],
                          "title": ["Dune", "Alien", None, "Heat", "Up", "Jaws", "Big"]})
    return {"history": history, "recs": recs, "items": items}


def _compare_frame(shift: int) -> pd.DataFrame:
    """A dataset for DataCompare: numbers, zeros, dates, few and many categories, a column only some
    have, one whose type differs; each *shift* drifts it a little more. Dtypes named alike by pandas 2 and 3."""
    rows = 120 + 40 * shift
    return pd.DataFrame({
        "score": [(i * 7 + shift * 13) % 50 + shift * 5 for i in range(rows)],
        "spend": [0.0 if i % (5 - shift) == 0 else round(i * 1.5 + shift * 20, 1) for i in range(rows)],
        "day": pd.to_datetime("2026-01-01") + pd.to_timedelta([(i + shift * 30) % 90 for i in range(rows)], unit="D"),
        "plan": pd.Categorical([("basic", "pro", "team", "trial")[(i + shift) % (3 + (shift > 0))]
                                for i in range(rows)]),
        "city": pd.Categorical([f"city {(i * (shift + 1)) % 40}" for i in range(rows)]),
        "flag": [i % 3 == 0 for i in range(rows)] if shift != 1 else [i % 3 for i in range(rows)],
        **({"extra": [float(i) if i % 4 else None for i in range(rows)]} if shift else {}),
    })


def _over_frame(make: Callable[[pd.DataFrame], Block], fixture: str) -> Build:
    return lambda df: bf.Briefing(make(df(fixture)))


def _infinite_frame() -> pd.DataFrame:
    return pd.DataFrame({"x": [1.0, float("inf"), float("-inf"), None, 2.5], "n": [1, 2, 3, 4, 5]})


def _over_infinite(make: Callable[[pd.DataFrame], Block]) -> Build:
    return lambda _: bf.Briefing(make(_infinite_frame()))


def big_frame(rows: int = 1_500) -> pd.DataFrame:
    """More rows than ``DataTable.HTML_ROWS``: a table whose rows are packed as JSON (#38)."""
    return pd.DataFrame({
        "id": range(rows),
        "x": [((i * 37) % 101) / 7 for i in range(rows)],
        "word": [f"word {i % 13}" for i in range(rows)],
        "day": pd.date_range("2025-01-01", periods=rows, freq="h"),
    })


#: An HTML block that uses inputs as text, as CSS variables and from a script (#259).
INPUTS_HTML = """<p><b data-bf-value="scenario"></b>: <b data-bf-value="price"></b> a seat in
<b data-bf-value="region"></b>, against <b data-bf-value="band"></b> (<i data-bf-value="band" data-bf-part="max"></i>
at most), billed <b data-bf-value="annual" data-bf-on="yearly" data-bf-off="monthly"></b>,
<span data-bf-value="seats" data-bf-format="{:.1f} seats"></span>.</p>
<div class="gauge" style="width: calc(var(--price, 49) * 1%); height: 6px; background: var(--bf-accent)"></div>
<p class="total"></p>
<script>
(function () {
  var total = document.currentScript.previousElementSibling;
  briefing.inputs.watch(document.currentScript, function (v) {
    total.textContent = briefing.inputs.format("${:,.0f} a month", v.price * (v.seats || 0));
  });
})();
</script>"""


SCENARIOS: dict[str, Build] = {
    "text": lambda _: bf.Briefing(bf.Text("# Title\n\nSome *markdown* with a [link](https://example.com).")),
    "text-markdown-table": lambda _: bf.Briefing(bf.Text("| a | b |\n| --- | --- |\n| 1 | 2 |")),
    "html": lambda _: bf.Briefing(bf.HTML("<p>Raw <b>HTML</b></p><ul><li>item</li></ul>")),
    "inputs": lambda _: bf.Briefing(  # #259: every input, and HTML that uses them three ways
        bf.inputs.Bar(
            bf.inputs.Slider("price", 19, 99, value=49, format="${:,.0f}", label="Price per seat"),
            bf.inputs.Range("band", 0, 100, step=5, value=(35, 65), format="${:,.0f}"),
            bf.inputs.Number("seats", value=1200, min=0, step=50, format="{:,.0f}"),
            sticky=True,
        ),
        bf.inputs.Text("scenario", value="Base case", placeholder="A name"),
        bf.inputs.Switch("annual", value=True, label="Annual billing"),
        bf.inputs.Choice("region", ["EMEA", "APAC", "AMER"], value="APAC"),
        bf.HTML(INPUTS_HTML),
    ),
    "inputs-pages": lambda _: bf.Briefing(  # an input reaches every page (#259)
        bf.Page(bf.inputs.Slider("growth", 0, 0.1, step=0.005, value=0.03, format="{:.1%}"), title="Inputs",
                name="inputs"),
        bf.Page(bf.HTML('<p>Growth: <b data-bf-value="growth"></b></p>'), title="Result", name="result"),
    ),
    "code": lambda _: bf.Briefing(bf.Code("SELECT 1 FROM t", language="sql", caption="Query")),
    "formula": lambda _: bf.Briefing(bf.Formula(r"\frac{a}{b}", caption="Ratio")),
    "bignumber": lambda _: bf.Briefing(
        bf.Group(
            bf.BigNumber("Revenue", "$4.2M", change="+3%", is_upward_change=True),
            bf.BigNumber("Churn", 0.12, change="-1%", is_upward_change=False),
            bf.BigNumber("Users", 1200),
            bf.BigNumber("Churn", 0.031, prev_value=0.034, format="{:.1%}", change_as="points",
                         higher_is_better=False, sparkline=[0.04, 0.038, None, 0.034, 0.031]),
            columns=3,
        )
    ),
    "alert": lambda _: bf.Briefing(bf.Alert("Drift **detected** in `orders`; see [the runbook](#runbook).",
                                            level="warning", title="Heads *up*")),
    "card": lambda _: bf.Briefing(bf.Group(
        bf.Card("Pizza and *snacks*", title="Food **and** delivery", icon="🍕",
                tags=["Pizza", bf.Chip("Uber Eats +18%", color="up")], link="streaming"),
        bf.Card(bf.BigNumber("Searches", 14, prev_value=11), title="Streaming", name="streaming"),
        min_width="16rem")),
    "chips": lambda _: bf.Briefing(
        bf.Chips(["Pizza", bf.Chip("Steam +41%", tooltip="Usual 31, now 44", color="up"),
                  bf.Chip("Netflix -12%", color="down"), bf.Chip("Teal", color="#0d9488")]),
        bf.BigNumber("Up more than 25%", "14 searches", accent="up")),
    "steps-timeline": lambda _: bf.Briefing(
        bf.Steps(["Data", "Features", "Model", ("Output", "a score per *user*")], current=4),
        bf.Timeline([("Jan", "Discovery"), ("Mar", "Pilot"), ("Jun", "Rollout"), ("Sep", "Review")], now=2.5),
        bf.Timeline([("Q1", "Plan"), ("Q2", "Build"), ("Q3", "Ship")], now=2)),
    "group-widths": lambda _: bf.Briefing(bf.Group(bf.Text("a"), bf.Text("b"), columns=2, widths=[3, 1])),
    "group-fit": lambda _: bf.Briefing(bf.Group(*(bf.BigNumber(f"K{i}", i) for i in range(5)), columns=4,
                                                min_width="12rem")),
    "select-tabs": lambda _: bf.Briefing(tabs(bf.Text("a", label="A"), bf.Text("b", label="B"))),
    "select-dropdown": lambda _: bf.Briefing(
        bf.Select(bf.Text("a", label="A"), bf.Text("b", label="B"), type="dropdown")
    ),
    "toggle": lambda _: bf.Briefing(bf.Toggle(bf.Text("hidden"), bf.Text("more"), label="More")),
    "pages": lambda _: bf.Briefing(bf.Page(bf.Text("one"), title="One"), bf.Page(bf.Text("two"), title="Two")),
    "header": lambda _: bf.Briefing(
        bf.Text("Body"),
        header=bf.Header(subtitle="Weekly **search** interest", author="Analytics team", logo=RED_SVG,
                         as_of="2026-11-20", tz="America/Montreal")),
    "tab-style": lambda _: bf.Briefing(
        bf.Page(bf.Select(bf.Text("a", label="A"), bf.Text("b", label="B"),
                          style=bf.TabStyle(layout="center", size="sm", variant="pills")), title="One"),
        bf.Page(bf.Text("two"), title="Two"),
        tabs=bf.TabStyle(layout="stretch", full_width=True, sticky=True, size="lg", variant="boxed")),
    "nested-layout": lambda _: bf.Briefing(
        tabs(
            bf.Group(
                bf.Toggle(bf.Text("x"), label="T1"),
                tabs(bf.Text("a", label="A"), bf.Text("b", label="B")),
                label="Outer",
            ),
            bf.Toggle(tabs(bf.Text("c", label="C"), bf.Text("d", label="D")), label="T2"),
        ),
        bf.Toggle(bf.Toggle(bf.Text("deep"), label="Inner"), label="Outer toggle"),
    ),
    "plot-matplotlib": lambda _: bf.Briefing(bf.Plot(matplotlib_figure(), caption="Line")),
    "plot-plotly": lambda _: bf.Briefing(bf.Plot(plotly_figure(), caption="Scatter")),
    "plot-altair": lambda _: bf.Briefing(bf.Plot(altair_chart(), caption="Points")),
    "two-matplotlib-plots": lambda _: bf.Briefing(
        bf.Plot(matplotlib_figure("line")), bf.Plot(matplotlib_figure("bar"))
    ),
    "table-styler": lambda df: bf.Briefing(bf.Table(df("df_constant").style.highlight_max(), caption="Styled")),
    "two-table-stylers": lambda df: bf.Briefing(
        bf.Table(df("df_constant").style.highlight_max()), bf.Table(df("df_constant").style.highlight_max())
    ),
    **{
        f"{kind}-{fixture}": _over_frame(make, fixture)
        for kind, make in FRAME_BLOCKS.items()
        for fixture in FRAME_FIXTURES
    },
    **{f"{kind}-infinite": _over_infinite(make) for kind, make in FRAME_BLOCKS.items()},
    "datatable-big": lambda _: bf.Briefing(bf.DataTable(
        big_frame(), caption="Packed rows", name="rows", formats={"x": "{:.2f}"},
        links={"id": "https://example.org/rows/{}"})),
    "datatable-formats": lambda _: bf.Briefing(bf.DataTable(
        pd.DataFrame({
            "title": ["Graphs", "Ranking", "Bandits"],
            "url": ["https://example.org/a", "https://example.org/b", None],
            "doi": ["10.1000/a", None, "10.1000/c"],
            "citations": [12345, 678, 9],
            "share": [0.1234, 0.5, None],
            "published": pd.to_datetime(pd.Series(["2024-01-05", "2023-11-30", None])),
        }),
        formats={"citations": "{:,}", "share": "{:.1%}", "published": "{:%d %b %Y}"},
        links={"doi": "https://doi.org/{}", "title": "{url}"},
        wrap=["title"],
        download=True,
    )),
    "calendar": lambda df: bf.Briefing(bf.lab.CalendarHeatmap(
        df("df_pipeline_log"), date="run_at", value="rows", group="team", expected=500,
        events=df("df_events").assign(color=pd.Series(["#2dd4bf", None, "rgb(96, 165, 250)"])),
        tz="America/Montreal", on_click="rows")),
    "calendar-diverging": lambda df: bf.Briefing(
        bf.lab.CalendarHeatmap(df("df_signed"), date="day", value="balance",
                               colors=bf.Scale(["#d73027", "#f7f7f7", "#1a9850"], center=0), week_start="sunday",
                               start="2026-02-15", end="2026-05-31")),
    "time-heatmap": lambda df: bf.Briefing(bf.lab.TimeHeatmap(
        df("df_pipeline_log"), date="run_at", rows="weekday", columns="hour", value="rows", group="team",
        group_order=["ingest"], on_click="rows")),
    "time-heatmap-months": lambda df: bf.Briefing(bf.lab.TimeHeatmap(
        df("df_signed"), date="day", rows="day", columns="month", value="balance", agg="mean",
        colors=bf.Scale(["#d73027", "#f7f7f7", "#1a9850"], domain=(-100, 100), center=0, steps=5),
        week_start="sunday")),
    "legend": lambda df: bf.Briefing(
        bf.Legend(bf.Scale(["#1b2c80", "#f5479a", "#ffc46b"], domain=(0, 1500)), title="Rows **per day**",
                  events=df("df_events")),
        bf.lab.CalendarHeatmap(df("df_pipeline_log"), date="run_at", value="rows", legend=False,
                               colors=bf.Scale(["#1b2c80", "#f5479a", "#ffc46b"], domain=(0, 1500)))),
    "banner": lambda _: bf.Briefing(
        bf.Banner("# Cover\n\nA **subtitle**.", image=RED_SVG, text_position=55, opacity=80,
                  kicker="Data through <Nov 20>"),
        bf.Banner("## Left", image=RED_SVG, side="left", text_position=40, focus=(20, 80), alt="A red field"),
    ),
    "image": lambda _: bf.Briefing(
        bf.Image(RED_SVG, caption="A red field", width="60%"),
        bf.Image(RED_SVG, alt="Red", width=120),
    ),
    "attachment": lambda df: bf.Briefing(
        bf.Attachment(b"# Notes\n\nPacked, as text.\n", filename="notes.md", label="Notes"),
        bf.Attachment(bytes(range(256)), filename="blob.bin"),
        bf.Attachment(df("df_constant"), name="constant"),
    ),
    "links": lambda _: bf.Briefing(
        bf.Page(bf.Text("# Summary {#top}\n\nSee [the method](#detail/methodology)."), title="Summary", name="summary"),
        bf.Page(
            bf.Select(bf.Text("North", label="North", name="north"), bf.Text("South", label="South"), name="by-region"),
            bf.Select(bf.Text("One", label="One"), bf.Text("Two", label="Two", name="two"), type="dropdown"),
            bf.Toggle(bf.Text("## Methodology {#methodology}\n\nHow it was measured.", name="method"), label="More",
                      name="more"),
            title="Detail",
            name="detail",
        ),
        bf.Page(bf.Text("## Methodology {#methodology}\n\nThe same name in a page without one."), title="Notes"),
    ),
    "copy-embed": lambda df: bf.Briefing(
        bf.Page(
            bf.Text("# Summary {#top}\n\nSee [the detail](#detail/rows)."),
            bf.Group(bf.BigNumber("Revenue", "$4.2M"), bf.Alert("Margin dropped.", title="Heads up"), columns=2,
                     label="Numbers"),
            bf.Banner("## Q1", image=RED_SVG),
            title="Summary",
            name="summary",
        ),
        bf.Page(
            bf.Plot(matplotlib_figure(), caption="Line"),
            bf.Plot(plotly_figure(), name="scatter"),
            bf.Table(df("df_constant")),
            bf.DataTable(df("df_mixed"), name="rows"),
            bf.lab.DataProfile(pd.DataFrame({"n": [1, 2, 3]})),  # dtypes named alike by pandas 2 and 3
            bf.Code("x = 1"),
            title="Detail",
            name="detail",
        ),
        export=("png", "embed"),
    ),
    "snapshot": lambda df: bf.Briefing(
        bf.Page(
            bf.Text("# Summary"),
            bf.Group(bf.BigNumber("Revenue", "$4.2M"), bf.BigNumber("Orders", "1,204"), columns=2, label="Numbers"),
            bf.Group(bf.Text("An unlabelled group gets no button.")),
            bf.Plot(matplotlib_figure(), caption="Line"),
            title="Summary",
        ),
        bf.Page(bf.DataTable(df("df_mixed"), name="rows"), title="Detail"),
        export="snapshot",
    ),
    "datacompare": lambda df: bf.Briefing(bf.lab.DataCompare(
        {"train": _compare_frame(0), "test": _compare_frame(1), "live": _compare_frame(2).drop(columns="score")},
        sort="distance",
    )),
    "recinspector": lambda _: bf.Briefing(bf.lab.RecInspector(**_recs_frames())),
    "ranktracker": lambda _: bf.Briefing(  # #243: entries, exits, a one-step visit, an item selecting rows
        bf.lab.RankTracker(_rankings(), top=4, selects="rows"), bf.DataTable(_rankings(), name="rows")),
    "responsecompare": lambda _: bf.Briefing(bf.lab.ResponseCompare(  # #242: runs, scores, sources, a baseline
        bf.datasets.load("evals", n=40).cases, bf.datasets.load("evals", n=40).responses,
        scores=bf.datasets.load("evals", n=40).scores, sources=bf.datasets.load("evals", n=40).sources,
        baseline="v1")),
    "slicecompare": lambda _: bf.Briefing(  # #241: the evals sample, a slice selecting cases in a table
        bf.lab.SliceCompare(bf.datasets.load("evals", n=120).cases, bf.datasets.load("evals", n=120).scores,
                            min_size=20, selects="cases"),
        bf.DataTable(bf.datasets.load("evals", n=120).cases, name="cases")),
    "threshold": lambda _: bf.Briefing(  # #240: a seeded frame, and a cell selecting rows in a table
        bf.lab.Threshold(_predictions(), selects="examples"), bf.DataTable(_predictions(), name="examples")),
    "linked-selection": lambda _: bf.Briefing(
        bf.Page(
            # Columns whose dtypes pandas 2 and 3 name alike (DataProfile prints them).
            bf.lab.DataProfile(_compare_frame(0)[["score", "spend", "plan", "flag"]], selects=["dive", "rows"]),
            bf.lab.DataCompare({"train": _compare_frame(0), "test": _compare_frame(1)}, selects="dive"),
            bf.lab.DataDive(_compare_frame(0), x="score", y="spend", name="dive"),
            bf.lab.CalendarHeatmap(_compare_frame(0), date="day", group="plan", selects="rows"),  # a sender (#238)
            bf.DataTable(_compare_frame(0)[["score", "spend", "day", "plan"]], name="rows"),  # a receiver (#238)
            title="Linked", name="linked",
        ),
        bf.Page(bf.Text("Another page."), title="Other"),
    ),
    "export-menu": lambda _: bf.Briefing(
        bf.Page(bf.Text("# One"), title="One"), bf.Page(bf.Text("# Two"), title="Two"), export="png"
    ),
    "everything": lambda df: bf.Briefing(
        bf.Text("# Everything"),
        bf.Group(bf.BigNumber("A", 1), bf.Alert("note"), columns=2),
        tabs(
            bf.Group(bf.HTML("<i>raw</i>"), bf.Code("x = 1"), bf.Formula("x^2"), label="Text"),
            bf.Group(bf.Plot(matplotlib_figure()), bf.Plot(plotly_figure()), label="Plots"),
            bf.Group(bf.Table(df("df_mixed")), bf.DataTable(df("df_mixed")), label="Tables"),
            bf.Group(bf.lab.DataProfile(df("df_mixed")), bf.lab.DataDive(df("df_mixed")), label="Lab"),
        ),
        bf.Toggle(bf.Select(bf.Text("a", label="A"), bf.Text("b", label="B"), type="dropdown"), label="More"),
    ),
}


# ── user text, to check it stays escaped ──────────────────────────────────────


def _payload_frame() -> pd.DataFrame:
    return pd.DataFrame({PAYLOAD: [PAYLOAD, "plain"], "n": [1, 2]})


#: Every user-supplied string set to PAYLOAD. ``Text`` and ``HTML`` content is
#: raw markup by design (see CLAUDE.md), so only their labels are tested.
ESCAPE_SCENARIOS: dict[str, Callable[[], tuple[bf.Briefing, str]]] = {
    "report-name": lambda: (bf.Briefing(bf.Text("x")), PAYLOAD),
    "report-footer": lambda: (bf.Briefing(bf.Text("x"), footer=PAYLOAD), "R"),
    "select-tab-labels": lambda: (bf.Briefing(tabs(bf.Text("a", label=PAYLOAD), bf.Text("b", label=PAYLOAD))), "R"),
    "select-dropdown-labels": lambda: (
        bf.Briefing(bf.Select(bf.Text("a", label=PAYLOAD), bf.HTML("<b>b</b>", label=PAYLOAD), type="dropdown")),
        "R",
    ),
    "toggle-label": lambda: (bf.Briefing(bf.Toggle(bf.Text("a"), label=PAYLOAD)), "R"),
    "inputs": lambda: (bf.Briefing(  # #259: labels, formats, texts and options; the bindings Python fills
        bf.inputs.Bar(
            bf.inputs.Slider("a", 0, 10, format=PAYLOAD + "{}", label=PAYLOAD),
            bf.inputs.Range("b", 0, 10, format=PAYLOAD + "{}", label=PAYLOAD),
            bf.inputs.Number("c", format=PAYLOAD + "{}", label=PAYLOAD),
            bf.inputs.Text("d", value=PAYLOAD, placeholder=PAYLOAD, label=PAYLOAD),
            bf.inputs.Switch("e", label=PAYLOAD),
            bf.inputs.Choice("f", [PAYLOAD, "x"], label=PAYLOAD),
        ),
        bf.HTML('<p data-bf-value="a"></p><p data-bf-value="b"></p><p data-bf-value="d"></p><p data-bf-value="f"></p>'),
    ), "R"),
    "page-titles": lambda: (bf.Briefing(bf.Page(bf.Text("a"), title=PAYLOAD), bf.Page(bf.Text("b"), title="2")), "R"),
    "code": lambda: (bf.Briefing(bf.Code(PAYLOAD, language=PAYLOAD, caption=PAYLOAD)), "R"),
    "formula": lambda: (bf.Briefing(bf.Formula(PAYLOAD, caption=PAYLOAD)), "R"),
    "bignumber": lambda: (bf.Briefing(bf.BigNumber(PAYLOAD, PAYLOAD, change=PAYLOAD, is_upward_change=True)), "R"),
    "alert": lambda: (bf.Briefing(bf.Alert(PAYLOAD, title=PAYLOAD)), "R"),
    "chips": lambda: (bf.Briefing(bf.Chips([bf.Chip(PAYLOAD, tooltip=PAYLOAD)])), "R"),
    "steps": lambda: (bf.Briefing(bf.Steps([PAYLOAD, (PAYLOAD, PAYLOAD)], current=1)), "R"),
    "timeline": lambda: (bf.Briefing(bf.Timeline([(PAYLOAD, PAYLOAD), ("b", "c")], now=1.5, now_label=PAYLOAD)), "R"),
    "card": lambda: (bf.Briefing(bf.Card(title=PAYLOAD, icon="<b>", tags=[PAYLOAD])), "R"),  # a body is Text
    "legend": lambda: (bf.Briefing(bf.Legend(bf.Scale(["#000", "#fff"], domain=(0, 1)), title=PAYLOAD)), "R"),
    "plot-caption": lambda: (bf.Briefing(bf.Plot(matplotlib_figure(), caption=PAYLOAD)), "R"),
    "table": lambda: (bf.Briefing(bf.Table(_payload_frame(), caption=PAYLOAD)), "R"),
    "datatable": lambda: (bf.Briefing(bf.DataTable(_payload_frame(), caption=PAYLOAD)), "R"),
    "dataprofile": lambda: (bf.Briefing(bf.lab.DataProfile(_payload_frame())), "R"),
    "datadive": lambda: (bf.Briefing(bf.lab.DataDive(_payload_frame(), color=PAYLOAD)), "R"),
    "linked-selection": lambda: (bf.Briefing(
        bf.lab.DataProfile(_payload_frame(), selects="dive"), bf.lab.DataDive(_payload_frame(), name="dive")), "R"),
    "datacompare": lambda: (bf.Briefing(bf.lab.DataCompare(
        {PAYLOAD: _payload_frame(), "b": _payload_frame().iloc[::-1]}, distance=lambda p, q: 0.5, distance_name=PAYLOAD,
        distance_threshold=0.1)), "R"),
    "recinspector": lambda: (bf.Briefing(bf.lab.RecInspector(
        history=pd.DataFrame({"user": [PAYLOAD], "item": [PAYLOAD], "timestamp": [PAYLOAD]}),
        recs=pd.DataFrame({"user": [PAYLOAD] * 2, "item": [PAYLOAD] * 2, "rank": [1, 1], "model": [PAYLOAD, "b"]}),
        items=pd.DataFrame({"item": [PAYLOAD], "title": [PAYLOAD]}))), "R"),
    "responsecompare": lambda: (bf.Briefing(bf.lab.ResponseCompare(
        pd.DataFrame({"case": [PAYLOAD], "prompt": [PAYLOAD]}),
        pd.DataFrame({"case": [PAYLOAD], "model": [PAYLOAD], "response": [PAYLOAD], "rationale": [PAYLOAD]}),
        scores=pd.DataFrame({"case": [PAYLOAD], "model": [PAYLOAD], "metric": [PAYLOAD], "value": [1.0]}),
        sources=pd.DataFrame({"case": [PAYLOAD], "model": [PAYLOAD], "url": [PAYLOAD], "title": [PAYLOAD]}))), "R"),
    "image-caption-alt": lambda: (bf.Briefing(bf.Image(RED_SVG, caption=PAYLOAD, alt=PAYLOAD)), "R"),
    "attachment-label": lambda: (bf.Briefing(bf.Attachment(b"x", filename="x.txt", label=PAYLOAD)), "R"),
    "banner-alt": lambda: (bf.Briefing(tabs(bf.Banner("x", image=RED_SVG, alt=PAYLOAD, label=PAYLOAD),
                                             bf.Text("b", label="B"))), "R"),
    "calendar": lambda: (bf.Briefing(bf.lab.CalendarHeatmap(
        pd.DataFrame({"day": pd.to_datetime(["2026-01-05", "2026-01-06"]), "who": [PAYLOAD, "b"]}),
        date="day", group="who", events=pd.DataFrame({"start": ["2026-01-05"], "label": [PAYLOAD]}),
        on_click="rows")), "R"),
}
