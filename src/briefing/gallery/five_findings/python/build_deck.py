"""Five things we learned: the findings of an analysis, one slide each with its chart.

    pip install briefing plotly
    python build_deck.py --open          # writes reports/index.html and opens it

Everything is in this file: it loads the data, works out the numbers, and writes the
words and the slides. To use your own data, change load().
"""
from pathlib import Path

import plotly.express as px

import briefing as bf

HERE = Path(__file__).parent
TITLE = "Five things we learned"
THEME = bf.Formatting.from_accent("#be185d")
FOOTER = "Recommendations team · Internal"
SOURCE = "What 200 users watched, the recsys sample of bf.datasets"
#: The models that recommend films, as the data names them and as the slides do.
MODELS = {"personal": "Personal", "popularity": "Most popular"}


def load() -> bf.datasets.Tables:
    """The data: a film catalogue, what users watched, and what two models recommend them.

    build() needs three tables: catalog (item_id, genre), history (user_id, item_id,
    rating: 1 to 5) and recs (user_id, model, item_id). This is the recsys sample, 200
    users of a film service: replace it with your own logs.
    """
    return bf.datasets.load("recsys")


def bars(x: list[object], y: list[float], highlight: list[bool], axis: str = "") -> bf.Plot:
    """A bar chart for a slide: the bars that matter in the accent colour, the rest pale."""
    pale = bf.color.mix(THEME.accent_color, THEME.bg_color, 0.6)
    chart = px.bar(x=x, y=y, height=340, template=THEME.plotly_template(), labels={"x": "", "y": axis})
    chart.update_traces(marker_color=[THEME.accent_color if on else pale for on in highlight],
                        hovertemplate="%{x}: %{y:,}<extra></extra>")
    chart.update_layout(margin={"t": 10, "r": 10, "b": 10, "l": 10}, bargap=0.25)
    return bf.Plot(chart)


def build(data: bf.datasets.Tables) -> bf.deck.Deck:
    """The deck: its numbers, its blocks, and the words around them."""
    catalog, history, recs = data["catalog"], data["history"], data["recs"]

    # 1. A few films get much of the watching.
    views = history["item_id"].value_counts()
    top = max(1, len(catalog) // 10)
    top_share = views.head(top).sum() / views.sum()
    concentration = bars(list(range(1, len(views) + 1)), views.tolist(), [i < top for i in range(len(views))],
                         "Views")

    # 2. One genre is watched most.
    genres = history.merge(catalog, on="item_id")["genre"].value_counts()
    by_genre = bars(genres.index.tolist(), genres.tolist(), [i == 0 for i in range(len(genres))], "Views")

    # 3. Users rate what they watch highly.
    ratings = history["rating"].value_counts().reindex(range(1, 6), fill_value=0)
    high = ratings[[4, 5]].sum() / ratings.sum()
    by_rating = bars([f"{r} ★" for r in ratings.index], ratings.tolist(), [r >= 4 for r in ratings.index],
                     "Ratings")

    # 4. The personal model recommends far more of the catalogue.
    covered = recs.groupby("model")["item_id"].nunique().reindex(list(MODELS))
    coverage = bars([MODELS[m] for m in covered.index], (covered / len(catalog) * 100).round(1).tolist(),
                    [m == "personal" for m in covered.index], "% of the catalogue")

    # 5. How many films each user watched.
    per_user = history.groupby("user_id").size()
    counts = per_user.value_counts().sort_index()
    median = int(per_user.median())
    by_user = bars(counts.index.tolist(), counts.tolist(), [n <= median for n in counts.index], "Users")

    cover = bf.deck.Cover("Five things we learned", subtitle=f"What {len(per_user)} users watched, rated "
                          "and were recommended", by="The recommendations team", date="December 2026")
    closing = bf.deck.Closing("Questions?", note="Next: test the personal model on 10% of users",
                              contact="recommendations@example.com")

    facts = {
        "top_share": top_share, "top": top, "films": len(catalog),
        "genre": genres.index[0], "genre_share": genres.iloc[0] / genres.sum(),
        "high": high, "stars": history["rating"].mean(),
        "personal": int(covered["personal"]), "popular": int(covered["popularity"]),
        "median": median, "most": int(per_user.max()),
    }
    return bf.deck.Deck(
        cover,
        bf.deck.Slide(
            concentration,
            bf.Text("Views per film, most watched first: the top {top} of {films} films in the darker colour.",
                    values=facts),
            title=f"The top 10% of films get {facts['top_share']:.0%} of the views", name="concentration"),
        bf.deck.Slide(
            by_genre,
            bf.Text("{genre_share:.0%} of all views; the other genres follow closely.", values=facts),
            title=f"{facts['genre']} is the most watched genre", name="genres"),
        bf.deck.Slide(
            by_rating,
            bf.Text("The mean rating is {stars:.1f} stars: users mostly watch what they expect to like.",
                    values=facts),
            title=f"{facts['high']:.0%} of ratings are 4 or 5 stars", name="ratings"),
        bf.deck.Slide(
            coverage,
            bf.Text("Recommending the most popular films shows {popular} films to everyone.", values=facts),
            title=f"The personal model recommends {facts['personal']} films, not {facts['popular']}",
            name="coverage"),
        bf.deck.Slide(
            by_user,
            bf.Text("Films watched per user; one user watched {most}.", values=facts),
            title=f"Half the users watched {facts['median']} films or fewer", name="users"),
        closing,
        footer=FOOTER, source=SOURCE,
    )


if __name__ == "__main__":
    bf.run(lambda: build(load()), out=HERE / "reports" / "index.html", name=TITLE, formatting=THEME)
