"""Weekly KPI summary: the last full week against the one before, as an email.

    pip install briefing matplotlib
    python build_email.py --open         # writes reports/index.html and .eml, opens the first

Everything is in this file: it loads the data, works out the numbers, and writes the
words and the blocks. To use your own data, change load().
"""
from pathlib import Path

import numpy as np
import pandas as pd
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.ticker import StrMethodFormatter

import briefing as bf

HERE = Path(__file__).parent
TITLE = "Weekly KPI summary"
THEME = bf.Formatting.from_accent("#1d4ed8")
FOOTER = "Sales analytics"
#: The full report: the email's "Open the full report" button.
LINK = "https://example.com/sales/report.html"


def load() -> pd.DataFrame:
    """The data: one row per order line.

    build() needs ordered_at, order_id, customer_id, region and revenue. This is the sales
    sample, a shop's order lines over 2025: replace it with your own.
    """
    return bf.datasets.load("sales")


def moved(change: float) -> str:
    """A change in words: "grew 8%", "fell 11%" or "held steady"."""
    if abs(change) < 0.005:
        return "held steady"
    return f"{'grew' if change > 0 else 'fell'} {abs(change):.0%}"


def day(date: pd.Timestamp) -> str:
    """A date as the email writes it: "December 22"."""
    return f"{date:%B} {date.day}"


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
    df = df.assign(day=df["ordered_at"].dt.normalize())
    last_day = df["day"].max()
    end = last_day - pd.Timedelta((last_day.weekday() + 1) % 7, unit="D")  # the last Sunday: weeks end on Sundays
    start, before = end - pd.Timedelta(6, unit="D"), end - pd.Timedelta(13, unit="D")
    week = df[(df["day"] >= start) & (df["day"] <= end)]
    prev = df[(df["day"] >= before) & (df["day"] < start)]

    # The week's numbers, each against the week before.
    def numbers(rows: pd.DataFrame) -> pd.Series:
        return pd.Series({"revenue": rows["revenue"].sum(), "orders": rows["order_id"].nunique(),
                          "customers": rows["customer_id"].nunique()})
    this, last = numbers(week), numbers(prev)
    kpis = bf.Group(
        bf.BigNumber("Revenue", this["revenue"], prev_value=last["revenue"], format="${:,.0f}"),
        bf.BigNumber("Orders", this["orders"], prev_value=last["orders"], format="{:,.0f}"),
        bf.BigNumber("Customers", this["customers"], prev_value=last["customers"], format="{:,.0f}"),
        columns=3,
    )

    # Revenue day by day, this week beside the week before.
    days = pd.date_range(start, end)
    this_week = week.groupby("day")["revenue"].sum().reindex(days, fill_value=0)
    last_week = prev.groupby("day")["revenue"].sum().reindex(days - pd.Timedelta(7, unit="D"), fill_value=0)
    figure, ax = small_chart()
    x = np.arange(7)
    ax.bar(x - 0.2, last_week.to_numpy(), width=0.4, color=THEME.muted_color, label="The week before")
    ax.bar(x + 0.2, this_week.to_numpy(), width=0.4, color=THEME.accent_color, label="This week")
    ax.set_xticks(x, [f"{d:%a}" for d in days])
    ax.yaxis.set_major_formatter(StrMethodFormatter("${x:,.0f}"))
    ax.legend(frameon=False, fontsize=8, loc="lower left", bbox_to_anchor=(0, 1), ncols=2)
    by_day = bf.Plot(figure, caption="Revenue each day, this week beside the week before.")

    # Each region, this week against the week before.
    regions = pd.DataFrame({"now": week.groupby("region")["revenue"].sum(),
                            "before": prev.groupby("region")["revenue"].sum()}).fillna(0)
    regions = regions.sort_values("now", ascending=False)
    table = bf.Table(pd.DataFrame({
        "Region": regions.index, "This week": regions["now"].map("${:,.0f}".format).to_numpy(),
        "The week before": regions["before"].map("${:,.0f}".format).to_numpy(),
        "Change": [moved(now / before - 1) if before else "new"
                   for now, before in zip(regions["now"], regions["before"], strict=True)],
    }), caption="Revenue by region.")

    facts = {
        "start": day(start), "end": day(end), "revenue": this["revenue"], "orders": int(this["orders"]),
        "moved": moved(this["revenue"] / last["revenue"] - 1),
        "best_day": f"{this_week.idxmax():%A}", "best": this_week.max(),
        "region": regions.index[0], "share": regions["now"].iloc[0] / regions["now"].sum(),
    }
    return bf.email.Digest(
        bf.Text("""
            ## Revenue {moved} in the week of {start}

            ${revenue:,.0f} from {orders} orders, {start} to {end}, against the week before.
        """, values=facts),
        kpis,
        bf.Text("## {best_day} was the busiest day, with ${best:,.0f}", values=facts),
        by_day,
        bf.Text("## {region} brought in {share:.0%} of the week's revenue", values=facts),
        table,
        link=LINK, footer=FOOTER,
    )


if __name__ == "__main__":
    bf.run(lambda: build(load()), out=HERE / "reports" / "index.html", name=TITLE, formatting=THEME)
