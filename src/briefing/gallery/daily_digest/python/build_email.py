"""Daily metrics digest: yesterday against the day before, as an email.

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
TITLE = "Daily metrics digest"
THEME = bf.Formatting.from_accent("#0f766e")
FOOTER = "Sales analytics"
#: The full report: the email's "Open the full report" button.
LINK = "https://example.com/sales/report.html"


def load() -> pd.DataFrame:
    """The data: one row per order line.

    build() needs ordered_at, order_id, units and revenue. This is the sales sample, a
    shop's order lines over 2025: replace it with your own, such as yesterday's export.
    """
    return bf.datasets.load("sales")


def moved(change: float) -> str:
    """A change in words: "grew 8%", "fell 11%" or "held steady"."""
    if abs(change) < 0.005:
        return "held steady"
    return f"{'grew' if change > 0 else 'fell'} {abs(change):.0%}"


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
    daily = (df.assign(day=df["ordered_at"].dt.normalize()).groupby("day")
             .agg(revenue=("revenue", "sum"), orders=("order_id", "nunique"), units=("units", "sum"))
             .asfreq("D", fill_value=0))
    today, before = daily.index[-1], daily.index[-2]
    this, last = daily.loc[today], daily.loc[before]

    # Yesterday's numbers, each against the day before.
    kpis = bf.Group(
        bf.BigNumber("Revenue", this["revenue"], prev_value=last["revenue"], format="${:,.0f}"),
        bf.BigNumber("Orders", this["orders"], prev_value=last["orders"], format="{:,.0f}"),
        bf.BigNumber("Units", this["units"], prev_value=last["units"], format="{:,.0f}"),
        columns=3,
    )

    # Revenue each day of the last 30, yesterday in the accent colour.
    recent = daily["revenue"].tail(30)
    pale = bf.color.mix(THEME.accent_color, THEME.bg_color, 0.6)
    figure, ax = small_chart()
    ax.bar(range(len(recent)), recent.to_numpy(), width=0.8,
           color=[THEME.accent_color if day == today else pale for day in recent.index])
    ax.set_xticks(range(0, len(recent), 7), [f"{day:%b} {day.day}" for day in recent.index[::7]])
    ax.yaxis.set_major_formatter(StrMethodFormatter("${x:,.0f}"))
    chart = bf.Plot(figure, caption="Revenue each day, the last 30 days; the latest in the darker colour.")

    average = recent.iloc[:-1].mean()
    facts = {
        "day": f"{today:%A, %B} {today.day}", "revenue": this["revenue"], "orders": int(this["orders"]),
        "moved": moved(this["revenue"] / last["revenue"] - 1) if last["revenue"] else "was new",
        "average": average, "against_average": "above" if this["revenue"] >= average else "below",
    }
    return bf.email.Digest(
        bf.Text("""
            ## Sales on {day}

            Revenue {moved} against the day before: ${revenue:,.0f} from {orders} orders.
        """, values=facts),
        kpis,
        chart,
        bf.Text("That is {against_average} the 30-day average of ${average:,.0f} a day.", values=facts),
        link=LINK, footer=FOOTER,
    )


if __name__ == "__main__":
    bf.run(lambda: build(load()), out=HERE / "reports" / "index.html", name=TITLE, formatting=THEME)
