"""Pipeline alert: a data pipeline's state, what failed and since when, as an email.

    pip install briefing matplotlib
    python build_email.py --open         # writes reports/index.html and .eml, opens the first

Everything is in this file: it loads the data, works out the numbers, and writes the
words and the blocks. To use your own data, change load().
"""
from pathlib import Path

import pandas as pd
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.ticker import StrMethodFormatter

import briefing as bf

HERE = Path(__file__).parent
TITLE = "Pipeline alert"
THEME = bf.Formatting.from_accent("#b45309")
FOOTER = "Data platform"
#: The full report: the email's "Open the full report" button.
LINK = "https://example.com/pipeline/report.html"
#: How far back the email looks, in days.
WINDOW = 30


def load() -> pd.DataFrame:
    """The data: one row per run of the pipeline.

    build() needs run_at, status ("ok" or "failed"), rows (what the run collected) and
    duration_s. This is the collection_log sample, a daily pipeline's runs: replace it
    with your scheduler's run history.
    """
    return bf.datasets.load("collection_log")


def when(moment: pd.Timestamp) -> str:
    """A run's time as the email writes it: "October 26, 15:58"."""
    return f"{moment:%B} {moment.day}, {moment:%H:%M}"


def small_chart() -> tuple[Figure, Axes]:
    """A chart the width of an email, in the theme's colours: no box, a light grid."""
    figure = Figure(figsize=(6.4, 2.4), facecolor=THEME.bg_color)
    ax = figure.subplots()
    ax.set_facecolor(THEME.bg_color)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(THEME.border_color)
    ax.tick_params(colors=THEME.muted_color, labelsize=8, length=0)
    ax.grid(axis="y", color=THEME.border_color, linewidth=0.6)
    ax.set_axisbelow(True)
    return figure, ax


def build(df: pd.DataFrame) -> bf.email.Digest:
    """The email: its numbers, its blocks, and the words around them."""
    runs = df.sort_values("run_at").reset_index(drop=True)
    latest = runs.iloc[-1]
    recent = runs[runs["run_at"] > latest["run_at"] - pd.Timedelta(WINDOW, unit="D")]
    failed = recent[recent["status"] == "failed"]
    usual = recent.loc[recent["status"] == "ok", "rows"].median()

    # The state: failing now, failed lately, or fine; and since when.
    if latest["status"] == "failed":
        last_ok = runs[runs["status"] == "ok"]["run_at"].max()
        since = runs[(runs["status"] == "failed") & (runs["run_at"] > last_ok)]["run_at"].min()
        headline = "The collection pipeline is failing"
        alert = bf.Alert(f"Every run has failed since {when(since)}.", level="error", title="Failing")
    elif len(failed):
        headline = f"{len(failed)} failed run{'s' if len(failed) > 1 else ''} in the last {WINDOW} days"
        alert = bf.Alert(f"The last failure was on {when(failed['run_at'].max())}; every run since has worked.",
                         level="warning", title="Recovered")
    else:
        headline = f"Every run worked in the last {WINDOW} days"
        alert = bf.Alert("Nothing to do.", level="success", title="Healthy")

    kpis = bf.Group(
        bf.BigNumber(f"Failed runs, {WINDOW} days", len(failed), format="{:,.0f}"),
        bf.BigNumber("Rows, last run", latest["rows"], prev_value=usual, format="{:,.0f}"),
        bf.BigNumber("Last run took", latest["duration_s"], format="{:,.0f} s"),
        columns=3,
    )

    # Rows per run, failed runs in red.
    figure, ax = small_chart()
    ax.bar(range(len(recent)), recent["rows"], width=0.7,
           color=[THEME.down_color if s == "failed" else THEME.accent_color for s in recent["status"]])
    ax.set_xticks(range(0, len(recent), 7), [f"{m:%b} {m.day}" for m in recent["run_at"].iloc[::7]])
    ax.axhline(usual, color=THEME.muted_color, linewidth=1, linestyle="--")
    ax.yaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
    chart = bf.Plot(figure, caption=f"Rows collected by each run, the last {WINDOW} days. A failed run collects "
                                    "none; the dashed line is the usual run.")

    # The failed runs, the latest first.
    shown = failed.sort_values("run_at", ascending=False).head(10)
    failures = bf.Table(pd.DataFrame({
        "Run": [when(m) for m in shown["run_at"]], "Rows": shown["rows"].map("{:,}".format).to_numpy(),
        "Took": shown["duration_s"].map("{:,.0f} s".format).to_numpy(),
    }), caption="The failed runs, the latest first.") if len(shown) else bf.Text("No run failed.")

    facts = {"headline": headline, "window": WINDOW, "runs": len(recent), "usual": usual}
    return bf.email.Digest(
        bf.Text("## {headline}", values=facts),
        alert,
        kpis,
        bf.Text("""
            ## Rows per run

            {runs} runs in the last {window} days; a run usually collects {usual:,.0f} rows.
        """, values=facts),
        chart,
        bf.Text("## The failed runs"),
        failures,
        link=LINK, footer=FOOTER,
    )


if __name__ == "__main__":
    bf.run(lambda: build(load()), out=HERE / "reports" / "index.html", name=TITLE, formatting=THEME)
