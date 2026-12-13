"""Pipeline health: how a daily data pipeline ran, from its log of runs.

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
TITLE = "Pipeline health"
THEME = bf.Formatting.from_accent("#4f46e5")
#: Rows per day: the same colour means the same number in every calendar that uses it.
ROWS = bf.Scale(["#e0e7ff", "#818cf8", "#4f46e5", "#1e1b4b"], domain=(0, 2000))


def load() -> pd.DataFrame:
    """The data: one row per run of the pipeline.

    build() needs run_at (when it started), status ("ok" or "failed"), rows and duration_s.
    This is the collection_log sample, a daily pipeline's runs over 120 days: replace it with
    your own log, from a CSV, a Parquet file or a database query.
    """
    return bf.datasets.load("collection_log")


def build(df: pd.DataFrame) -> bf.Briefing:
    """The report: its numbers, its blocks, and the words around them."""
    runs = df.sort_values("run_at").reset_index(drop=True)
    failed = runs["status"] == "failed"
    day = runs["run_at"].dt.normalize()
    end = day.max()
    calendar_days = pd.date_range(day.min(), end, freq="D")
    no_run = pd.Series(~calendar_days.isin(day), index=calendar_days)
    last = runs.iloc[-1]

    # Today's status is the headline.
    if failed.iloc[-1]:
        headline = "The last run failed"
    elif failed.any():
        headline = f"{(end - day[failed].max()).days} days without a failure"
    else:
        headline = f"No failure in {len(calendar_days)} days"

    # The last 30 days against the 30 before, each with its trend week by week.
    def period(first: pd.Timestamp, final: pd.Timestamp) -> tuple[int, float, float, int]:
        """Runs, failure rate, rows per successful run and days without a run, from first to final."""
        inside = (day >= first) & (day <= final)
        return (int(inside.sum()), float(failed[inside].mean()), float(runs.loc[inside & ~failed, "rows"].median()),
                int(no_run[first:final].sum()))

    now = period(end - pd.Timedelta(29, unit="D"), end)
    then = period(end - pd.Timedelta(59, unit="D"), end - pd.Timedelta(30, unit="D"))
    week = runs.assign(failed=failed).set_index("run_at").resample("W")
    kpis = bf.Group(
        bf.BigNumber("Runs", now[0], prev_value=then[0], format="{:,}", change_as="absolute",
                     sparkline=week["status"].count()),
        bf.BigNumber("Failure rate", now[1], prev_value=then[1], format="{:.1%}", change_as="points",
                     higher_is_better=False, sparkline=week["failed"].mean()),
        bf.BigNumber("Rows per run", now[2], prev_value=then[2], format="{:,.0f}", sparkline=week["rows"].median()),
        bf.BigNumber("Days without a run", now[3], prev_value=then[3], format="{:,}", change_as="absolute",
                     higher_is_better=False, sparkline=no_run.resample("W").sum()),
        columns=4,
    )

    # Rows per day; clicking a day picks out its runs in the table named "runs".
    calendar = bf.lab.CalendarHeatmap(runs, date="run_at", value="rows", colors=ROWS, selects="runs")

    # Runs per week, the failed ones in the theme's colour for bad news.
    per_week = (runs.assign(week=runs["run_at"].dt.to_period("W").dt.start_time,
                            outcome=failed.map({False: "Succeeded", True: "Failed"}))
                .groupby(["week", "outcome"], as_index=False).size())
    chart = px.bar(per_week, x="week", y="size", color="outcome", height=280, template=THEME.plotly_template(),
                   color_discrete_map={"Succeeded": bf.color.mix(THEME.accent_color, THEME.bg_color, 0.6),
                                       "Failed": THEME.down_color},
                   category_orders={"outcome": ["Succeeded", "Failed"]},
                   labels={"week": "", "size": "Runs", "outcome": ""})
    chart.update_layout(margin={"t": 30, "r": 10, "b": 10, "l": 10},
                        legend={"orientation": "h", "x": 0, "y": 1.02, "yanchor": "bottom"})
    weekly = bf.Plot(chart, caption="Runs per week, by the Monday they start on. Red runs failed.")
    when = "{:%a %d %b %Y, %H:%M}"
    failures = runs.loc[failed, ["run_at", "duration_s"]].sort_values("run_at", ascending=False)
    failed_table = bf.DataTable(
        failures.rename(columns={"run_at": "Started", "duration_s": "Seconds"}).reset_index(drop=True),
        formats={"Started": when, "Seconds": "{:.0f}"},
        caption="Every failed run, newest first. A failed run loads no rows.",
    )

    # Every run, to search and sort.
    table = bf.DataTable(runs.sort_values("run_at", ascending=False).reset_index(drop=True),
                         formats={"run_at": when, "rows": "{:,}", "duration_s": "{:.0f}"},
                         caption="Every run, newest first.", name="runs")

    missing, broke = int(no_run.sum()), int(failed.sum())
    facts = {
        "headline": headline,
        "last_run": bf.fmt.date(last["run_at"]), "last_rows": int(last["rows"]),
        "last_seconds": float(last["duration_s"]),
        "days": len(calendar_days), "runs": len(runs), "rows": int(runs["rows"].sum()),
        "gaps": f"{missing} of {len(calendar_days)} days had no run" if missing else "A run every day",
        "failures": f"{broke} of {len(runs)} runs failed" if broke else "No run failed",
    }
    return bf.Briefing(
        bf.Text("""
            ## {headline} {#auto}

            The last run, on {last_run}, loaded {last_rows:,} rows in {last_seconds:.0f} seconds. Over
            {days} days, {runs:,} runs loaded {rows:,} rows.
        """, values=facts),
        kpis,
        bf.Text("""
            ## {gaps} {#auto}

            Each square is a day: the darker it is, the more rows were loaded, and a blank square had no
            run. Click a day to find its runs in the table at the end.
        """, values=facts),
        calendar,
        bf.Text("## {failures} {#auto}", values=facts),
        weekly,
        failed_table,
        bf.Text("## Every run {#auto}"),
        table,
    )


if __name__ == "__main__":
    bf.run(lambda: build(load()), out=HERE / "reports" / "index.html", name=TITLE, formatting=THEME)
