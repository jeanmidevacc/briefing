## {decision} {#auto}

Over {days} days, from {start} to {end}, {users:,} users saw the old checkout or the new
one, half each. The new one converted {new_rate:.1%} of them and the old one {old_rate:.1%}:
{lift:+.1f} points, with a 95% interval from {low:+.1f} to {high:+.1f}. Each number below is
the new checkout's, against the old one's.

::: block kpis
Conversion, revenue per user, load time and refunds: the new checkout against the old.
:::

## {timeline} {#auto}

::: block timeline
Conversion so far, day by day, for each checkout.
:::

## {segments} {#auto}

A change can win overall and lose for some users. Each segment is split as the test
was, so its two arms compare fairly.

::: block by_segment
The lift in each segment, with its interval.
:::

::: block segment_table
Conversion in each segment, for each checkout.
:::

## {guardrails} {#auto}

The new checkout shouldn't load slower or bring more refunds.

::: block guard_table
Each guardrail, its change and its verdict.
:::

## How to read this {#auto}

Users were split at random, so the two arms differ only by the checkout they saw. Each
interval is the normal approximation of a 95% confidence interval: an interval that
excludes 0 is a difference the test can tell from noise.
