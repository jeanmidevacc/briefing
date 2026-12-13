"""bf.datasets: sample data generated from a seed, the same everywhere (#46)."""
from __future__ import annotations

import base64
import hashlib
import sys
import typing as t

import pandas as pd
import pytest

import briefing as bf
from tests.contract import RULES, check_user_text_escaped, parse_report

#: sha256 (first 16 hex digits) of each table as CSV, at its default size and seed 0. A change here
#: means the same name, size and seed no longer give the same rows: users' examples would change.
CHECKSUMS = {
    ("collection_log", "collection_log"): "6710ad8cf4dab10a",
    ("corpus", "corpus"): "d0b0f87a04e214c0",
    ("embeddings", "embeddings"): "83a1d2e6c9be1ef1",
    ("evals", "cases"): "1251589cc8e5e9ed",
    ("evals", "scores"): "b1c3c5e9528cb30d",
    ("evals", "predictions"): "d38789d6bd3747c3",
    ("evals", "responses"): "f7d7cc244692fd69",
    ("evals", "sources"): "d53065f4d297ace4",
    ("experiment", "experiment"): "b18925e002f194f7",
    ("recsys", "history"): "95f75bd5f3835abc",
    ("recsys", "recs"): "392c8fc20b66d236",
    ("recsys", "catalog"): "ff9cefafb1fd04d4",
    ("sales", "sales"): "52727edc9d6ccd2a",
    ("train_test", "train"): "7ac0cb5e5c4f61ec",
    ("train_test", "test"): "32af0c98ef052f88",
}


def _tables(name: str, **kwargs: t.Any) -> dict[str, t.Any]:
    data = bf.datasets.load(name, **kwargs)
    return dict(data) if isinstance(data, bf.datasets.Tables) else {name: data}


def _digest(frame: pd.DataFrame) -> str:
    return hashlib.sha256(frame.to_csv(index=False).encode()).hexdigest()[:16]


def test_names() -> None:
    assert bf.datasets.names() == ["collection_log", "corpus", "embeddings", "evals", "experiment", "recsys", "sales",
                                   "train_test"]
    assert {name for name, _ in CHECKSUMS} == set(bf.datasets.names())


@pytest.mark.parametrize("name", bf.datasets.names())
def test_the_same_name_size_and_seed_give_the_same_rows(name: str) -> None:
    tables = _tables(name)
    assert {(name, table) for table in tables} == {key for key in CHECKSUMS if key[0] == name}
    for table, frame in tables.items():
        assert _digest(frame) == CHECKSUMS[name, table], f"{name}.{table} changed"
    other = _tables(name, seed=1)
    assert any(_digest(frame) != _digest(other[table]) for table, frame in tables.items())


def _as_pandas(frame: t.Any) -> pd.DataFrame:
    df: pd.DataFrame = frame if isinstance(frame, pd.DataFrame) else frame.to_pandas()
    for column in df.columns:  # arrow hands list cells back as numpy arrays
        if df[column].map(lambda v: hasattr(v, "tolist") and not isinstance(v, str)).any():
            df[column] = df[column].map(lambda v: list(v.tolist()))
    return df


@pytest.mark.parametrize("engine", ["polars", "pyarrow"])
@pytest.mark.parametrize("name", bf.datasets.names())
def test_every_engine_gets_the_same_data(name: str, engine: str) -> None:
    pytest.importorskip(engine)
    expected = _tables(name, n=None)
    for table, frame in _tables(name, engine=engine).items():
        assert type(frame).__module__.split(".")[0] == engine
        got = _as_pandas(frame)
        pd.testing.assert_frame_equal(got, _as_pandas(expected[table]), check_dtype=False)


def test_missing_values_are_nulls_in_polars_and_pyarrow() -> None:
    pl = pytest.importorskip("polars")
    test = bf.datasets.load("train_test").test
    missing = int(test["income_k"].isna().sum())
    assert missing > 0
    polars_test = bf.datasets.load("train_test", engine="polars").test
    assert isinstance(polars_test, pl.DataFrame)
    assert polars_test["income_k"].null_count() == missing and polars_test["income_k"].is_nan().sum() == 0
    assert bf.datasets.load("train_test", engine="pyarrow").test["income_k"].null_count == missing


def test_n_sets_the_size() -> None:
    assert len(bf.datasets.load("sales", n=50)) == 50
    assert len(bf.datasets.load("embeddings", n=6)) == 6
    assert len(bf.datasets.load("corpus", n=2)) == 2
    split = bf.datasets.load("train_test", n=100)
    assert (len(split.train), len(split.test)) == (80, 20)
    rec = bf.datasets.load("recsys", n=3)
    assert rec.history["user_id"].nunique() == 3 and len(rec.catalog) == 96
    log = bf.datasets.load("collection_log", n=30)
    assert log["run_at"].dt.normalize().nunique() <= 30
    assert log["run_at"].max() < pd.Timestamp("2026-11-21") and log["run_at"].min() >= pd.Timestamp("2026-10-22")


def test_tables_reads_by_name_or_attribute() -> None:
    rec = bf.datasets.load("recsys")
    assert list(rec) == ["history", "recs", "catalog"] and len(rec) == 3
    assert rec.catalog is rec["catalog"]
    assert repr(rec) == f"Tables(history: {len(rec.history):,} rows, recs: 4,000 rows, catalog: 96 rows)"
    with pytest.raises(AttributeError, match="this dataset has no table 'ratings'; it has history, recs, catalog"):
        rec.ratings  # noqa: B018


# ── what each dataset is for ────────────────────────────────────────────────────


def test_sales() -> None:
    sales = bf.datasets.load("sales")
    assert sales["ordered_at"].is_monotonic_increasing and sales["ordered_at"].dt.year.unique().tolist() == [2025]
    expected = (sales["units"] * sales["unit_price"] * (1 - sales["discount"])).round(2)
    assert (sales["revenue"] - expected).abs().max() < 1e-9
    by_month = sales.groupby(sales["ordered_at"].dt.month).size()
    assert by_month[11] + by_month[12] > by_month[3] + by_month[4]  # busier at the end of the year
    assert set(sales["category"]) == {"Stationery", "Office", "Electronics"}
    assert sales["order_id"].is_unique


def test_collection_log_has_gaps_and_failures() -> None:
    log = bf.datasets.load("collection_log")
    days = log["run_at"].dt.normalize()
    assert days.nunique() < 120, "some days have no run"
    assert days.duplicated().any(), "some days run twice"
    failed = log[log["status"] == "failed"]
    assert len(failed) and (failed["rows"] == 0).all() and (log.loc[log["status"] == "ok", "rows"] > 0).all()
    assert log["run_at"].is_monotonic_increasing


def test_corpus_has_two_groups_with_their_own_words() -> None:
    corpus = bf.datasets.load("corpus")
    assert corpus["group"].value_counts().to_dict() == {"before": 200, "after": 200}
    words = {g: {w for ts in corpus.loc[corpus["group"] == g, "tokens"] for w in ts} for g in ("before", "after")}
    assert {"slow", "crash"} <= words["before"] - words["after"]
    assert {"fast", "search"} <= words["after"] - words["before"]
    assert {"checkout", "app"} <= words["before"] & words["after"]
    assert corpus.groupby("group")["rating"].mean()["after"] > corpus.groupby("group")["rating"].mean()["before"]
    first = corpus.iloc[0]
    assert all(token in first["text"].lower() for token in first["tokens"])


def test_train_test_drifts() -> None:
    split = bf.datasets.load("train_test")
    train, test = split.train, split.test
    assert list(train.columns) == list(test.columns)
    assert "trial" in set(test["plan"]) and "trial" not in set(train["plan"])
    assert test["age"].mean() > train["age"].mean() + 1
    assert test["income_k"].isna().mean() > train["income_k"].isna().mean()
    assert not set(train["customer_id"]) & set(test["customer_id"])


def test_recsys_recommends_only_what_was_not_watched() -> None:
    rec = bf.datasets.load("recsys")
    seen = set(zip(rec.history["user_id"], rec.history["item_id"], strict=True))
    assert not seen & set(zip(rec.recs["user_id"], rec.recs["item_id"], strict=True))
    per_list = rec.recs.groupby(["user_id", "model"])["rank"].apply(list)
    assert all(ranks == list(range(1, 11)) for ranks in per_list)
    assert set(rec.recs["model"]) == {"popularity", "personal"}
    assert set(rec.history["item_id"]) <= set(rec.catalog["item_id"])
    head, _, data = rec.catalog["thumbnail"].iloc[0].partition(",")
    assert head == "data:image/svg+xml;base64" and base64.b64decode(data).startswith(b"<svg")


def test_embeddings_are_six_clusters() -> None:
    points = bf.datasets.load("embeddings")
    assert points["cluster"].nunique() == 6
    centres = points.groupby("cluster")[["x", "y"]].mean()
    spread = points.groupby("cluster")[["x", "y"]].std().mean(axis=1)
    gaps = [((centres.iloc[i] - centres.iloc[j]) ** 2).sum() ** 0.5 for i in range(6) for j in range(i + 1, 6)]
    assert min(gaps) > spread.max(), "the clusters stand apart"


@pytest.mark.parametrize("name", bf.datasets.names())
def test_every_table_makes_a_report(name: str) -> None:
    for frame in _tables(name, n=None).values():
        soup = parse_report(bf.stringify(bf.Briefing(bf.DataTable(frame, max_rows=max(len(frame), 1)))))
        for check in RULES.values():
            if check is not check_user_text_escaped:  # it looks for a marker these tables don't carry
                check(soup)


# ── wrong arguments ─────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("args", "kwargs", "message"),
    [
        (("tips",), {},
         r"no dataset 'tips'\. Pass one of collection_log, corpus, embeddings, evals, experiment, recsys, sales, "
         r"train_test"),
        (("sales",), {"n": 0}, r"'sales' needs n= as a whole number of order lines, at least 1; got 0"),
        (("sales",), {"n": 2.5}, r"whole number"),
        (("sales",), {"n": True}, r"whole number"),
        (("embeddings",), {"n": 5}, r"at least 6"),
        (("sales",), {"seed": -1}, r"seed must be a whole number, 0 or more; got -1"),
        (("sales",), {"engine": "spark"}, r"engine must be one of pandas, polars, pyarrow; got 'spark'"),
    ],
)
def test_wrong_arguments_say_what_to_pass(args: tuple[t.Any, ...], kwargs: dict[str, t.Any], message: str) -> None:
    with pytest.raises(bf.BriefingError, match=message):
        bf.datasets.load(*args, **kwargs)


def test_a_missing_engine_says_how_to_get_it(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(sys.modules, "polars", None)  # import polars now raises ImportError
    with pytest.raises(bf.BriefingError, match=r"needs polars, which briefing doesn't install: pip install polars"):
        bf.datasets.load("sales", engine="polars")


def test_evals_plants_its_patterns() -> None:
    # The pattern SliceCompare (#241) must find: v2 is better overall, worse on children's books
    # (mostly French, mostly short); the predictions' score is calibrated against the judge.
    data = bf.datasets.load("evals")
    scores = data.scores.merge(data.cases, on="case")
    ndcg = scores[scores["metric"] == "ndcg@10"].pivot_table(index="case", columns="model", values="value")
    gap = (ndcg["v2"] - ndcg["v1"]).rename("gap").to_frame().join(data.cases.set_index("case"))
    assert gap["gap"].mean() > 0.05
    by_category = gap.groupby("category")["gap"].mean()
    assert by_category.idxmin() == "children's books" and by_category["children's books"] < 0
    children = data.cases[data.cases["category"] == "children's books"]
    assert (children["language"] == "fr").mean() > 0.5 and children["words"].mean() < data.cases["words"].mean()
    grades = scores[scores["metric"] == "grade"].set_index(["case", "model"])["value"]
    predictions = data.predictions.set_index(["case", "model"])
    assert (predictions["label"] == (grades.reindex(predictions.index) >= 2)).all()
    high, low = predictions[predictions["score"] > 0.8], predictions[predictions["score"] < 0.3]
    assert high["label"].mean() > 0.75 and low["label"].mean() < 0.35
    assert set(data.scores["case"]) == set(data.cases["case"]) == set(data.predictions["case"])


def test_evals_prompts_read_like_questions() -> None:
    # #280: what a reader asks a library, in English or French, rather than a list of keywords.
    data = bf.datasets.load("evals")
    cases = data.cases
    assert cases["prompt"].str[0].str.isupper().all() and cases["prompt"].str[-1].isin(["?", "."]).all()
    english = ("Can you recommend ", "I'm looking for ", "Do you have ", "Any ideas for ")
    french = ("Pouvez-vous me conseiller ", "Je cherche ", "Vous avez ", "Je voudrais ")
    by_language = cases.groupby("language")["prompt"]
    assert by_language.get_group("en").str.startswith(english).all()
    assert by_language.get_group("fr").str.startswith(french).all()
    asked = by_language.get_group("fr")
    assert asked[asked.str.endswith("?")].str.endswith(" ?").all()  # French puts a space before "?"
    words = cases["prompt"].map(lambda p: sum(any(c.isalnum() for c in w) for w in p.split()))
    assert (cases["words"] == words).all() and cases["words"].between(5, 20).all()
    assert cases["prompt"].nunique() > 0.8 * len(cases)
    # Each answer is about what its prompt asks for.
    pattern = (r"anything like \*(.+?)\*|isn't really (.+?)\.|if you want (.+?)[.:]"
               r"|ressemble à \*(.+?)\*|pas vraiment (.+?)\.|si vous cherchez (.+?) ?[.:]")
    subject = data.responses["response"].str.extract(pattern).bfill(axis=1).iloc[:, 0]
    answers = data.responses.assign(subject=subject).merge(cases, on="case")
    assert answers["subject"].notna().all()
    assert all(f" {s}" in prompt for s, prompt in zip(answers["subject"], answers["prompt"], strict=True))


def test_evals_answers_cite_and_change_as_planted() -> None:
    data = bf.datasets.load("evals")
    answers = data.responses.pivot_table(index=["case", "model"], columns="run", values="response", aggfunc="first")
    changed = (answers[1] != answers[2]).groupby(level="model").mean()
    assert changed["v1"] == 0 and 0.2 < changed["v2"] < 0.45
    citing = data.sources[["case", "model", "run"]].drop_duplicates().groupby("model").size() / (2 * len(data.cases))
    assert citing["v1"] < 0.3 < 0.7 < citing["v2"]
    keys = set(map(tuple, data.responses[["case", "model", "run"]].to_numpy().tolist()))
    assert set(map(tuple, data.sources[["case", "model", "run"]].to_numpy().tolist())) <= keys
    assert data.sources["url"].str.match(r"^https://[a-z]+\.example\.(org|com|net)/").all()
    grades = data.scores[data.scores["metric"] == "grade"].set_index(["case", "model"])["value"]
    first = data.responses[data.responses["run"] == 1].set_index(["case", "model"])
    assert (first["rationale"].str.startswith("Doesn't answer") == (grades.reindex(first.index) == 0)).all()


def _difference(control: pd.Series, treatment: pd.Series) -> tuple[float, float]:
    """The 95% interval of treatment's mean minus control's, by the normal approximation."""
    gap = float(treatment.mean() - control.mean())
    spread = float((control.var() / len(control) + treatment.var() / len(treatment)) ** 0.5)
    return gap - 1.96 * spread, gap + 1.96 * spread


@pytest.mark.parametrize("n", [None, 10_000], ids=["default", "least"])
@pytest.mark.parametrize("seed", [0, 1, 2])
def test_experiment_plants_its_three_effects(n: int | None, seed: int) -> None:
    users = bf.datasets.load("experiment", n=n, seed=seed)
    assert len(users) == (n or 20_000)
    assert users["variant"].value_counts().to_dict() == {"control": len(users) // 2, "treatment": len(users) // 2}
    assert users["assigned_at"].is_monotonic_increasing
    assert users["assigned_at"].dt.normalize().nunique() == 28
    control, treatment = (users[users["variant"] == arm] for arm in ("control", "treatment"))
    low, _ = _difference(control["converted"].astype(float), treatment["converted"].astype(float))
    assert low > 0  # the treatment wins overall
    android = users[users["platform"] == "android"]
    _, high = _difference(*(android.loc[android["variant"] == arm, "converted"].astype(float)
                            for arm in ("control", "treatment")))
    assert high < 0  # but loses on Android
    for guardrail, among in (("latency_ms", users), ("refunded", users[users["converted"]])):
        low, high = _difference(*(among.loc[among["variant"] == arm, guardrail].astype(float)
                                  for arm in ("control", "treatment")))
        assert low < 0 < high, guardrail  # the guardrails hold
    bought = users["converted"]
    assert (users.loc[~bought, "revenue"] == 0).all() and (users.loc[bought, "revenue"] > 0).all()
    assert not (users["refunded"] & ~users["converted"]).any()

