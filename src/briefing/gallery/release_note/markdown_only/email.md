---
title: Model release note
footer: Library assistant team
link: https://example.com/assistant/evaluation.html
source: 240 test queries, the evals sample of bf.datasets
accent: #7c3aed
output: email
---

## v2 replaces v1 today

On 240 test queries, v2's answers score 0.625 in ndcg@10, against
0.551 for v1. Each number below is v2's, against v1's.

::: kpis
ndcg@10             | 0.625 | +13.5%
Passed by the judge | 66% | +6.7 pt
Cites a source      | 86% | +70.0 pt
:::

## Where it does better, and worse

```chart bar
category, v1, v2
children's books, 0.504, 0.447
fiction, 0.524, 0.657
cooking, 0.582, 0.686
science, 0.555, 0.689
history, 0.601, 0.692
```

It gains most on science, by 0.135. It does worse on children's books, by 0.057: the next version works on it.
