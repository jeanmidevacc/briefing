"""Model release note: what changed from the version in use, as an email.

    pip install briefing matplotlib
    python build_email.py --open         # writes reports/index.html and .eml, opens the first

Everything is in this file: it loads the data, works out the numbers, and writes the
words and the blocks. To use your own data, change load().
"""
from pathlib import Path

import numpy as np
from matplotlib.axes import Axes
from matplotlib.figure import Figure

import briefing as bf

HERE = Path(__file__).parent
TITLE = "Model release note"
THEME = bf.Formatting.from_accent("#7c3aed")
FOOTER = "Library assistant team"
#: The evaluation report: the email's "Open the full report" button.
LINK = "https://example.com/assistant/evaluation.html"
#: The version in use, and the one that replaces it, as the data names them.
BASELINE, CANDIDATE = "v1", "v2"
#: The score that ranks the versions, and the judge's grade that passes an answer.
METRIC, PASS_GRADE = "ndcg@10", 2


def load() -> bf.datasets.Tables:
    """The data: the test queries, and each version's scores and sources.

    build() needs three tables: cases (case, category), scores (case, model, metric, value:
    the metric and the judge's "grade") and sources (case, model, run). This is the evals
    sample, a library assistant's 240 test queries: replace it with your evaluation's results.
    """
    return bf.datasets.load("evals")


def small_chart() -> tuple[Figure, Axes]:
    """A chart the width of an email, in the theme's colours: no box, a light grid."""
    figure = Figure(figsize=(6.4, 2.4), facecolor=THEME.bg_color)
    ax = figure.subplots()
    ax.set_facecolor(THEME.bg_color)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(THEME.border_color)
    ax.tick_params(colors=THEME.muted_color, labelsize=8, length=0)
    ax.grid(axis="y", color=THEME.border_color, linewidth=0.6)
    ax.set_axisbelow(True)
    return figure, ax


def build(data: bf.datasets.Tables) -> bf.email.Digest:
    """The email: its numbers, its blocks, and the words around them."""
    cases, scores, sources = data["cases"], data["scores"], data["sources"]
    by_model = scores.pivot_table(index="model", columns="metric", values="value")
    grades = scores[scores["metric"] == "grade"]
    passed = (grades["value"] >= PASS_GRADE).groupby(grades["model"]).mean()
    cited = sources[sources["run"] == 1].groupby("model")["case"].nunique() / len(cases)
    old, new = by_model.loc[BASELINE], by_model.loc[CANDIDATE]

    kpis = bf.Group(
        bf.BigNumber(METRIC, new[METRIC], prev_value=old[METRIC], format="{:.3f}"),
        bf.BigNumber("Passed by the judge", passed[CANDIDATE], prev_value=passed[BASELINE], format="{:.0%}",
                     change_as="points"),
        bf.BigNumber("Cites a source", cited[CANDIDATE], prev_value=cited[BASELINE], format="{:.0%}",
                     change_as="points"),
        columns=3,
    )

    # The metric in each category, for both versions.
    metric = scores[scores["metric"] == METRIC].merge(cases[["case", "category"]], on="case")
    by_category = metric.pivot_table(index="category", columns="model", values="value")
    by_category = by_category.sort_values(CANDIDATE)
    gaps = (by_category[CANDIDATE] - by_category[BASELINE]).sort_values()
    figure, ax = small_chart()
    y = np.arange(len(by_category))
    ax.barh(y - 0.2, by_category[BASELINE], height=0.4, color=THEME.muted_color, label=BASELINE)
    ax.barh(y + 0.2, by_category[CANDIDATE], height=0.4, color=THEME.accent_color, label=CANDIDATE)
    ax.set_yticks(y, by_category.index)
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", color=THEME.border_color, linewidth=0.6)
    ax.legend(frameon=False, fontsize=8, loc="lower left", bbox_to_anchor=(0, 1), ncols=2)
    chart = bf.Plot(figure, caption=f"{METRIC} in each category of the test queries, for both versions.")

    worst, drop = str(gaps.index[0]), float(gaps.iloc[0])
    facts = {
        "candidate": CANDIDATE, "baseline": BASELINE, "cases": len(cases), "metric": METRIC,
        "new_metric": new[METRIC], "old_metric": old[METRIC],
        "best": str(gaps.index[-1]), "gain": float(gaps.iloc[-1]),
        "worst_line": (f"It does worse on {worst}, by {abs(drop):.3f}: the next version works on it" if drop < 0
                       else f"It does better in every category, least on {worst}"),
    }
    return bf.email.Digest(
        bf.Text("""
            ## {candidate} replaces {baseline} today

            On {cases} test queries, {candidate}'s answers score {new_metric:.3f} in {metric}, against
            {old_metric:.3f} for {baseline}. Each number below is {candidate}'s, against {baseline}'s.
        """, values=facts),
        kpis,
        bf.Text("## Where it does better, and worse"),
        chart,
        bf.Text("It gains most on {best}, by {gain:.3f}. {worst_line}.", values=facts),
        link=LINK, footer=FOOTER,
    )


if __name__ == "__main__":
    bf.run(lambda: build(load()), out=HERE / "reports" / "index.html", name=TITLE, formatting=THEME)
