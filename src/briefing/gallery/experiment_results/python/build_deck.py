"""Experiment results: an A/B test told as slides, from the question to the decision.

    pip install briefing plotly
    python build_deck.py --open          # writes reports/index.html and opens it

Everything is in this file: it loads the data, works out the numbers, and writes the
words and the slides. To use your own data, change load().
"""
from pathlib import Path

import pandas as pd
import plotly.express as px

import briefing as bf

HERE = Path(__file__).parent
TITLE = "Experiment results"
THEME = bf.Formatting.from_accent("#0369a1")
FOOTER = "Growth analytics · Internal"
SOURCE = "The experiment sample of bf.datasets"
#: The two arms, as the data names them and as the slides do.
ARMS = {"control": "Old checkout", "treatment": "New checkout"}
#: The segments to check: a column, and a name for each of its values.
SEGMENTS: dict[str, dict[object, str]] = {"platform": {"web": "web", "ios": "iOS", "android": "Android"},
            "new_user": {True: "new users", False: "returning users"}}


def load() -> pd.DataFrame:
    """The data: one row per user in the test.

    build() needs variant ("control" or "treatment"), assigned_at, converted, the segment
    columns platform and new_user, and the guardrails latency_ms and refunded. This is the
    experiment sample, a four-week test of a new checkout on 20,000 users: replace it with
    your experiment's own export.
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


def build(df: pd.DataFrame) -> bf.deck.Deck:
    """The deck: its numbers, its blocks, and the words around them."""
    users = df.assign(converted=df["converted"].astype(float), refunded=df["refunded"].astype(float))
    arm = users["variant"]
    old, new = users[arm == "control"], users[arm == "treatment"]

    # Conversion, overall and in each segment: the new checkout's lift, with its interval.
    parts = {"all users": users}
    for column, names in SEGMENTS.items():
        parts.update({name: users[users[column] == value] for value, name in names.items()})
    segments = pd.DataFrame(
        [(name, *lift(part.loc[part["variant"] == "control", "converted"],
                      part.loc[part["variant"] == "treatment", "converted"])) for name, part in parts.items()],
        columns=["segment", "lift", "low", "high"],
    )
    overall = segments.iloc[0]
    losing = segments.loc[segments["high"] < 0, "segment"].tolist()

    # The result as one big number, and a line of context.
    result = bf.BigNumber("Conversion with the new checkout", new["converted"].mean(),
                          prev_value=old["converted"].mean(), format="{:.1%}", change_as="points")

    # Conversion so far, day by day: did the lead hold, or did it come from a few days?
    day = users["assigned_at"].dt.normalize().rename("day")
    daily = users.groupby([day, "variant"])["converted"].agg(["sum", "count"]).groupby(level="variant").cumsum()
    so_far = (daily["sum"] / daily["count"]).rename("rate").reset_index()
    by_day = so_far.pivot(index="day", columns="variant", values="rate")
    led, days = int((by_day["treatment"] > by_day["control"]).sum()), len(by_day)
    chart = px.line(so_far.assign(arm=so_far["variant"].map(ARMS)), x="day", y="rate", color="arm", height=340,
                    template=THEME.plotly_template(),
                    color_discrete_map={ARMS["control"]: THEME.muted_color, ARMS["treatment"]: THEME.accent_color},
                    labels={"day": "", "rate": "Conversion so far", "arm": ""})
    chart.update_layout(margin={"t": 30, "r": 10, "b": 10, "l": 10}, yaxis_tickformat=".1%",
                        legend={"orientation": "h", "x": 0, "y": 1.02, "yanchor": "bottom"})
    over_time = bf.Plot(chart, caption="The share of users who bought, among those who had entered the test by "
                                       "each day.")

    # Each segment's lift: a dot with its interval, red where the new checkout loses.
    verdicts = segments.assign(
        verdict=["Loses" if high < 0 else "Wins" if low > 0 else "Unclear"
                 for low, high in zip(segments["low"], segments["high"], strict=True)],
        points=segments["lift"] * 100, plus=(segments["high"] - segments["lift"]) * 100,
        minus=(segments["lift"] - segments["low"]) * 100,
    )
    chart = px.scatter(verdicts, x="points", y="segment", error_x="plus", error_x_minus="minus", color="verdict",
                       height=340, template=THEME.plotly_template(),
                       category_orders={"segment": segments["segment"].tolist(),
                                        "verdict": ["Wins", "Unclear", "Loses"]},
                       color_discrete_map={"Wins": THEME.up_color, "Unclear": THEME.muted_color,
                                           "Loses": THEME.down_color},
                       labels={"points": "Lift in conversion (points)", "segment": "", "verdict": ""})
    chart.add_vline(x=0, line_width=1, line_color=THEME.muted_color)
    chart.update_traces(marker_size=10)
    chart.update_layout(margin={"t": 30, "r": 10, "b": 10, "l": 10},
                        legend={"orientation": "h", "x": 0, "y": 1.02, "yanchor": "bottom"})
    by_segment = bf.Plot(chart, caption="The lift in each segment, with its 95% interval: left of 0, the new "
                                        "checkout converts less.")

    # The guardrails, which the change must not make worse: load time, and refunds among buyers.
    buyers = users[users["converted"] == 1]
    guards = {
        "load time": (old["latency_ms"], new["latency_ms"], "{:,.0f} ms", "{:+,.0f} ms", 1),
        "refund rate": (buyers.loc[buyers["variant"] == "control", "refunded"],
                        buyers.loc[buyers["variant"] == "treatment", "refunded"], "{:.1%}", "{:+.1f} pt", 100),
    }
    rows, worse = [], []
    for guard, (before, after, shown, change, scale) in guards.items():
        gap, low, high = lift(before, after)
        shift = gap * scale if abs(gap * scale) >= 0.05 else 0.0  # no "-0 ms" for a change too small to show
        verdict = "worse" if low > 0 else "better" if high < 0 else "held"
        if verdict == "worse":
            worse.append(guard)
        rows.append({"Guardrail": guard.capitalize(), ARMS["control"]: shown.format(before.mean()),
                     ARMS["treatment"]: shown.format(after.mean()), "Change": change.format(shift),
                     "Verdict": verdict.capitalize()})
    guardrails = bf.Table(pd.DataFrame(rows), caption="A guardrail got worse when its whole interval is above 0.")

    # The decision.
    if worse:
        decision = f"Don't ship the new checkout yet: {listed(worse)} got worse"
    elif overall["low"] > 0:
        decision = f"Ship the new checkout, except on {listed(losing)}" if losing else "Ship the new checkout"
    elif overall["high"] < 0:
        decision = "Keep the old checkout: the new one converts less"
    else:
        decision = "No clear winner yet: keep the test running"

    start, end = bf.fmt.date(day.min()), bf.fmt.date(day.max())
    cover = bf.deck.Cover("Does the new checkout sell more?", subtitle="A/B test results",
                          by="Growth analytics", date=end)
    method = bf.Steps(["Split users at random", ("Measure", "conversion"), ("Check", "load time and refunds"),
                       "Decide"], current=4)
    call = bf.deck.KeyMessage(decision, note=f"{days} days, {len(users):,} users, {start} to {end}")
    closing = bf.deck.Closing("Questions?", note="The full readout has every number",
                              contact="growth-analytics@example.com")

    facts = {
        "users": len(users), "start": start, "end": end,
        "lift": overall["lift"] * 100, "low": overall["low"] * 100, "high": overall["high"] * 100,
        "headline": ("The new checkout converts more" if overall["low"] > 0
                     else "The new checkout converts less" if overall["high"] < 0 else "No clear difference yet"),
        "timeline": "It led from the first day" if led == days else f"It led on {led} of {days} days",
        "segments": f"But it loses on {listed(losing)}" if losing else "No segment converts less with it",
        "guardrails": f"{listed(worse).capitalize()} got worse" if worse else "The guardrails held",
    }
    return bf.deck.Deck(
        cover,
        bf.deck.Slide(
            bf.Text("From {start} to {end}, {users:,} users saw the old checkout or the new one, half each, "
                    "at random.", values=facts),
            method, title="Did the new checkout convert more users?", name="question"),
        bf.deck.Slide(
            result,
            bf.Text("{lift:+.1f} points, with a 95% interval from {low:+.1f} to {high:+.1f}.", values=facts),
            title=facts["headline"], name="result"),
        bf.deck.Slide(over_time, title=facts["timeline"], name="over-time"),
        bf.deck.Slide(by_segment, title=facts["segments"], name="segments"),
        bf.deck.Slide(guardrails, title=facts["guardrails"], name="guardrails"),
        call,
        closing,
        footer=FOOTER, source=SOURCE,
    )


if __name__ == "__main__":
    bf.run(lambda: build(load()), out=HERE / "reports" / "index.html", name=TITLE, formatting=THEME)
