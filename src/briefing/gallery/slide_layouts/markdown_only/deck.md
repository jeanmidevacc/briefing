---
title: Slide layouts
subtitle: Every layout of a deck, on the sales sample
by: Made with briefing
date: December 2026
footer: Slide layouts · briefing
source: Order lines, the sales sample of bf.datasets
accent: #4f46e5
output: deck
---

::: agenda
:::

# Core content {#content}

## Title + content: the default slide {#title-content}

- One title, one body: bullets, a paragraph or a picture.
- Three to five bullets at most.
- The title sits in the same place on every content slide.

## Two columns: words beside a chart {#two-columns}

::: columns
- **North** brought in the most: $7,134.
- **West** the least: $2,466.
- Every region grew against Q3 2025.
+++
```chart bar
label, value
West, 2465.8
East, 3561.55
South, 5914.65
North, 7134.3
```
:::

## Comparison: Q3 2025 against Q4 2025 {#comparison}

::: compare
### Q3 2025
**$10,159** of revenue

206 orders from 141 customers

$49.32 per order

### Q4 2025
**$19,076** of revenue

361 orders from 187 customers

$52.84 per order
:::

::: message
Revenue grew 88% in Q4 2025
Against Q3 2025, in every region
:::

# Data slides {#data}

## Big number: one headline metric {#big-number}

::: number
Revenue
$19,076 | +87.8%
:::

Against Q3 2025, from the order lines.

## KPI row: a snapshot of several metrics {#kpis}

::: kpis
Revenue       | $19,076 | +87.8%
Orders        | 361 | +75.2%
Average order | $52.84 | +7.2%
Customers     | 187 | +32.6%
:::

## Chart + takeaway: Q4 2025 was the year's strongest {#chart-takeaway}

```chart bar
label, value
Jan, 2963.15
Feb, 3613.1
Mar, 4148.4
Apr, 2533.1
May, 2752.35
Jun, 2769.05
Jul, 3801.7
Aug, 2911.7
Sep, 3445.85
Oct, 5031.6
Nov, 7444.95
Dec, 6599.75
highlight: Oct, Nov, Dec
```

::: takeaway What it shows
- Q4 2025 brought in 40% of the year's revenue.
- Its best month, November, was the year's best.
- The quieter months come before it.
:::

## Full-width chart: revenue, week by week {#full-width-chart}

```chart line
week, Each week, 4-week average
Jan 5, 646.5, 646.5
Jan 12, 770.8, 708.6
Jan 19, 258.0, 558.4
Jan 26, 503.9, 544.8
Feb 2, 1131.2, 666.0
Feb 9, 347.3, 560.1
Feb 16, 1733.1, 928.9
Feb 23, 906.2, 1029.4
Mar 2, 457.3, 861.0
Mar 9, 890.9, 996.9
Mar 16, 1181.0, 858.9
Mar 23, 525.0, 763.6
Mar 30, 1275.4, 968.1
Apr 6, 493.4, 868.7
Apr 13, 840.3, 783.5
Apr 20, 726.6, 833.9
Apr 27, 292.3, 588.1
May 4, 806.7, 666.5
May 11, 233.3, 514.7
May 18, 594.3, 481.7
May 25, 502.5, 534.2
Jun 1, 1008.4, 584.6
Jun 8, 683.7, 697.2
Jun 15, 617.5, 703.0
Jun 22, 623.2, 733.2
Jun 29, 618.3, 635.7
Jul 6, 932.3, 697.8
Jul 13, 886.4, 765.0
Jul 20, 662.8, 775.0
Jul 27, 952.5, 858.5
Aug 3, 596.2, 774.5
Aug 10, 178.8, 597.6
Aug 17, 671.3, 599.7
Aug 24, 1213.3, 664.9
Aug 31, 731.9, 698.8
Sep 7, 754.4, 842.7
Sep 14, 807.9, 876.9
Sep 21, 706.8, 750.2
Sep 28, 1070.8, 835.0
Oct 5, 1161.3, 936.7
Oct 12, 781.2, 930.0
Oct 19, 820.2, 958.4
Oct 26, 1461.8, 1056.1
Nov 2, 933.1, 999.1
Nov 9, 1611.9, 1206.8
Nov 16, 1548.9, 1388.9
Nov 23, 2034.0, 1532.0
Nov 30, 2230.1, 1856.2
Dec 7, 1072.8, 1721.5
Dec 14, 1516.4, 1713.3
Dec 21, 1969.9, 1697.3
Dec 28, 1398.0, 1489.3
Jan 4, 642.6, 1381.7
```

## Table: exact values to compare {#table}

| Product | Units | Revenue | Share |
|---|---|---|---|
| Headphones | 62 | $4,716 | 25% |
| Office chair | 26 | $3,665 | 19% |
| Webcam | 46 | $2,614 | 14% |
| Keyboard | 48 | $2,293 | 12% |
| USB hub | 67 | $1,550 | 8% |
| Desk lamp | 39 | $1,187 | 6% |
| Monitor stand | 30 | $1,131 | 6% |

# Process, time and open slides {#open}

## Process: how these numbers were made {#process}

::: steps
- Order lines
- Clean | tests and returns out
- Sum up | by month and region
- Present | this deck *
:::

## Timeline: what comes next {#timeline}

::: timeline
Jan: Q4 2025 close
Feb: Pricing test
Apr: South warehouse
Jun: Mid-year review
now: 1.5
:::

## Title only: an open canvas {#title-only}

<div style="display: grid; grid-template-columns: auto 1fr 1fr; gap: 8px; align-items: stretch">
  <span></span><b style="text-align: center">Low effort</b><b style="text-align: center">High effort</b>
  <b style="align-self: center">High impact</b>
  <div style="padding: 16px; border-radius: var(--bf-radius); background: var(--bf-accent); color: var(--bf-on-accent)">
    <b>Do first</b><br>Bundle discounts in the East</div>
  <div style="padding: 16px; border-radius: var(--bf-radius); border: 1px solid var(--bf-border)">
    <b>Plan</b><br>Open the South warehouse</div>
  <b style="align-self: center">Low impact</b>
  <div style="padding: 16px; border-radius: var(--bf-radius); border: 1px solid var(--bf-border)">
    <b>Fill in</b><br>Refresh product photos</div>
  <div style="padding: 16px; border-radius: var(--bf-radius); border: 1px dashed var(--bf-border);
              color: var(--bf-muted)">
    <b>Drop</b><br>A loyalty app</div>
</div>

::: closing
Questions?
Copy any slide: each is a few lines of Python
analytics@example.com
:::

# Appendix {#appendix}

## Definitions {#definitions}

- **Revenue:** units times the unit price, less the discount.
- **Orders:** distinct order numbers; an order has one or more lines.
- **Quarter:** by the date of the order.
