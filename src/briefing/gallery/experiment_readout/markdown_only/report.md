---
title: Experiment readout
source: The experiment sample of bf.datasets
accent: #0369a1
output: report
---

## Ship the new checkout, except on Android {#auto}

Over 28 days, from October 5, 2026 to November 1, 2026, 20,000 users saw the old checkout or the new
one, half each. The new one converted 11.4% of them and the old one 9.6%:
+1.8 points, with a 95% interval from +0.9 to +2.6. Each number below is
the new checkout's, against the old one's.

::: kpis
Conversion        | 11.4% | +1.8 pt
Revenue per user  | $5.52 | +16.9%
Load time, median | 783 ms | 0.0%
Refund rate       | 5.0% | 0.0 pt
:::

## The new checkout led from the first day {#auto}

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

## The new checkout loses on Android {#auto}

A change can win overall and lose for some users. Each segment is split as the test
was, so its two arms compare fairly.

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

| Segment | Users | Old checkout | New checkout | Lift | 95% interval |
|---|---|---|---|---|---|
| all users | 20,000 | 9.6% | 11.4% | +1.8 pt | +0.9 to +2.6 |
| web | 8,987 | 9.3% | 12.8% | +3.5 pt | +2.2 to +4.8 |
| iOS | 6,034 | 11.1% | 14.6% | +3.5 pt | +1.8 to +5.2 |
| Android | 4,979 | 8.4% | 4.9% | -3.5 pt | -4.9 to -2.1 |
| new users | 7,047 | 8.3% | 10.1% | +1.8 pt | +0.5 to +3.2 |
| returning users | 12,953 | 10.3% | 12.1% | +1.8 pt | +0.7 to +2.9 |

## The guardrails held {#auto}

The new checkout shouldn't load slower or bring more refunds.

| Guardrail | Old checkout | New checkout | Change | 95% interval | Verdict |
|---|---|---|---|---|---|
| Load time | 842 ms | 842 ms | -0 ms | -10 ms to +10 ms | held |
| Refund rate | 5.0% | 5.0% | +0.0 pt | -1.9 pt to +1.9 pt | held |

## How to read this {#auto}

Users were split at random, so the two arms differ only by the checkout they saw. Each
interval is the normal approximation of a 95% confidence interval: an interval that
excludes 0 is a difference the test can tell from noise.
