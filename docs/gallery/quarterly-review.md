# Quarterly business review

The last quarter against the one before, as slides: a cover and an agenda, three numbers,
revenue by month and by region, the products that brought in the most, and next quarter's
focus as a key message. It runs on the `sales` sample, a shop's order lines over 2025.

```{briefing-template} quarterly-review
:height: 560
```

Press `O` in the preview to see every slide, and the arrow keys to move between them.

## What to change

- **The data:** `load()` returns one row per order line, with `ordered_at`, `order_id`,
  `region`, `product` and `revenue`. Read your own and rename its columns to match.
- **The words:** in `deck.md`, or in the `bf.Text` blocks and titles of the Python variant.
  The numbers fill in the titles, so each one keeps stating what happened: `moved()` writes a
  change as "grew 8%", "fell 11%" or "held steady".
- **The special slides:** the cover, the focus and the closing are built in Python, in
  `build()`; a slot of `deck.md` places each ({doc}`../guides/decks`).
- **The footer and the source:** `FOOTER` and `SOURCE`, at the foot of every slide.
- **The look:** `THEME`, a theme from one brand colour ({doc}`../guides/theming`).
