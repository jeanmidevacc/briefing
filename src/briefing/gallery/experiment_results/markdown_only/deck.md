---
title: Does the new checkout sell more?
subtitle: A/B test results
by: Growth analytics
date: November 1, 2026
footer: Growth analytics · Internal
source: The experiment sample of bf.datasets
accent: #0369a1
output: deck
---

## Did the new checkout convert more users? {#question}

From October 5, 2026 to November 1, 2026, 20,000 users saw the old checkout or the new one, half each, at random.

::: steps
- Split users at random
- Measure | conversion
- Check | load time and refunds
- Decide *
:::

## The new checkout converts more {#result}

::: number
Conversion with the new checkout
11.4% | +1.8 pt
:::

+1.8 points, with a 95% interval from +0.9 to +2.6.

## It led from the first day {#over-time}

```chart line
day, Old checkout, New checkout
Oct 5, 9.2%, 12.6%
Oct 6, 9.9%, 12.6%
Oct 7, 10.1%, 12.4%
Oct 8, 10.5%, 12.2%
Oct 9, 10.5%, 11.8%
Oct 10, 9.8%, 11.6%
Oct 11, 9.6%, 11.3%
Oct 12, 9.1%, 11.4%
Oct 13, 9.4%, 11.4%
Oct 14, 9.6%, 11.4%
Oct 15, 9.7%, 11.5%
Oct 16, 9.6%, 11.3%
Oct 17, 9.7%, 11.4%
Oct 18, 9.7%, 11.2%
Oct 19, 9.8%, 11.3%
Oct 20, 10.0%, 11.1%
Oct 21, 10.0%, 11.1%
Oct 22, 10.0%, 11.0%
Oct 23, 9.9%, 11.1%
Oct 24, 9.8%, 11.2%
Oct 25, 9.9%, 11.2%
Oct 26, 9.8%, 11.2%
Oct 27, 9.8%, 11.1%
Oct 28, 9.8%, 11.1%
Oct 29, 9.7%, 11.3%
Oct 30, 9.7%, 11.4%
Oct 31, 9.7%, 11.4%
Nov 1, 9.6%, 11.4%
```

## But it loses on Android {#segments}

```chart bar
segment, lift (points)
all users, 1.8
web, 3.5
iOS, 3.5
Android, -3.5
new users, 1.8
returning users, 1.8
highlight: Android
```

## The guardrails held {#guardrails}

| Guardrail | Old checkout | New checkout | Change | Verdict |
|---|---|---|---|---|
| Load time | 842 ms | 842 ms | -0 ms | Held |
| Refund rate | 5.0% | 5.0% | +0.0 pt | Held |

::: message
Ship the new checkout, except on Android
28 days, 20,000 users, October 5, 2026 to November 1, 2026
:::

::: closing
Questions?
The full readout has every number
growth-analytics@example.com
:::
