"""Model review: a new version of a model against the one in use, as slides.

    pip install briefing
    python build_deck.py --open          # writes reports/index.html and opens it

Everything is in this file: it loads the data, works out the numbers, and writes the
words and the slides. To use your own data, change load().
"""
from pathlib import Path

import briefing as bf

HERE = Path(__file__).parent
TITLE = "Model review"
THEME = bf.Formatting.from_accent("#7c3aed")
FOOTER = "Library assistant · Internal"
SOURCE = "240 test queries, the evals sample of bf.datasets"
#: The version in use, and the one that may replace it, as the data names them.
BASELINE, CANDIDATE = "v1", "v2"
#: The score that ranks the versions, and the judge's grade that passes an answer.
METRIC, PASS_GRADE = "ndcg@10", 2
#: How many answers the deck shows side by side: the queries where the versions differ most.
SIDE_BY_SIDE = 8


def load() -> bf.datasets.Tables:
    """The data: the test queries, and each version's scores, answers and sources.

    build() needs four tables: cases (case, prompt, then the columns to slice by), scores
    (case, model, metric, value: the metric and the judge's "grade"), responses (case,
    model, run, response, rationale) and sources (case, model, run, url, title). This is
    the evals sample, a library assistant's 240 test queries in English and French: replace
    it with your own evaluation's results.
    """
    return bf.datasets.load("evals")


def build(data: bf.datasets.Tables) -> bf.deck.Deck:
    """The deck: its numbers, its blocks, and the words around them."""
    cases, scores, responses, sources = data["cases"], data["scores"], data["responses"], data["sources"]
    by_model = scores.pivot_table(index="model", columns="metric", values="value")
    grades = scores[scores["metric"] == "grade"]
    passed = (grades["value"] >= PASS_GRADE).groupby(grades["model"]).mean()
    first = responses[responses["run"] == 1][["case", "model"]]
    cited = sources[sources["run"] == 1][["case", "model"]].drop_duplicates()
    cites = first.merge(cited, how="left", indicator=True)
    cite_rate = (cites["_merge"] == "both").groupby(cites["model"]).mean()
    old, new = by_model.loc[BASELINE], by_model.loc[CANDIDATE]

    # The headline scores: the new version's, against the one in use.
    kpis = bf.Group(
        bf.BigNumber(METRIC, new[METRIC], prev_value=old[METRIC], format="{:.3f}"),
        bf.BigNumber("Passed by the judge", passed[CANDIDATE], prev_value=passed[BASELINE], format="{:.0%}",
                     change_as="points"),
        bf.BigNumber("Mean grade, of 3", new["grade"], prev_value=old["grade"], format="{:.2f}",
                     change_as="absolute"),
        bf.BigNumber("Cites a source", cite_rate[CANDIDATE], prev_value=cite_rate[BASELINE], format="{:.0%}",
                     change_as="points"),
        columns=4,
    )

    # Where does the new version do worse? Each category's mean change in the metric.
    metric = scores[scores["metric"] == METRIC].pivot_table(index="case", columns="model", values="value")
    gaps = (metric[CANDIDATE] - metric[BASELINE]).rename("gap").to_frame().join(cases.set_index("case"))
    by_category = gaps.groupby("category")["gap"].mean().sort_values()
    worst, drop = str(by_category.index[0]), float(by_category.iloc[0])
    slices = bf.lab.SliceCompare(cases, scores, baseline=BASELINE)

    # The answers side by side, for the queries where the two differ most: a slide holds a few.
    differ = gaps["gap"].abs().nlargest(SIDE_BY_SIDE).index
    answers = bf.lab.ResponseCompare(cases[cases["case"].isin(differ)], responses[responses["case"].isin(differ)],
                                     scores=scores[scores["case"].isin(differ)],
                                     sources=sources[sources["case"].isin(differ)], baseline=BASELINE)

    better = new[METRIC] > old[METRIC] and passed[CANDIDATE] >= passed[BASELINE]
    if better and drop < 0:
        decision = f"Ship {CANDIDATE}, and fix {worst} next"
    elif better:
        decision = f"Ship {CANDIDATE}"
    else:
        decision = f"Keep {BASELINE}: {CANDIDATE} isn't better yet"
    cover = bf.deck.Cover(f"Is {CANDIDATE} ready to replace {BASELINE}?", subtitle="Model review",
                          by="The library assistant team", date="December 2026")
    call = bf.deck.KeyMessage(decision, note=f"{len(cases)} test queries, in English and French")
    closing = bf.deck.Closing("Questions?", note="Every answer is in the full evaluation report",
                              contact="assistant-team@example.com")

    headline = (f"{CANDIDATE} beats {BASELINE} overall" if new[METRIC] > old[METRIC]
                else f"{CANDIDATE} falls short of {BASELINE}")
    where = f"But it does worse on {worst}" if drop < 0 else f"It does better everywhere, least on {worst}"
    citing = f"{CANDIDATE} cites a source in {cite_rate[CANDIDATE]:.0%} of its answers"
    facts = {
        "headline": headline,
        "cases": len(cases), "candidate": CANDIDATE, "baseline": BASELINE,
        "slices": where,
        "drop": drop, "metric": METRIC,
        "answers": citing,
        "side_by_side": SIDE_BY_SIDE,
    }
    return bf.deck.Deck(
        cover,
        bf.deck.Slide(
            bf.Text("On {cases} test queries, each number is {candidate}'s, against {baseline}'s.", values=facts),
            kpis, title=headline, name="scores"),
        bf.deck.Slide(
            bf.Text("{drop:+.3f} {metric} on average. Each row is a slice of the queries: click one to see "
                    "both versions on it.", values=facts),
            slices, title=where, name="slices"),
        bf.deck.Slide(
            bf.Text("The {side_by_side} queries where the two versions differ most, side by side.", values=facts),
            answers, title=citing, name="answers"),
        call,
        closing,
        footer=FOOTER, source=SOURCE,
    )


if __name__ == "__main__":
    bf.run(lambda: build(load()), out=HERE / "reports" / "index.html", name=TITLE, formatting=THEME)
