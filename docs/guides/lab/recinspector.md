# `RecInspector`: recommendations next to each user's history

**Do a recommender's suggestions make sense for this user?** `RecInspector` shows what
recommender models suggest to each user, next to what that user did, one column per model,
with a summary of every model over every user first.

```{briefing-example}
:title: Two models' recommendations, user by user
:height: 900

import briefing as bf

rec = bf.datasets.load("recsys", n=50)
bf.save(
    bf.lab.RecInspector(
        history=rec.history.rename(columns={"user_id": "user", "item_id": "item", "watched_at": "timestamp"}),
        recs=rec.recs.rename(columns={"user_id": "user", "item_id": "item"}),
        items=rec.catalog.rename(columns={"item_id": "item"}),
    ),
    "recs.html",
    name="Recommendations",
)
```

In this sample neither model recommends what a user already watched, so nothing is marked
**seen**; the popularity model's median popularity shows how much more it leans on the
films everyone watches.

## The data

The frames have **fixed column names**, so the code that feeds the inspector can't drift
from it. Other columns are ignored, and a missing one raises an error that names it; rename
yours first when they differ, as the example does for the `recsys` sample
({doc}`../datasets`).

| Frame | Columns |
| --- | --- |
| `history` | `user`, `item`, `timestamp` (dates, times or numbers): one row per interaction |
| `recs` | `user`, `item`, `rank` (1 first), `model`: one row per recommendation |
| `items` (optional) | `item`, `title` |

The models and the users are the ones `recs` holds, in order.

## What you see and do

**The summary** comes first, one line per model over every user:

| Column | What it says |
| --- | --- |
| already seen | The share of recommendations already in the user's history. |
| items | The distinct items the model recommends, and their share of every item the inspector knows (its coverage). |
| median popularity | How many interactions the items recommended have in the history, next to the items users interacted with. A model far above it recommends what everyone already gets. |
| overlap | The mean share of a user's list that each other model recommends too. |

**Then one user at a time**, picked from a list you can search: their history, most recent
first, and each model's list by rank. An item is marked **seen** when it is already in the
user's history, and **shared** when another model recommends it to them too. With `items`,
items show their title, and a switch shows their ids instead.

## Options

`items=` adds the titles. Everything else comes from the frames: to show fewer users or
shorter lists, cut `recs` where you extract it.

## Linked selection

`RecInspector` neither sends nor receives a selection.

## Limits

- Up to `RecInspector.MAX_MODELS` (4) models and `RecInspector.MAX_USERS` (100) users:
  sample users where you extract the data.
- Each list holds every row `recs` gives, so cut it to the top *k* there too.
- Popularity is an item's number of interactions in `history`, which may hold more users
  than `recs`.

## In JSON

```json
{"type": "lab.RecInspector", "history": {"ref": "history"}, "recs": {"ref": "recs"}, "items": {"ref": "items"}}
```

## See also

- {class}`briefing.lab.RecInspector` in the API reference.
- {doc}`datadive`, to look at the whole catalogue (the example with films as thumbnails).
