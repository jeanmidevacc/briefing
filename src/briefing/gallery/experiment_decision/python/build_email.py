"""Experiment decision: an A/B test's decision and the numbers behind it, as an email.

    pip install briefing
    python build_email.py --open         # writes reports/index.html and .eml, opens the first

Everything is in this file: it loads the data, works out the numbers, and writes the
words and the blocks. To use your own data, change load().
"""
from pathlib import Path

import pandas as pd

import briefing as bf

HERE = Path(__file__).parent
TITLE = "Experiment decision"
THEME = bf.Formatting.from_accent("#0369a1")
FOOTER = "Growth analytics"
#: The full readout: the email's "Open the full report" button.
LINK = "https://example.com/experiments/new-checkout.html"
#: The two arms, as the data names them and as the email does.
ARMS = {"control": "Old checkout", "treatment": "New checkout"}
#: The platforms, as the data names them and as the email does.
PLATFORMS = {"web": "web", "ios": "iOS", "android": "Android"}


def load() -> pd.DataFrame:
    """The data: one row per user in the test.

    build() needs variant ("control" or "treatment"), assigned_at, converted, platform, and
    the guardrails latency_ms and refunded. This is the experiment sample, a four-week test
    of a new checkout on 20,000 users: replace it with your experiment's own export.
    """
    return bf.datasets.load("experiment")


def lift(control: pd.Series, treatment: pd.Series) -> tuple[float, float, float]:
    """Treatment's mean minus control's, with its 95% interval (the normal approximation)."""
    gap = float(treatment.mean() - control.mean())
    spread = 1.96 * float(control.var() / len(control) + treatment.var() / len(treatment)) ** 0.5
    return gap, gap - spread, gap + spread


def build(df: pd.DataFrame) -> bf.email.Digest:
    """The email: its numbers, its blocks, and the words around them."""
    users = df.assign(converted=df["converted"].astype(float), refunded=df["refunded"].astype(float))
    old, new = users[users["variant"] == "control"], users[users["variant"] == "treatment"]
    gap, low, high = lift(old["converted"], new["converted"])

    # The platforms where the new checkout converts less: its interval below 0.
    losing = [PLATFORMS[str(platform)] for platform, part in users.groupby("platform")
              if lift(part.loc[part["variant"] == "control", "converted"],
                      part.loc[part["variant"] == "treatment", "converted"])[2] < 0]

    # The guardrails, which the change must not make worse.
    buyers = users[users["converted"] == 1]
    guards = {
        "Load time": (old["latency_ms"], new["latency_ms"], "{:,.0f} ms"),
        "Refund rate": (buyers.loc[buyers["variant"] == "control", "refunded"],
                        buyers.loc[buyers["variant"] == "treatment", "refunded"], "{:.1%}"),
    }
    rows, worse = [], []
    for guard, (before, after, shown) in guards.items():
        _, floor, ceiling = lift(before, after)
        verdict = "Worse" if floor > 0 else "Better" if ceiling < 0 else "Held"
        if verdict == "Worse":
            worse.append(guard.lower())
        rows.append({"Guardrail": guard, ARMS["control"]: shown.format(before.mean()),
                     ARMS["treatment"]: shown.format(after.mean()), "Verdict": verdict})
    guardrails = bf.Table(pd.DataFrame(rows), caption="A guardrail is worse when its whole 95% interval says so.")

    if worse:
        decision, level = f"Don't ship the new checkout yet: {' and '.join(worse)} got worse", "error"
    elif low > 0:
        decision, level = "Ship the new checkout" + (f", except on {', '.join(losing)}" if losing else ""), "success"
    else:
        decision, level = "Keep the test running: no clear winner yet", "warning"
    call = bf.Alert(decision, level=level, title="Decision")
    result = bf.BigNumber("Conversion with the new checkout", new["converted"].mean(),
                          prev_value=old["converted"].mean(), format="{:.1%}", change_as="points")

    day = users["assigned_at"]
    facts = {
        "days": (day.max().normalize() - day.min().normalize()).days + 1, "users": len(users),
        "lift": gap * 100, "low": low * 100, "high": high * 100,
        "guardrails": "The guardrails held" if not worse else "A guardrail got worse",
    }
    return bf.email.Digest(
        bf.Text("## The new checkout: the test is over"),
        call,
        bf.Text("{days} days, {users:,} users, half on each checkout, at random.", values=facts),
        result,
        bf.Text("""
            {lift:+.1f} points, with a 95% interval from {low:+.1f} to {high:+.1f}.

            ## {guardrails}
        """, values=facts),
        guardrails,
        link=LINK, footer=FOOTER,
    )


if __name__ == "__main__":
    bf.run(lambda: build(load()), out=HERE / "reports" / "index.html", name=TITLE, formatting=THEME)
