---
title: Pipeline health
source: Daily pipeline runs, the collection_log sample of bf.datasets
accent: #4f46e5
output: report
---

## 25 days without a failure {#auto}

The last run, on November 20, 2026, loaded 1,379 rows in 59 seconds. Over
120 days, 124 runs loaded 142,220 rows.

::: kpis
Runs               | 31 | -2
Failure rate       | 3.2% | +0.2 pt (lower is better)
Rows per run       | 1,221 | +7.4%
Days without a run | 3 | +3 (lower is better)
:::

## 7 of 120 days had no run {#auto}

The days the pipeline didn't run, oldest first:

| Day without a run |
|---|
| Mon 27 Jul 2026 |
| Tue 04 Aug 2026 |
| Thu 06 Aug 2026 |
| Thu 13 Aug 2026 |
| Sat 24 Oct 2026 |
| Thu 12 Nov 2026 |
| Sat 14 Nov 2026 |

## 3 of 124 runs failed {#auto}

```chart bar
week, Succeeded, Failed
Jul 20, 3, 0
Jul 27, 6, 0
Aug 3, 5, 0
Aug 10, 6, 0
Aug 17, 9, 0
Aug 24, 7, 1
Aug 31, 8, 0
Sep 7, 7, 0
Sep 14, 7, 0
Sep 21, 7, 0
Sep 28, 7, 0
Oct 5, 8, 1
Oct 12, 7, 0
Oct 19, 7, 0
Oct 26, 7, 1
Nov 2, 9, 0
Nov 9, 6, 0
Nov 16, 5, 0
```

Every failed run, newest first; a failed run loads no rows.

| Started | Seconds |
|---|---:|
| Mon 26 Oct 2026, 15:58 | 6 |
| Thu 08 Oct 2026, 16:08 | 10 |
| Sat 29 Aug 2026, 03:11 | 11 |

## The last 20 runs {#auto}

| Started | Status | Rows | Seconds |
|---|---|---:|---:|
| Fri 20 Nov 2026, 01:32 | ok | 1,379 | 59 |
| Thu 19 Nov 2026, 03:30 | ok | 997 | 60 |
| Wed 18 Nov 2026, 02:34 | ok | 994 | 46 |
| Tue 17 Nov 2026, 03:12 | ok | 1,424 | 68 |
| Mon 16 Nov 2026, 02:10 | ok | 1,093 | 64 |
| Sun 15 Nov 2026, 14:11 | ok | 1,493 | 64 |
| Sun 15 Nov 2026, 03:46 | ok | 1,364 | 64 |
| Fri 13 Nov 2026, 03:16 | ok | 1,609 | 74 |
| Wed 11 Nov 2026, 01:13 | ok | 1,037 | 53 |
| Tue 10 Nov 2026, 01:59 | ok | 1,044 | 63 |
| Mon 09 Nov 2026, 02:31 | ok | 1,635 | 68 |
| Sun 08 Nov 2026, 01:05 | ok | 1,168 | 50 |
| Sat 07 Nov 2026, 03:21 | ok | 821 | 46 |
| Fri 06 Nov 2026, 02:08 | ok | 1,232 | 55 |
| Thu 05 Nov 2026, 03:37 | ok | 511 | 42 |
| Wed 04 Nov 2026, 16:20 | ok | 1,018 | 53 |
| Wed 04 Nov 2026, 01:53 | ok | 1,028 | 57 |
| Tue 03 Nov 2026, 13:06 | ok | 1,018 | 59 |
| Tue 03 Nov 2026, 01:46 | ok | 1,294 | 61 |
| Mon 02 Nov 2026, 03:16 | ok | 1,036 | 57 |
