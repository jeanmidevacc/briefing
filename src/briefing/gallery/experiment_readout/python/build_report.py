"""Experiment readout: an A/B test's result, the decision first.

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
TITLE = "Experiment readout"
THEME = bf.Formatting.from_accent("#0369a1")
#: The two arms, as the data names them and as the report does.
ARMS = {"control": "Old checkout", "treatment": "New checkout"}
#: The segments to check: a column, and a name for each of its values.
SEGMENTS: dict[str, dict[object, str]] = {"platform": {"web": "web", "ios": "iOS", "android": "Android"},
            "new_user": {True: "new users", False: "returning users"}}


def load() -> pd.DataFrame:
    """The data: one row per user in the test.

    build() needs variant ("control" or "treatment"), assigned_at (when the user entered the
    test), converted, revenue, the segment columns platform and new_user, and the guardrails
    latency_ms and refunded. This is the experiment sample, a four-week test of a new checkout
    on 20,000 users: replace it with your experiment's own export.
    """
    return bf.datasets.load("experiment")


def lift(control: pd.Series, treatment: pd.Series) -> tuple[float, float, float]:
    """Treatment's mean minus control's, with its 95% interval (the normal approximation)."""
    gap = float(treatment.mean() - control.mean())
    spread = 1.96 * float(control.var() / len(control) + treatment.var() / len(treatment)) ** 0.5
    return gap, gap - spread, gap + spread


def listed(names: list[str]) -> str:
    """Names as a sentence lists them: "web, iOS and Android"."""
    return names[0] if len(names) == 1 else f"{', '.join(names[:-1])} and {names[-1]}"


def build(df: pd.DataFrame) -> bf.Briefing:
    """The report: its numbers, its blocks, and the words around them."""
    users = df.assign(converted=df["converted"].astype(float), refunded=df["refunded"].astype(float))
    arm = users["variant"]

    # Conversion, overall and in each segment: the new checkout's lift, with its interval.
    parts = {"all users": users}
    for column, names in SEGMENTS.items():
        parts.update({name: users[users[column] == value] for value, name in names.items()})
    segments = pd.DataFrame(
        [(name, len(part), part.loc[arm == "control", "converted"].mean(),
          part.loc[arm == "treatment", "converted"].mean(),
          *lift(part.loc[arm == "control", "converted"], part.loc[arm == "treatment", "converted"]))
         for name, part in parts.items()],
        columns=["segment", "users", "old", "new", "lift", "low", "high"],
    )
    overall = segments.iloc[0]
    losing = segments.loc[segments["high"] < 0, "segment"].tolist()

    # The guardrails, which the change must not make worse: load time, and refunds among buyers.
    # Each has its values, how to show them and a change, and the change's scale: a rate changes in points.
    buyers = users[users["converted"] == 1]
    guards = {
        "load time": (users.loc[arm == "control", "latency_ms"], users.loc[arm == "treatment", "latency_ms"],
                      "{:,.0f} ms", "{:+,.0f} ms", 1),
        "refund rate": (buyers.loc[buyers["variant"] == "control", "refunded"],
                        buyers.loc[buyers["variant"] == "treatment", "refunded"],
                        "{:.1%}", "{:+.1f} pt", 100),
    }
    guard_rows, worse = [], []
    for guard, (old, new, shown, change, scale) in guards.items():
        gap, low, high = lift(old, new)
        verdict = "worse" if low > 0 else "better" if high < 0 else "held"
        if verdict == "worse":
            worse.append(guard)
        guard_rows.append({"Guardrail": guard.capitalize(), ARMS["control"]: shown.format(old.mean()),
                           ARMS["treatment"]: shown.format(new.mean()), "Change": change.format(gap * scale),
                           "95% interval": f"{change.format(low * scale)} to {change.format(high * scale)}",
                           "Verdict": verdict})

    # The decision comes first.
    if worse:
        decision = f"Don't ship the new checkout yet: {listed(worse)} got worse"
    elif overall["low"] > 0:
        decision = f"Ship the new checkout, except on {listed(losing)}" if losing else "Ship the new checkout"
    elif overall["high"] < 0:
        decision = "Keep the old checkout: the new one converts less"
    else:
        decision = "No clear winner yet: keep the test running"

    old_users, new_users = users[arm == "control"], users[arm == "treatment"]
    kpis = bf.Group(
        bf.BigNumber("Conversion", new_users["converted"].mean(), prev_value=old_users["converted"].mean(),
                     format="{:.1%}", change_as="points"),
        bf.BigNumber("Revenue per user", new_users["revenue"].mean(), prev_value=old_users["revenue"].mean(),
                     format="${:,.2f}"),
        bf.BigNumber("Load time, median", new_users["latency_ms"].median(),
                     prev_value=old_users["latency_ms"].median(), format="{:,.0f} ms", higher_is_better=False),
        bf.BigNumber("Refund rate", buyers.loc[buyers["variant"] == "treatment", "refunded"].mean(),
                     prev_value=buyers.loc[buyers["variant"] == "control", "refunded"].mean(), format="{:.1%}",
                     change_as="points", higher_is_better=False),
        columns=4,
    )

    # Conversion so far, day by day: did the lead hold, or did it come from a few days?
    day = users["assigned_at"].dt.normalize().rename("day")
    daily = users.groupby([day, "variant"])["converted"].agg(["sum", "count"]).groupby(level="variant").cumsum()
    so_far = (daily["sum"] / daily["count"]).rename("rate").reset_index()
    by_day = so_far.pivot(index="day", columns="variant", values="rate")
    led, days = int((by_day["treatment"] > by_day["control"]).sum()), len(by_day)
    chart = px.line(so_far.assign(arm=so_far["variant"].map(ARMS)), x="day", y="rate", color="arm", height=300,
                    template=THEME.plotly_template(),
                    color_discrete_map={ARMS["control"]: THEME.muted_color, ARMS["treatment"]: THEME.accent_color},
                    labels={"day": "", "rate": "Conversion so far", "arm": ""})
    chart.update_layout(margin={"t": 30, "r": 10, "b": 10, "l": 10}, yaxis_tickformat=".0%",
                        legend={"orientation": "h", "x": 0, "y": 1.02, "yanchor": "bottom"})
    timeline = bf.Plot(chart, caption="The share of users who bought, among those who had entered the test by each "
                                      "day. The lines settle as users add up.")

    # Each segment's lift: a dot with its interval, red where the new checkout loses.
    verdicts = segments.assign(
        verdict=["Loses" if high < 0 else "Wins" if low > 0 else "Unclear"
                 for low, high in zip(segments["low"], segments["high"], strict=True)],
        points=segments["lift"] * 100, plus=(segments["high"] - segments["lift"]) * 100,
        minus=(segments["lift"] - segments["low"]) * 100,
    )
    chart = px.scatter(verdicts, x="points", y="segment", error_x="plus", error_x_minus="minus", color="verdict",
                       height=300, template=THEME.plotly_template(),
                       category_orders={"segment": segments["segment"].tolist(),
                                        "verdict": ["Wins", "Unclear", "Loses"]},
                       color_discrete_map={"Wins": THEME.up_color, "Unclear": THEME.muted_color,
                                           "Loses": THEME.down_color},
                       labels={"points": "Lift in conversion (points)", "segment": "", "verdict": ""})
    chart.add_vline(x=0, line_width=1, line_color=THEME.muted_color)
    chart.update_traces(marker_size=10)
    chart.update_layout(margin={"t": 30, "r": 10, "b": 10, "l": 10},
                        legend={"orientation": "h", "x": 0, "y": 1.02, "yanchor": "bottom"})
    by_segment = bf.Plot(chart, caption="The new checkout's lift in each segment, with its 95% interval. Where "
                                        "the interval sits left of 0, it converts less than the old one.")
    segment_table = bf.Table(pd.DataFrame({
        "Segment": segments["segment"], "Users": segments["users"].map("{:,}".format),
        ARMS["control"]: segments["old"].map("{:.1%}".format), ARMS["treatment"]: segments["new"].map("{:.1%}".format),
        "Lift": (segments["lift"] * 100).map("{:+.1f} pt".format),
        "95% interval": [f"{low * 100:+.1f} to {high * 100:+.1f}"
                         for low, high in zip(segments["low"], segments["high"], strict=True)],
    }), caption="Conversion in each segment, for each checkout.")
    guard_table = bf.Table(pd.DataFrame(guard_rows),
                           caption="A guardrail got worse when its whole interval is above 0.")

    facts = {
        "decision": decision,
        "days": days, "start": bf.fmt.date(day.min()), "end": bf.fmt.date(day.max()), "users": len(users),
        "new_rate": overall["new"], "old_rate": overall["old"], "lift": overall["lift"] * 100,
        "low": overall["low"] * 100, "high": overall["high"] * 100,
        "timeline": "The new checkout led from the first day" if led == days
        else f"The new checkout led on {led} of {days} days",
        "segments": f"The new checkout loses on {listed(losing)}" if losing
        else "No segment converts less with the new checkout",
        "guardrails": f"{listed(worse).capitalize()} got worse" if worse else "The guardrails held",
    }
    return bf.Briefing(
        bf.Text("""
            ## {decision} {#auto}

            Over {days} days, from {start} to {end}, {users:,} users saw the old checkout or the new
            one, half each. The new one converted {new_rate:.1%} of them and the old one {old_rate:.1%}:
            {lift:+.1f} points, with a 95% interval from {low:+.1f} to {high:+.1f}. Each number below is
            the new checkout's, against the old one's.
        """, values=facts),
        kpis,
        bf.Text("## {timeline} {#auto}", values=facts),
        timeline,
        bf.Text("""
            ## {segments} {#auto}

            A change can win overall and lose for some users. Each segment is split as the test
            was, so its two arms compare fairly.
        """, values=facts),
        by_segment,
        segment_table,
        bf.Text("""
            ## {guardrails} {#auto}

            The new checkout shouldn't load slower or bring more refunds.
        """, values=facts),
        guard_table,
        bf.Text("""
            ## How to read this {#auto}

            Users were split at random, so the two arms differ only by the checkout they saw. Each
            interval is the normal approximation of a 95% confidence interval: an interval that
            excludes 0 is a difference the test can tell from noise.
        """),
    )


if __name__ == "__main__":
    bf.run(lambda: build(load()), out=HERE / "reports" / "index.html", name=TITLE, formatting=THEME)
