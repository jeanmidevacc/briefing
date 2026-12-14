---
title: Dataset card
source: Customers, the train_test sample of bf.datasets
accent: #b45309
output: report
---

## 2,000 customers, of whom 11% churned {#auto}

Train holds 1,600 customers to learn from, and test 400 to check what was learned.
Each row is a customer, named by customer_id, in 8 columns; churned is what a model would
predict.

::: kpis
Customers in train | 1,600 |
Customers in test  | 400 |
Columns            | 8 |
Churned, in train  | 11.1% |
:::

## Every column is complete but income_k {#auto}

| Column | Type | Meaning | Values | Missing |
|---|---|---|---|---|
| customer_id | whole number | The customer's number, unique across train and test. | 1 to 2,000 | none |
| age | whole number | Age in years. | 18 to 71 | none |
| income_k | number | Yearly income, in thousands. Missing when the customer didn't say. | 17.8 to 193.6 | 3.5% |
| tenure_months | whole number | Months since the customer signed up. | 0 to 60 | none |
| plan | category | The plan the customer pays for. | basic, pro, enterprise and trial | none |
| region | category | Where the customer lives. | North, South, East and West | none |
| monthly_spend | number | What the customer spent last month, in dollars. | 0 to 238.7 | none |
| churned | yes or no | Whether the customer left the month after: what a model would predict. | 11% yes | none |

## monthly_spend is the most skewed column {#auto}

Its median is 22.45, but it reaches 238.7: a model may need it on a log
scale. Each numeric column of the training set:

| Column | Lowest | Median | Highest | Missing |
|---|---:|---:|---:|---:|
| age | 18 | 37 | 71 | 0.0% |
| income_k | 18.7 | 58 | 193.6 | 1.9% |
| tenure_months | 0 | 29 | 60 | 0.0% |
| monthly_spend | 15.22 | 22.45 | 238.7 | 0.0% |

## The test set has a plan that train never saw: trial {#auto}

The plans' shares of each set: test holds trial customers, and fewer on the basic plan.

```chart bar
plan, train, test
basic, 52.9%, 35.5%
pro, 34.1%, 41.5%
enterprise, 13.0%, 17.2%
trial, 0%, 5.8%
```

## Churn is highest on the basic plan: 13% of its customers {#auto}

The share of each plan's training customers who left the month after:

```chart bar
plan, churned
basic, 13.0%
pro, 8.8%
enterprise, 9.1%
highlight: basic
```
