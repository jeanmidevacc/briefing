"""Project status update: where a project stands, as slides.

    pip install briefing
    python build_deck.py --open          # writes reports/index.html and opens it

Everything is in this file: it loads the data, works out the numbers, and writes the
words and the slides. To use your own data, change load().
"""
from pathlib import Path

import pandas as pd

import briefing as bf

HERE = Path(__file__).parent
TITLE = "Project status update"
THEME = bf.Formatting.from_accent("#0f766e")
FOOTER = "Checkout rebuild · Internal"
#: The day of the update: what is done, and where "Today" sits on the timeline.
UPDATED = pd.Timestamp("2026-12-11")
#: Each status, and its chip's colour.
STATUS = {"on track": "up", "at risk": "#d97706", "late": "down"}


def load() -> dict[str, pd.DataFrame]:
    """The data: the workstreams, the milestones and the risks, written here row by row.

    build() needs three tables: workstreams (workstream, owner, status, progress, next_step),
    milestones (date, milestone) and risks (risk, impact, owner, mitigation). Keep them here
    and edit them each week, or read them from a spreadsheet or your tracker's export.
    """
    return {
        "workstreams": pd.DataFrame([
            ("Payments API", "Ana", "on track", 0.8, "Load test on Dec 15"),
            ("Checkout pages", "Ben", "on track", 0.7, "Usability test with 8 users"),
            ("Fraud rules", "Chloé", "at risk", 0.5, "Waiting for the vendor's test system"),
            ("Data migration", "Dev", "late", 0.3, "Second dry run after the schema fix"),
            ("Analytics", "Eli", "on track", 0.6, "Dashboards for the pilot"),
        ], columns=["workstream", "owner", "status", "progress", "next_step"]),
        "milestones": pd.DataFrame([
            ("2026-09-15", "Kick-off"),
            ("2026-10-20", "Design signed off"),
            ("2026-11-24", "API complete"),
            ("2027-01-12", "Pilot, 5% of traffic"),
            ("2027-02-16", "Full rollout"),
        ], columns=["date", "milestone"]).astype({"date": "datetime64[ns]"}),
        "risks": pd.DataFrame([
            ("The vendor's test system is late", "Fraud rules can't be tested before the pilot", "Chloé",
             "Test them against last month's recorded traffic meanwhile"),
            ("The migration's dry run failed", "A second failure moves the pilot by two weeks", "Dev",
             "Schema fix in review; dry run booked for Dec 18"),
            ("Holiday freeze, Dec 20 to Jan 4", "No releases for two weeks", "Ana",
             "The pilot date already allows for it"),
        ], columns=["risk", "impact", "owner", "mitigation"]),
    }


def day(date: pd.Timestamp) -> str:
    """A date as the slides write it: "January 12"."""
    return f"{date:%B} {date.day}"


def build(data: dict[str, pd.DataFrame]) -> bf.deck.Deck:
    """The deck: its numbers, its blocks, and the words around them."""
    work, milestones, risks = data["workstreams"], data["milestones"], data["risks"]

    # Each workstream's status: a chip per status, then the table.
    counts = work["status"].value_counts()
    chips = bf.Chips([bf.Chip(f"{counts[s]} {s}", color=color) for s, color in STATUS.items() if s in counts])
    table = bf.Table(pd.DataFrame({
        "Workstream": work["workstream"], "Owner": work["owner"], "Status": work["status"].str.capitalize(),
        "Done": work["progress"].map("{:.0%}".format), "Next step": work["next_step"],
    }), caption=f"Each workstream on {day(UPDATED)}.")

    # The milestones, evenly spaced, with Today between the last one reached and the next.
    done = int((milestones["date"] <= UPDATED).sum())
    timeline = bf.Timeline([(f"{d:%b} {d.day}", m) for d, m in zip(milestones["date"], milestones["milestone"],
                                                                 strict=True)],
                           now=done + 0.5 if done < len(milestones) else None)
    upcoming = milestones.iloc[done] if done < len(milestones) else milestones.iloc[-1]

    # The risks, a card each: what could happen, who owns it, what is being done.
    cards = bf.Group(*[bf.Card(f"**If it happens:** {r['impact']}.\n\n**Meanwhile:** {r['mitigation']}.",
                               title=str(r["risk"]), tags=[str(r["owner"])]) for r in risks.to_dict("records")],
                     columns=len(risks))

    cover = bf.deck.Cover("Checkout rebuild", subtitle="Status update", by="The checkout team",
                          date=bf.fmt.date(UPDATED))
    closing = bf.deck.Closing("Questions?", note=f"Next update: {day(UPDATED + pd.Timedelta(7, unit='D'))}",
                              contact="checkout-team@example.com")

    facts = {
        "on_track": int(counts.get("on track", 0)), "workstreams": len(work),
        "next": upcoming["milestone"].split(",")[0].lower(), "next_day": day(upcoming["date"]),
        "risks": len(risks),
    }
    return bf.deck.Deck(
        cover,
        bf.deck.Slide(chips, table, title=f"{facts['on_track']} of {facts['workstreams']} workstreams on track",
                      name="status", source=f"The workstream leads' updates, {day(UPDATED)}"),
        bf.deck.Slide(timeline, bf.Text("Dates move only with the steering group's agreement."),
                      title=f"Next: the {facts['next']}, on {facts['next_day']}", name="milestones"),
        bf.deck.Slide(cards, title=f"{facts['risks']} risks to watch", name="risks"),
        bf.deck.Slide(bf.Text("""
            - **A decision on the fraud vendor** by December 18: keep waiting, or test without them.
            - **Two more testers** for the usability sessions, from customer support.
            - **The steering group's agreement** to start the pilot on 5% of traffic.
        """), title="What we need", name="asks"),
        closing,
        footer=FOOTER,
    )


if __name__ == "__main__":
    bf.run(lambda: build(load()), out=HERE / "reports" / "index.html", name=TITLE, formatting=THEME)
