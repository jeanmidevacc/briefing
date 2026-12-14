---
title: Pipeline alert
footer: Data platform
link: https://example.com/pipeline/report.html
source: Daily pipeline runs, the collection_log sample of bf.datasets
accent: #b45309
output: email
---

## 1 failed run in the last 30 days

::: message
Recovered: the last failure was on October 26, 15:58; every run since has worked.
:::

::: kpis
Failed runs, 30 days | 1 |
Rows, last run       | 1,379 | +14.0%
Last run took        | 59 s |
:::

## Rows per run

32 runs in the last 30 days; a run usually collects 1,210 rows.

```chart bar
run, rows
Oct 21 02:46, 1104
Oct 22 02:57, 1382
Oct 23 02:36, 774
Oct 25 03:42, 1210
Oct 26 03:51, 1572
Oct 26 15:58, 0
Oct 27 01:32, 1357
Oct 28 01:34, 1472
Oct 29 02:40, 1720
Oct 30 02:59, 1245
Oct 31 03:27, 1569
Nov 1 03:50, 1181
Nov 2 03:16, 1036
Nov 3 01:46, 1294
Nov 3 13:06, 1018
Nov 4 01:53, 1028
Nov 4 16:20, 1018
Nov 5 03:37, 511
Nov 6 02:08, 1232
Nov 7 03:21, 821
Nov 8 01:05, 1168
Nov 9 02:31, 1635
Nov 10 01:59, 1044
Nov 11 01:13, 1037
Nov 13 03:16, 1609
Nov 15 03:46, 1364
Nov 15 14:11, 1493
Nov 16 02:10, 1093
Nov 17 03:12, 1424
Nov 18 02:34, 994
Nov 19 03:30, 997
Nov 20 01:32, 1379
```

## The failed runs

| Run | Rows | Took |
|---|---|---|
| October 26, 15:58 | 0 | 6 s |
