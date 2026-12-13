"""Dataset card: what a dataset holds, how complete it is, and how its test set differs.

    pip install briefing
    python build_report.py --open        # writes reports/index.html and opens it

Everything is in this file: it loads the data, works out the numbers, and writes the
words and the blocks. To use your own data, change load() and GLOSSARY.
"""
from pathlib import Path

import pandas as pd

import briefing as bf

HERE = Path(__file__).parent
TITLE = "Dataset card"
THEME = bf.Formatting.from_accent("#b45309")
#: The column that names a row, and the one a model would predict.
ID, TARGET = "customer_id", "churned"
#: What each column means. Write one line per column of your own data.
GLOSSARY = {
    "customer_id": "The customer's number, unique across train and test.",
    "age": "Age in years.",
    "income_k": "Yearly income, in thousands. Missing when the customer didn't say.",
    "tenure_months": "Months since the customer signed up.",
    "plan": "The plan the customer pays for.",
    "region": "Where the customer lives.",
    "monthly_spend": "What the customer spent last month, in dollars.",
    "churned": "Whether the customer left the month after: what a model would predict.",
}


def load() -> bf.datasets.Tables:
    """The data: a train set and a test set, one row per customer, with the same columns.

    build() needs the two tables, train and test, and the names ID and TARGET above. This is
    the train_test sample, 1,600 customers to train on and 400 to test: replace it with your
    own split, from files or a database query.
    """
    return bf.datasets.load("train_test")


def listed(names: list[str]) -> str:
    """Names as a sentence lists them: "age, plan and region"."""
    return names[0] if len(names) == 1 else f"{', '.join(names[:-1])} and {names[-1]}"


def kind(column: pd.Series) -> str:
    """A column's type, in words."""
    if pd.api.types.is_bool_dtype(column):
        return "yes or no"
    if pd.api.types.is_integer_dtype(column):
        return "whole number"
    if pd.api.types.is_numeric_dtype(column):
        return "number"
    if pd.api.types.is_datetime64_any_dtype(column):
        return "date"
    return "category"


def values(column: pd.Series) -> str:
    """What a column holds, in a few words: its range, or its most common values."""
    present = column.dropna()
    if pd.api.types.is_bool_dtype(column):
        return f"{present.mean():.0%} yes"
    if pd.api.types.is_numeric_dtype(column) or pd.api.types.is_datetime64_any_dtype(column):
        return f"{present.min():,.4g} to {present.max():,.4g}"
    common = present.astype(str).value_counts().index.tolist()
    return listed(common) if len(common) <= 5 else f"{', '.join(common[:5])} and {len(common) - 5} more"


def build(data: bf.datasets.Tables) -> bf.Briefing:
    """The report: its numbers, its blocks, and the words around them."""
    train, test = data["train"], data["test"]
    both = pd.concat([train, test], ignore_index=True)
    columns = [c for c in train.columns if c != ID]

    kpis = bf.Group(
        bf.BigNumber("Customers in train", len(train), format="{:,}"),
        bf.BigNumber("Customers in test", len(test), format="{:,}"),
        bf.BigNumber("Columns", len(train.columns), format="{:,}"),
        bf.BigNumber("Churned, in train", train[TARGET].mean(), format="{:.1%}"),
        columns=4,
    )

    # What each column holds, and how much of it is missing.
    missing = both.isna().mean()
    glossary = bf.Table(pd.DataFrame({
        "Column": train.columns,
        "Type": [kind(train[c]) for c in train.columns],
        "Meaning": [GLOSSARY.get(c, "—") for c in train.columns],
        "Values": [values(both[c]) for c in train.columns],
        "Missing": [f"{missing[c]:.1%}" if missing[c] else "none" for c in train.columns],
    }), caption="Each column of train and test, which share the same columns.")
    gappy = [c for c in train.columns if missing[c] > 0]

    # The training set, column by column; the most skewed number is worth a look.
    numbers = train[columns].select_dtypes("number").drop(columns=TARGET, errors="ignore")
    skewed = str(numbers.skew().abs().idxmax())
    profile = bf.lab.DataProfile(train[columns])

    # Train against test: a value the model never saw in training matters most.
    unseen = {c: sorted(set(test[c].dropna().astype(str)) - set(train[c].dropna().astype(str)))
              for c in columns if kind(train[c]) == "category"}
    unseen = {c: found for c, found in unseen.items() if found}
    if unseen:
        column, found = next(iter(unseen.items()))
        drift = f"The test set has a {column} that train never saw: {listed(found)}"
    else:
        moved = (numbers.median() - test[numbers.columns].median()).abs() / numbers.median().abs()
        column = str(moved.idxmax())
        drift = (f"{column} moved the most: its median went from {train[column].median():,.4g} "
                 f"to {test[column].median():,.4g}")
    compare = bf.lab.DataCompare({"train": train, "test": test}, columns=columns, sort="distance")

    # Who churned: every training customer as a dot, by age and income, one panel per plan.
    churn = train.groupby("plan")[TARGET].mean().sort_values(ascending=False)
    left = bf.Scale([bf.color.mix(THEME.muted_color, THEME.bg_color, 0.4), THEME.accent_color],
                    domain=["False", "True"])  # those who left stand out
    dive = bf.lab.DataDive(train, x="age", y="income_k", color=TARGET, facet_col="plan", colors=left)

    facts = {
        "customers": len(both), "churn": both[TARGET].mean(), "train": len(train), "test": len(test),
        "columns": len(train.columns), "id": ID, "target": TARGET,
        "complete": f"Every column is complete but {listed(gappy)}" if gappy else "Every column is complete",
        "skewed": skewed, "median": train[skewed].median(), "top": train[skewed].max(),
        "drift": drift,
        "plan": str(churn.index[0]), "plan_churn": float(churn.iloc[0]),
    }
    return bf.Briefing(
        bf.Text("""
            ## {customers:,} customers, of whom {churn:.0%} churned {#auto}

            Train holds {train:,} customers to learn from, and test {test:,} to check what was learned.
            Each row is a customer, named by {id}, in {columns} columns; {target} is what a model would
            predict.
        """, values=facts),
        kpis,
        bf.Text("## {complete} {#auto}", values=facts),
        glossary,
        bf.Text("""
            ## {skewed} is the most skewed column {#auto}

            Its median is {median:,.4g}, but it reaches {top:,.4g}: a model may need it on a log
            scale. Each column of the training set below shows its distribution, its missing values
            and its most common values.
        """, values=facts),
        profile,
        bf.Text("""
            ## {drift} {#auto}

            Each row is a column, with train and test in their own colours. A badge marks a column
            whose test values have drifted from train's: a Jensen–Shannon distance above 0.1.
        """, values=facts),
        compare,
        bf.Text("""
            ## Churn is highest on the {plan} plan: {plan_churn:.0%} of its customers {#auto}

            Every training customer is a dot, by age and income, with one panel per plan; those who left
            are in colour. Click a dot to see its whole row, or use the menus to show other columns.
        """, values=facts),
        dive,
    )


if __name__ == "__main__":
    bf.run(lambda: build(load()), out=HERE / "reports" / "index.html", name=TITLE, formatting=THEME)
