"""Model evaluation: a new version of a model against the one in use, query by query.

    pip install briefing
    python build_report.py --open        # writes reports/index.html and opens it

Everything is in this file: it loads the data, works out the numbers, and writes the
words and the blocks. To use your own data, change load().
"""
from pathlib import Path

import pandas as pd

import briefing as bf

HERE = Path(__file__).parent
TITLE = "Model evaluation"
THEME = bf.Formatting.from_accent("#7c3aed")
#: The version in use, and the one that may replace it, as the data names them.
BASELINE, CANDIDATE = "v1", "v2"
#: The score that ranks the versions, and the judge's grade that passes an answer.
METRIC, PASS_GRADE = "ndcg@10", 2


def load() -> bf.datasets.Tables:
    """The data: the test queries, and each version's scores, answers and sources.

    build() needs five tables: cases (case, prompt, then the columns to slice by), scores
    (case, model, metric, value: the metric and the judge's "grade"), predictions (case,
    model, score: the model's own confidence, label: whether the judge passed the answer),
    responses (case, model, run, response, rationale) and sources (case, model, run, url,
    title). This is the evals sample, a library assistant's 240 test queries in English and
    French: replace it with your own evaluation's results.
    """
    return bf.datasets.load("evals")


def build(data: bf.datasets.Tables) -> bf.Briefing:
    """The report: its numbers, its blocks, and the words around them."""
    cases, scores, predictions = data["cases"], data["scores"], data["predictions"]
    responses, sources = data["responses"], data["sources"]
    by_model = scores.pivot_table(index="model", columns="metric", values="value")
    grades = scores[scores["metric"] == "grade"]
    passed = (grades["value"] >= PASS_GRADE).groupby(grades["model"]).mean()
    first = responses[responses["run"] == 1][["case", "model"]]
    cited = sources[["case", "model", "run"]].drop_duplicates()
    cites = first.merge(cited[cited["run"] == 1], how="left", indicator=True)
    cite_rate = (cites["_merge"] == "both").groupby(cites["model"]).mean()
    answers = responses.pivot_table(index=["case", "model"], columns="run", values="response", aggfunc="first")
    changed = (answers.iloc[:, 0] != answers.iloc[:, -1]).groupby(level="model").mean()

    old, new = by_model.loc[BASELINE], by_model.loc[CANDIDATE]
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
    slices = bf.lab.SliceCompare(cases, scores, baseline=BASELINE, selects="queries")
    table = bf.DataTable(cases, name="queries", wrap=["prompt"],
                         caption="The test queries. Click a slice above to keep only its own.")

    # The answers side by side, the largest gaps first.
    side_by_side = bf.lab.ResponseCompare(cases, responses, scores=scores, sources=sources, baseline=BASELINE)

    # A pass mark on the new version's own score: when to show its answer, or hand over to a person.
    own = predictions[predictions["model"] == CANDIDATE]
    marks = pd.Series([i / 100 for i in range(1, 100)])
    f1 = marks.map(lambda mark: 2 * ((own["score"] >= mark) & own["label"]).sum()
                   / ((own["score"] >= mark).sum() + own["label"].sum()))
    best = int(f1.to_numpy().argmax())
    threshold = bf.lab.Threshold(own)

    facts = {
        "headline": (f"{CANDIDATE} beats {BASELINE} overall" if new[METRIC] > old[METRIC]
                     else f"{CANDIDATE} falls short of {BASELINE}"),
        "cases": len(cases), "baseline": BASELINE, "candidate": CANDIDATE, "metric": METRIC,
        "new_metric": new[METRIC], "old_metric": old[METRIC], "new_pass": passed[CANDIDATE],
        "old_pass": passed[BASELINE],
        "slices": (f"But it does worse on {worst}: {drop:+.3f} {METRIC}" if drop < 0
                   else f"It does better in every category, least on {worst}"),
        "answers": f"{CANDIDATE} cites a source in {cite_rate[CANDIDATE]:.0%} of its answers, "
                   f"{BASELINE} in {cite_rate[BASELINE]:.0%}",
        "changed": changed[CANDIDATE],
        "mark": f"A pass mark of {marks[best]:.2f} agrees best with the judge",
        "f1": float(f1[best]),
    }
    return bf.Briefing(
        bf.Text("""
            ## {headline} {#auto}

            On {cases} test queries in English and French, {candidate}'s answers score {new_metric:.3f} in
            {metric} against {old_metric:.3f} for {baseline}, and the judge passes {new_pass:.0%} of them
            against {old_pass:.0%}. Each number below is {candidate}'s, against {baseline}'s.
        """, values=facts),
        kpis,
        bf.Text("""
            ## {slices} {#auto}

            Each row is a slice of the queries, and each dot a version's mean on it with its 95% interval.
            The rows start with the largest drop from {baseline}. Click a slice: the table keeps its
            queries.
        """, values=facts),
        slices,
        table,
        bf.Text("""
            ## {answers} {#auto}

            Every answer, side by side, with its scores, the sites it cites and the judge's reasons. The
            list starts with the largest gaps between the two. {changed:.0%} of {candidate}'s answers
            change from one run to the next: each case shows the latest run.
        """, values=facts),
        side_by_side,
        bf.Text("""
            ## {mark} {#auto}

            {candidate} gives each answer a score, its own guess that the judge will pass it. A pass mark
            turns scores into decisions: show the answer, or hand the question to a person. At this mark
            the score agrees with the judge with an F1 of {f1:.2f}; move the slider to see what each mark
            costs.
        """, values=facts),
        threshold,
    )


if __name__ == "__main__":
    bf.run(lambda: build(load()), out=HERE / "reports" / "index.html", name=TITLE, formatting=THEME)
