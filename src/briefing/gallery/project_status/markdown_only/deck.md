---
title: Checkout rebuild
subtitle: Status update
by: The checkout team
date: December 11, 2026
footer: Checkout rebuild · Internal
accent: #0f766e
output: deck
---

## 3 of 5 workstreams on track {#status}

**3 on track** · 1 at risk · 1 late

| Workstream | Owner | Status | Done | Next step |
|---|---|---|---|---|
| Payments API | Ana | On track | 80% | Load test on Dec 15 |
| Checkout pages | Ben | On track | 70% | Usability test with 8 users |
| Fraud rules | Chloé | At risk | 50% | Waiting for the vendor's test system |
| Data migration | Dev | Late | 30% | Second dry run after the schema fix |
| Analytics | Eli | On track | 60% | Dashboards for the pilot |

Source: The workstream leads' updates, December 11

## Next: the pilot, on January 12 {#milestones}

::: timeline
Sep 15: Kick-off
Oct 20: Design signed off
Nov 24: API complete
Jan 12: Pilot, 5% of traffic
Feb 16: Full rollout
now: 3.5
:::

Dates move only with the steering group's agreement.

## 3 risks to watch {#risks}

::: columns
**The vendor's test system is late**

**If it happens:** Fraud rules can't be tested before the pilot.

**Meanwhile:** Test them against last month's recorded traffic meanwhile.
+++
**The migration's dry run failed**

**If it happens:** A second failure moves the pilot by two weeks.

**Meanwhile:** Schema fix in review; dry run booked for Dec 18.
+++
**Holiday freeze, Dec 20 to Jan 4**

**If it happens:** No releases for two weeks.

**Meanwhile:** The pilot date already allows for it.
:::

## What we need {#asks}

- **A decision on the fraud vendor** by December 18: keep waiting, or test without them.
- **Two more testers** for the usability sessions, from customer support.
- **The steering group's agreement** to start the pilot on 5% of traffic.

::: closing
Questions?
Next update: December 18
checkout-team@example.com
:::
