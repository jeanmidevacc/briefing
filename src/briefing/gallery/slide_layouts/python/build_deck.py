"""Slide layouts: one slide per layout, all 18, on the sales sample.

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
TITLE = "Slide layouts"
THEME = bf.Formatting.from_accent("#4f46e5")
FOOTER = "Slide layouts · briefing"
SOURCE = "Order lines, the sales sample of bf.datasets"
#: "Title only": a slide for what no block draws, here a 2 x 2 matrix in plain HTML.
MATRIX = """
<div style="display: grid; grid-template-columns: auto 1fr 1fr; gap: 8px; align-items: stretch">
  <span></span><b style="text-align: center">Low effort</b><b style="text-align: center">High effort</b>
  <b style="align-self: center">High impact</b>
  <div style="padding: 16px; border-radius: var(--bf-radius); background: var(--bf-accent); color: var(--bf-on-accent)">
    <b>Do first</b><br>Bundle discounts in the East</div>
  <div style="padding: 16px; border-radius: var(--bf-radius); border: 1px solid var(--bf-border)">
    <b>Plan</b><br>Open the South warehouse</div>
  <b style="align-self: center">Low impact</b>
  <div style="padding: 16px; border-radius: var(--bf-radius); border: 1px solid var(--bf-border)">
    <b>Fill in</b><br>Refresh product photos</div>
  <div style="padding: 16px; border-radius: var(--bf-radius); border: 1px dashed var(--bf-border);
              color: var(--bf-muted)">
    <b>Drop</b><br>A loyalty app</div>
</div>
"""


def load() -> pd.DataFrame:
    """The data: one row per order line.

    build() needs ordered_at, order_id, customer_id, region, product, units and revenue.
    This is the sales sample, a shop's order lines over 2025.
    """
    return bf.datasets.load("sales")


def on_slide(chart: t.Any) -> t.Any:
    """A Plotly chart's look on a slide: small margins, the legend above the plot."""
    chart.update_layout(margin={"t": 30, "r": 10, "b": 10, "l": 10},
                        legend={"orientation": "h", "x": 0, "y": 1.02, "yanchor": "bottom", "title": ""})
    return chart


def build(df: pd.DataFrame) -> bf.deck.Deck:
    """The deck: its numbers, its blocks, and the words around them."""
    df = df.assign(quarter=df["ordered_at"].dt.to_period("Q"), month=df["ordered_at"].dt.to_period("M"))
    quarters = df.groupby("quarter").agg(revenue=("revenue", "sum"), orders=("order_id", "nunique"),
                                         customers=("customer_id", "nunique"), units=("units", "sum"))
    quarters["average_order"] = quarters["revenue"] / quarters["orders"]
    now, before = quarters.index[-1], quarters.index[-2]
    this, last = quarters.loc[now], quarters.loc[before]
    quarter, prev_quarter = f"Q{now.quarter} {now.year}", f"Q{before.quarter} {before.year}"
    current = df[df["quarter"] == now]
    pale = bf.color.mix(THEME.accent_color, THEME.bg_color, 0.6)

    # 5. Two columns: revenue by region, beside the words.
    regions = current.groupby("region")["revenue"].sum().sort_values()
    by_region = bf.Plot(on_slide(px.bar(x=regions.to_numpy(), y=regions.index, orientation="h", height=300,
                                        template=THEME.plotly_template(), labels={"x": "", "y": ""},
                                        color_discrete_sequence=[THEME.accent_color])))
    two_columns = bf.Group(
        bf.Text(f"""
            - **{regions.index[-1]}** brought in the most: ${regions.iloc[-1]:,.0f}.
            - **{regions.index[0]}** the least: ${regions.iloc[0]:,.0f}.
            - Every region grew against {prev_quarter}.
        """),
        by_region, columns=2,
    )

    # 6. Comparison: the two quarters, side by side.
    def side(name: str, row: pd.Series) -> bf.Card:
        return bf.Card(f"**${row['revenue']:,.0f}** of revenue\n\n{row['orders']:,.0f} orders from "
                       f"{row['customers']:,.0f} customers\n\n${row['average_order']:,.2f} per order", title=name)
    comparison = bf.Group(side(prev_quarter, last), side(quarter, this), columns=2)

    # 8 and 9. A big number, then a row of them, each against the quarter before.
    revenue = bf.BigNumber("Revenue", this["revenue"], prev_value=last["revenue"], format="${:,.0f}")
    kpis = bf.Group(
        revenue,
        bf.BigNumber("Orders", this["orders"], prev_value=last["orders"], format="{:,.0f}"),
        bf.BigNumber("Average order", this["average_order"], prev_value=last["average_order"], format="${:,.2f}"),
        bf.BigNumber("Customers", this["customers"], prev_value=last["customers"], format="{:,.0f}"),
        columns=4,
    )

    # 10. Chart + takeaway: revenue by month, the quarter highlighted, and what to see in it.
    monthly = df.groupby("month")["revenue"].sum()
    chart = px.bar(x=[m.strftime("%b") for m in monthly.index], y=monthly.to_numpy(), height=320,
                   template=THEME.plotly_template(), labels={"x": "", "y": ""})
    chart.update_traces(marker_color=[THEME.accent_color if m.asfreq("Q") == now else pale for m in monthly.index])
    by_month = bf.Plot(on_slide(chart))
    best = monthly.index[int(monthly.to_numpy().argmax())].to_timestamp()  # the year's best month
    takeaway = bf.Group(by_month, bf.Card(f"""
        - {quarter} brought in {this["revenue"] / monthly.sum():.0%} of the year's revenue.
        - Its best month, {best:%B}, was the year's best.
        - The quieter months come before it.
    """, title="What it shows"), columns=2, widths=[2, 1])

    # 11. A full-width chart: revenue day by day, and its 7-day average.
    daily = df.set_index("ordered_at")["revenue"].resample("D").sum()
    days = pd.DataFrame({"day": daily.index, "Each day": daily.to_numpy(),
                         "7-day average": daily.rolling(7, min_periods=1).mean().to_numpy()})
    chart = px.line(days, x="day", y=["Each day", "7-day average"], height=360, template=THEME.plotly_template(),
                    labels={"day": "", "value": "", "variable": ""},
                    color_discrete_map={"Each day": pale, "7-day average": THEME.accent_color})
    full_chart = bf.Plot(on_slide(chart))

    # 12. A table: the seven products that brought in the most this quarter.
    products = (current.groupby("product").agg(units=("units", "sum"), revenue=("revenue", "sum"))
                .sort_values("revenue", ascending=False).head(7))
    table = bf.Table(pd.DataFrame({
        "Product": products.index, "Units": products["units"].map("{:,}".format).to_numpy(),
        "Revenue": products["revenue"].map("${:,.0f}".format).to_numpy(),
        "Share": (products["revenue"] / this["revenue"]).map("{:.0%}".format).to_numpy(),
    }), caption=f"The seven products that brought in the most in {quarter}.")

    # 13 to 15. A process, a timeline, and an open canvas.
    process = bf.Steps(["Order lines", ("Clean", "tests and returns out"), ("Sum up", "by month and region"),
                        ("Present", "this deck")], current=4)
    timeline = bf.Timeline([("Jan", f"{quarter} close"), ("Feb", "Pricing test"), ("Apr", "South warehouse"),
                            ("Jun", "Mid-year review")], now=1.5)
    matrix = bf.HTML(MATRIX)

    # The special slides, and a blank one: a slide without a title.
    cover = bf.deck.Cover("Slide layouts", subtitle="Every layout of a deck, on the sales sample",
                          by="Made with briefing", date="December 2026")
    message = bf.deck.KeyMessage(f"Revenue grew {this['revenue'] / last['revenue'] - 1:.0%} in {quarter}",
                                 note=f"Against {prev_quarter}, in every region")
    blank = bf.deck.Slide(by_month, name="blank")
    closing = bf.deck.Closing("Questions?", note="Copy any slide: each is a few lines of Python",
                              contact="analytics@example.com")
    appendix = bf.deck.Section("Appendix", quiet=True, name="appendix")

    facts = {"quarter": quarter, "prev_quarter": prev_quarter, "growth": this["revenue"] / last["revenue"] - 1}
    return bf.deck.Deck(
        cover,                                                                       # 1. Cover
        bf.deck.Agenda(),                                                            # 2. Agenda
        bf.deck.Section("Core content", name="content"),                             # 3. Section divider
        bf.deck.Slide(bf.Text("""
            - One title, one body: bullets, a paragraph or a picture.
            - Three to five bullets at most.
            - The title sits in the same place on every content slide.
        """), title="Title + content: the default slide", name="title-content"),     # 4. Title + content
        bf.deck.Slide(two_columns, title="Two columns: words beside a chart", name="two-columns"),
        bf.deck.Slide(comparison, title=f"Comparison: {prev_quarter} against {quarter}",
                      name="comparison"),                                            # 6. Comparison
        message,                                                                     # 7. Key message
        bf.deck.Section("Data slides", name="data"),
        bf.deck.Slide(revenue, bf.Text("Against {prev_quarter}, from the order lines.", values=facts),
                      title="Big number: one headline metric", name="big-number"),   # 8. Big number
        bf.deck.Slide(kpis, title="KPI row: a snapshot of several metrics", name="kpis"),
        bf.deck.Slide(takeaway, title=f"Chart + takeaway: {quarter} was the year's strongest",
                      name="chart-takeaway"),                                        # 10. Chart + takeaway
        bf.deck.Slide(full_chart, title="Full-width chart: revenue, day by day",
                      name="full-width-chart"),                                      # 11. Full-width chart
        bf.deck.Slide(table, title="Table: exact values to compare", name="table"),  # 12. Table
        bf.deck.Section("Process, time and open slides", name="open"),
        bf.deck.Slide(process, title="Process: how these numbers were made", name="process"),
        bf.deck.Slide(timeline, title="Timeline: what comes next", name="timeline"),
        bf.deck.Slide(matrix, title="Title only: an open canvas", name="title-only"),
        blank,                                                                       # Blank
        closing,                                                                     # 16. Closing
        appendix,                                                                    # Appendix divider
        bf.deck.Slide(bf.Text("""
            - **Revenue:** units times the unit price, less the discount.
            - **Orders:** distinct order numbers; an order has one or more lines.
            - **Quarter:** by the date of the order.
        """), title="Definitions", name="definitions"),
        footer=FOOTER, source=SOURCE,
    )


if __name__ == "__main__":
    bf.run(lambda: build(load()), out=HERE / "reports" / "index.html", name=TITLE, formatting=THEME)
