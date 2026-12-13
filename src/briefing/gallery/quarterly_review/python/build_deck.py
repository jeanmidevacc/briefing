"""Quarterly business review: the last quarter against the one before, as slides.

    pip install briefing plotly
    python build_deck.py --open          # writes reports/index.html and opens it

Everything is in this file: it loads the data, works out the numbers, and writes the
words and the slides. To use your own data, change load().
"""
import typing as t
from pathlib import Path

import pandas as pd
import plotly.express as px

import briefing as bf

HERE = Path(__file__).parent
TITLE = "Quarterly business review"
THEME = bf.Formatting.from_accent("#1d4ed8")
FOOTER = "Sales analytics · Internal"
SOURCE = "Order lines, the sales sample of bf.datasets"


def load() -> pd.DataFrame:
    """The data: one row per order line.

    build() needs ordered_at, order_id, region, product and revenue. This is the sales
    sample, a shop's order lines over 2025: replace it with your own, from a CSV, a Parquet
    file or a database query.
    """
    return bf.datasets.load("sales")


def moved(change: float) -> str:
    """A change in words: "grew 8%", "fell 11%" or "held steady"."""
    if abs(change) < 0.005:
        return "held steady"
    return f"{'grew' if change > 0 else 'fell'} {abs(change):.0%}"


def chart_layout(chart: t.Any) -> None:
    """The charts' common look on a slide: small margins, the legend above the plot."""
    chart.update_layout(margin={"t": 30, "r": 10, "b": 10, "l": 10},
                        legend={"orientation": "h", "x": 0, "y": 1.02, "yanchor": "bottom", "title": ""})


def build(df: pd.DataFrame) -> bf.deck.Deck:
    """The deck: its numbers, its blocks, and the words around them."""
    df = df.assign(quarter=df["ordered_at"].dt.to_period("Q"), month=df["ordered_at"].dt.to_period("M"))
    quarters = df.groupby("quarter").agg(revenue=("revenue", "sum"), orders=("order_id", "nunique"))
    quarters["average_order"] = quarters["revenue"] / quarters["orders"]
    now, before = quarters.index[-1], quarters.index[-2]
    this, last = quarters.loc[now], quarters.loc[before]
    quarter, prev_quarter, next_quarter = (f"Q{q.quarter} {q.year}" for q in (now, before, now + 1))

    # Three numbers, each against the quarter before.
    kpis = bf.Group(
        bf.BigNumber("Revenue", this["revenue"], prev_value=last["revenue"], format="${:,.0f}"),
        bf.BigNumber("Orders", this["orders"], prev_value=last["orders"], format="{:,.0f}"),
        bf.BigNumber("Average order", this["average_order"], prev_value=last["average_order"], format="${:,.2f}"),
        columns=3,
    )

    # Revenue by month over the year, the quarter's months in the accent colour.
    monthly = df.groupby("month")["revenue"].sum()
    in_quarter = monthly[[m.asfreq("Q") == now for m in monthly.index]]
    best_at = int(in_quarter.to_numpy().argmax())  # the quarter's best month
    best = in_quarter.index[best_at]
    pale = bf.color.mix(THEME.accent_color, THEME.bg_color, 0.6)
    chart = px.bar(x=[m.strftime("%b") for m in monthly.index], y=monthly.to_numpy(), height=340,
                   template=THEME.plotly_template(), labels={"x": "", "y": ""})
    chart.update_traces(marker_color=[THEME.accent_color if m.asfreq("Q") == now else pale for m in monthly.index],
                        hovertemplate="%{x}: $%{y:,.0f}<extra></extra>")
    chart_layout(chart)
    chart.update_layout(yaxis_tickformat="$,.0s")
    by_month = bf.Plot(chart, caption=f"Revenue by month, {quarter} in the darker colour.")

    # Revenue by region, this quarter against the one before, the largest change on top.
    regions = df[df["quarter"].isin([before, now])].pivot_table(
        index="region", columns="quarter", values="revenue", aggfunc="sum", fill_value=0)
    change = (regions[now] / regions[before] - 1).sort_values(key=abs)
    lead, weakest = change.index[-1], change.idxmin()
    rows = pd.DataFrame({"region": list(change.index) * 2,
                         "quarter": [prev_quarter] * len(change) + [quarter] * len(change),
                         "revenue": [*regions.loc[change.index, before], *regions.loc[change.index, now]]})
    chart = px.bar(rows, x="revenue", y="region", color="quarter", barmode="group", orientation="h", height=340,
                   template=THEME.plotly_template(), labels={"revenue": "", "region": ""},
                   color_discrete_map={prev_quarter: THEME.muted_color, quarter: THEME.accent_color})
    chart.update_traces(hovertemplate="%{y}: $%{x:,.0f}<extra></extra>")
    chart_layout(chart)
    chart.update_layout(xaxis_tickformat="$,.0s")
    by_region = bf.Plot(chart, caption=f"Revenue by region, {quarter} against {prev_quarter}.")

    # The five products that brought in the most this quarter.
    products = (df[df["quarter"] == now].groupby("product")["revenue"].sum()
                .sort_values(ascending=False).head(5))
    earlier = df[df["quarter"] == before].groupby("product")["revenue"].sum()
    top_products = bf.Table(pd.DataFrame({
        "Product": products.index,
        "Revenue": products.map("${:,.0f}".format).to_numpy(),
        "Share of revenue": (products / this["revenue"]).map("{:.0%}".format).to_numpy(),
        f"Against {prev_quarter}": [moved(products[p] / earlier[p] - 1) if earlier.get(p) else "new"
                                    for p in products.index],
    }), caption=f"The five products that brought in the most in {quarter}.")

    # The special slides: the cover, next quarter's focus and the closing.
    cover = bf.deck.Cover(f"{quarter} business review", subtitle=f"{quarter} against {prev_quarter}",
                          by="Sales analytics", date=bf.fmt.date(df["ordered_at"].max()))
    focus = bf.deck.KeyMessage(
        f"In {next_quarter}, win back {weakest}" if change[weakest] < 0
        else f"In {next_quarter}, bring {weakest} up to {lead}'s pace",
        note=f"{weakest} {moved(change[weakest])} in {quarter}, the least of the {len(change)} regions.")
    closing = bf.deck.Closing("Questions?", note=f"Next review: {next_quarter}",
                              contact="sales-analytics@example.com")

    facts = {
        "quarter": quarter, "prev_quarter": prev_quarter, "next_quarter": next_quarter,
        "revenue": this["revenue"], "orders": int(this["orders"]),
        "revenue_moved": moved(this["revenue"] / last["revenue"] - 1),
        "best": best.strftime("%B"), "best_share": in_quarter.iloc[best_at] / in_quarter.sum(),
        "lead": lead, "lead_moved": moved(change[lead]), "product": products.index[0],
        "product_share": products.iloc[0] / this["revenue"],
    }
    return bf.deck.Deck(
        cover,
        bf.deck.Agenda(),
        bf.deck.Section(f"How {quarter} went", name="results"),
        bf.deck.Slide(
            bf.Text("${revenue:,.0f} of revenue from {orders:,} orders, against {prev_quarter}.", values=facts),
            kpis, title=f"Revenue {facts['revenue_moved']} in {quarter}", name="revenue"),
        bf.deck.Slide(
            by_month,
            bf.Text("{best} alone brought in {best_share:.0%} of the quarter's revenue.", values=facts),
            title=f"{facts['best']} was the quarter's best month", name="by-month"),
        bf.deck.Slide(by_region, title=f"{lead} {facts['lead_moved']}, more than any other region",
                      name="regions"),
        bf.deck.Slide(
            top_products,
            bf.Text("{product} alone made {product_share:.0%} of the quarter's revenue.", values=facts),
            title=f"{facts['product']} brought in the most", name="products"),
        bf.deck.Section(f"What's next in {next_quarter}", name="next"),
        focus,
        closing,
        footer=FOOTER, source=SOURCE,
    )


if __name__ == "__main__":
    bf.run(lambda: build(load()), out=HERE / "reports" / "index.html", name=TITLE, formatting=THEME)
