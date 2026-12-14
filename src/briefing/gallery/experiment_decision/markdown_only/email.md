---
title: Experiment decision
footer: Growth analytics
link: https://example.com/experiments/new-checkout.html
source: The experiment sample of bf.datasets
accent: #0369a1
output: email
---

## The new checkout: the test is over

::: message
Decision: ship the new checkout, except on Android.
:::

28 days, 20,000 users, half on each checkout, at random.

::: number
Conversion with the new checkout
11.4% | +1.8 pt
:::

+1.8 points, with a 95% interval from +0.9 to +2.6.

## The guardrails held

| Guardrail | Old checkout | New checkout | Verdict |
|---|---|---|---|
| Load time | 842 ms | 842 ms | Held |
| Refund rate | 5.0% | 5.0% | Held |
