---
title: Model evaluation
source: 240 test queries, the evals sample of bf.datasets
accent: #7c3aed
output: report
---

## v2 beats v1 overall {#auto}

On 240 test queries in English and French, v2's answers score 0.625 in
ndcg@10 against 0.551 for v1, and the judge passes 66% of them
against 59%. Each number below is v2's, against v1's.

::: kpis
ndcg@10             | 0.625 | +13.5%
Passed by the judge | 66% | +6.7 pt
Mean grade, of 3    | 1.93 | +0.18
Cites a source      | 86% | +70.0 pt
:::

## But it does worse on children's books: -0.057 ndcg@10 {#auto}

Each row is a category of the queries and its mean ndcg@10, the largest drop from v1 first.

| Category | Queries | v1 | v2 | Change |
|---|---:|---:|---:|---:|
| children's books | 57 | 0.504 | 0.447 | -0.057 |
| history | 49 | 0.601 | 0.692 | +0.091 |
| cooking | 43 | 0.582 | 0.686 | +0.103 |
| fiction | 51 | 0.524 | 0.657 | +0.133 |
| science | 40 | 0.555 | 0.689 | +0.135 |

## v2 cites a source in 86% of its answers, v1 in 16% {#auto}

28% of v2's answers change from one run to the next. The query where the two versions
differ most: "Any ideas for a book on evolution with lots of illustrations, without equations?"

::: compare
### v1
**Last Letter** is a good fit if you want a book on evolution.

- Hidden Signal
- Wild Frontier

### v2
**Cold Harbor** is a good fit if you want a book on evolution.

- Golden Summer
- Bright Signal
:::

## A pass mark of 0.38 agrees best with the judge {#auto}

v2 gives each answer a score, its own guess that the judge will pass it. A pass mark
turns scores into decisions: show the answer, or hand the question to a person.

::: number
Pass mark
0.38
At this mark, the score agrees with the judge with an F1 of 0.83.
:::
