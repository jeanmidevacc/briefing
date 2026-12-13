## {customers:,} customers, of whom {churn:.0%} churned {#auto}

Train holds {train:,} customers to learn from, and test {test:,} to check what was learned.
Each row is a customer, named by {id}, in {columns} columns; {target} is what a model would
predict.

::: block kpis
The size of each set, the number of columns and the churn rate.
:::

## {complete} {#auto}

::: block glossary
What each column means, holds and misses.
:::

## {skewed} is the most skewed column {#auto}

Its median is {median:,.4g}, but it reaches {top:,.4g}: a model may need it on a log
scale. Each column of the training set below shows its distribution, its missing values
and its most common values.

::: block profile
The training set, column by column.
:::

## {drift} {#auto}

Each row is a column, with train and test in their own colours. A badge marks a column
whose test values have drifted from train's: a Jensen–Shannon distance above 0.1.

::: block compare
Train against test, column by column.
:::

## Churn is highest on the {plan} plan: {plan_churn:.0%} of its customers {#auto}

Every training customer is a dot, by age and income, with one panel per plan; those who left
are in colour. Click a dot to see its whole row, or use the menus to show other columns.

::: block dive
Every training customer, to explore.
:::
