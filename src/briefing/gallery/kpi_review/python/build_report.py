"""KPI review: the latest month against the one before, from a shop's order lines.

    pip install briefing plotly
    python build_report.py --open        # writes reports/index.html and opens it

Everything is in this file: it loads the data, works out the numbers, and writes the
words and the blocks. To use your own data, change load().
"""
from pathlib import Path

import pandas as pd
import plotly.express as px

import briefing as bf

HERE = Path(__file__).parent
TITLE = "KPI review"
THEME = bf.Formatting.from_accent("#0f766e")


def load() -> pd.DataFrame:
    """The data: one row per order line.

    build() needs ordered_at, order_id, customer_id, region, category, product, units and
    revenue. This is the sales sample, a shop's order lines over 2025: replace it with your
    own, from a CSV, a Parquet file or a database query.
    """
    return bf.datasets.load("sales")


def moved(change: float) -> str:
    """A change in words: "grew 8%", "fell 11%" or "held steady"."""
    if abs(change) < 0.005:
        return "held steady"
    return f"{'grew' if change > 0 else 'fell'} {abs(change):.0%}"


def build(df: pd.DataFrame) -> bf.Briefing:
    """The report: its numbers, its blocks, and the words around them."""
    df = df.assign(month=df["ordered_at"].dt.to_period("M"))
    monthly = df.groupby("month").agg(
        revenue=("revenue", "sum"), orders=("order_id", "nunique"), customers=("customer_id", "nunique"),
    )
    monthly["average_order"] = monthly["revenue"] / monthly["orders"]
    now, before = monthly.index[-1], monthly.index[-2]
    month, prev_month, year = now.strftime("%B"), before.strftime("%B"), now.strftime("%Y")
    this, last = monthly.loc[now], monthly.loc[before]

    # Each number against the month before, with its trend over the year.
    kpis = bf.Group(
        bf.BigNumber("Revenue", this["revenue"], prev_value=last["revenue"], format="${:,.0f}",
                     sparkline=monthly["revenue"]),
        bf.BigNumber("Orders", this["orders"], prev_value=last["orders"], format="{:,.0f}",
                     sparkline=monthly["orders"]),
        bf.BigNumber("Average order", this["average_order"], prev_value=last["average_order"],
                     format="${:,.2f}", sparkline=monthly["average_order"]),
        bf.BigNumber("Customers", this["customers"], prev_value=last["customers"], format="{:,.0f}",
                     sparkline=monthly["customers"]),
        columns=4,
    )

    # Revenue by month, the latest one in the accent colour.
    by_month = monthly.reset_index()
    by_month["label"] = by_month["month"].dt.strftime("%b")
    pale = bf.color.mix(THEME.accent_color, THEME.bg_color, 0.6)
    chart = px.bar(by_month, x="label", y="revenue", height=300, template=THEME.plotly_template(),
                   labels={"label": "", "revenue": ""})
    chart.update_traces(marker_color=[THEME.accent_color if m == now else pale for m in by_month["month"]],
                        hovertemplate="%{x}: $%{y:,.0f}<extra></extra>")
    chart.update_layout(margin={"t": 10, "r": 10, "b": 10, "l": 10}, yaxis_tickformat="$,.0f")
    peak = monthly.index[int(monthly["revenue"].to_numpy().argmax())]  # the best month
    by_month_plot = bf.Plot(chart, caption=f"Revenue by month in {year}, with {month} in the darker colour.")

    # Revenue by region, this month against the one before, the largest change first.
    regions = df[df["month"].isin([before, now])].pivot_table(
        index="region", columns="month", values="revenue", aggfunc="sum", fill_value=0,
    )
    regions = pd.DataFrame({
        "Region": regions.index,
        prev_month: regions[before].to_numpy(),
        month: regions[now].to_numpy(),
        "Change": (regions[now] / regions[before] - 1).to_numpy(),
    })
    regions = regions.reindex(regions["Change"].abs().sort_values(ascending=False).index)
    tint = [f"color: {THEME.up_color if v > 0 else THEME.down_color}" for v in regions["Change"]]
    region_table = bf.Table(
        regions.style.format({prev_month: "${:,.0f}", month: "${:,.0f}", "Change": "{:+.1%}"})
        .apply(lambda _: tint, subset=["Change"]).hide(axis="index"),
        caption=f"Revenue by region, {month} against {prev_month}, the largest change first.",
    )
    first = regions.iloc[0]

    # The five products that brought in the most this month.
    products = (df[df["month"] == now].groupby(["product", "category"], as_index=False)
                .agg(units=("units", "sum"), revenue=("revenue", "sum"))
                .sort_values("revenue", ascending=False).head(5))
    products["share"] = products["revenue"] / this["revenue"]
    products.columns = pd.Index(["Product", "Category", "Units", "Revenue", "Share of revenue"])
    product_table = bf.Table(
        products.style.format({"Units": "{:,}", "Revenue": "${:,.0f}", "Share of revenue": "{:.0%}"})
        .hide(axis="index"),
        caption=f"The five products that brought in the most in {month}, and their share of its revenue.",
    )

    facts = {
        "month": month, "year": year, "prev_month": prev_month,
        "revenue": this["revenue"], "revenue_moved": moved(this["revenue"] / last["revenue"] - 1),
        "orders": int(this["orders"]), "customers": int(this["customers"]),
        "peak": peak.strftime("%B"),
        "region": first["Region"], "region_moved": moved(first["Change"]),
        "product": products.iloc[0]["Product"],
    }
    return bf.Briefing(
        bf.Text("""
            ## Revenue {revenue_moved} in {month} {#auto}

            {month} {year} against {prev_month}: ${revenue:,.0f} of revenue, from {orders:,} orders and
            {customers:,} customers.
        """, values=facts),
        kpis,
        bf.Text("## {peak} was the year's best month {#auto}", values=facts),
        by_month_plot,
        bf.Text("## {region} {region_moved}, more than any other region {#auto}", values=facts),
        region_table,
        bf.Text("## {product} brought in the most in {month} {#auto}", values=facts),
        product_table,
    )


if __name__ == "__main__":
    bf.run(lambda: build(load()), out=HERE / "reports" / "index.html", name=TITLE, formatting=THEME)
