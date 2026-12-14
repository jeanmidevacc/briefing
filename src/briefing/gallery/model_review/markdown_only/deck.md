---
title: Is v2 ready to replace v1?
subtitle: Model review
by: The library assistant team
date: December 2026
footer: Library assistant · Internal
source: 240 test queries, the evals sample of bf.datasets
accent: #7c3aed
output: deck
---

## v2 beats v1 overall {#scores}

On 240 test queries, each number is v2's, against v1's.

::: kpis
ndcg@10             | 0.625 | +13.5%
Passed by the judge | 66% | +6.7 pt
Mean grade, of 3    | 1.93 | +0.18
Cites a source      | 86% | +70.0 pt
:::

## But it does worse on children's books {#slices}

-0.057 ndcg@10 on average. Each row is a category of the queries, its mean ndcg@10.

| Category | Queries | v1 | v2 | Change |
|---|---:|---:|---:|---:|
| children's books | 57 | 0.504 | 0.447 | -0.057 |
| history | 49 | 0.601 | 0.692 | +0.091 |
| cooking | 43 | 0.582 | 0.686 | +0.103 |
| fiction | 51 | 0.524 | 0.657 | +0.133 |
| science | 40 | 0.555 | 0.689 | +0.135 |

## v2 cites a source in 86% of its answers {#answers}

The query where the two versions differ most: "Any ideas for a book on evolution with lots of
illustrations, without equations?"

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

::: message
Ship v2, and fix children's books next
240 test queries, in English and French
:::

::: closing
Questions?
Every answer is in the full evaluation report
assistant-team@example.com
:::
