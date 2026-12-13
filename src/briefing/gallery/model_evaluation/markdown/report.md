## {headline} {#auto}

On {cases} test queries in English and French, {candidate}'s answers score {new_metric:.3f} in
{metric} against {old_metric:.3f} for {baseline}, and the judge passes {new_pass:.0%} of them
against {old_pass:.0%}. Each number below is {candidate}'s, against {baseline}'s.

::: block kpis
The metric, the judge's pass rate and mean grade, and how often an answer cites a source.
:::

## {slices} {#auto}

Each row is a slice of the queries, and each dot a version's mean on it with its 95% interval.
The rows start with the largest drop from {baseline}. Click a slice: the table keeps its
queries.

::: block slices
Every slice of the queries, each version's mean on it.
:::

::: block table
The test queries, which a slice selects.
:::

## {answers} {#auto}

Every answer, side by side, with its scores, the sites it cites and the judge's reasons. The
list starts with the largest gaps between the two. {changed:.0%} of {candidate}'s answers
change from one run to the next: each case shows the latest run.

::: block side_by_side
The two versions' answers, case by case.
:::

## {mark} {#auto}

{candidate} gives each answer a score, its own guess that the judge will pass it. A pass mark
turns scores into decisions: show the answer, or hand the question to a person. At this mark
the score agrees with the judge with an F1 of {f1:.2f}; move the slider to see what each mark
costs.

::: block threshold
What each pass mark costs.
:::
