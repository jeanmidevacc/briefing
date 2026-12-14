"""Charts written in a Markdown file (#315): a ```` ```chart <kind> ```` fence of CSV rows, or a
``data:`` table, drawn with Plotly in the file's theme.

````markdown
```chart bar
month, revenue
Oct, 5020
Nov, 7380
Dec, 6600
highlight: Nov
```
````

The first row is the header. ``x:`` and ``y:`` choose the columns (by default the first column
and the rest), ``highlight:`` names the values (or the series) to draw in the accent colour with
the rest in a light tint, and ``data: sales.csv`` reads a file next to the Markdown file, or a
table passed as ``--data sales=file.csv``, instead of rows.
"""
from __future__ import annotations

import csv
import re
import typing as t
from pathlib import Path

from briefing._error import BriefingError

if t.TYPE_CHECKING:
    from briefing._mdfile import Chart, Context
    from briefing.blocks.base import Block

#: The kinds of chart a fence draws.
KINDS: dict[str, str] = {
    "bar": "bars, one per row (grouped when there are several y columns)",
    "line": "a line per y column",
    "area": "a filled line per y column, stacked when there are several",
    "scatter": "a dot per row, x and y both numbers",
}
#: The ``key: value`` lines a chart reads.
KEYS: dict[str, str] = {
    "x": "the column along the bottom: the first by default",
    "y": "the columns to draw, split by commas: all but x by default",
    "highlight": "the values of x (or the y columns) to draw in the accent colour, split by commas",
    "data": "a CSV or Parquet file next to the Markdown file, or a --data name, instead of rows",
}

_OPTION = re.compile(r"^([a-z][a-z_]*)[ \t]*:[ \t]*(.*?)[ \t]*$")
_NUMBER = re.compile(r"^[+\-−]?[$€£¥]?\d[\d,_ ]*(?:\.\d+)?%?$|^[+\-−]?[$€£¥]?\.\d+%?$")


def _number(cell: str) -> float | None:
    """A cell's number, written as people write them (``5,020``, ``$4.2``, ``12%``), or ``None``."""
    text = cell.strip()
    if not _NUMBER.match(text):
        return None
    return float(re.sub(r"[,_ $€£¥%]", "", text).replace("−", "-"))


def _split(value: str) -> list[str]:
    return [part.strip() for part in next(csv.reader([value], skipinitialspace=True), []) if part.strip()]


def _read(node: Chart, context: Context) -> tuple[t.Any, dict[str, tuple[int, str]]]:
    """The chart's table, as a DataFrame, and its options with their lines."""
    import pandas as pd

    from briefing._mdfile import closest

    options: dict[str, tuple[int, str]] = {}
    rows: list[tuple[int, list[str]]] = []
    for number, raw in node.body:
        line = context.fill(raw.strip(), number)
        if not line:
            continue
        option = _OPTION.match(line)
        if option is not None and "," not in line.split(":", 1)[0]:
            key = option.group(1)
            if key not in KEYS:
                raise context.error(number, f"a chart has no option {key!r}.", closest(key, KEYS), code="unknown-key")
            if key in options:
                raise context.error(number, f"{key!r} is given twice in this chart (first on line {options[key][0]}).")
            options[key] = (number, option.group(2))
            continue
        rows.append((number, [cell.strip() for cell in next(csv.reader([line], skipinitialspace=True))]))
    if "data" in options:
        if rows:
            raise context.error(rows[0][0], "this chart reads 'data:', so it holds no rows of its own.",
                                "Keep the rows or 'data:', not both.")
        return _data(options["data"], context), options
    if len(rows) < 2:
        raise context.error(node.line, "a chart holds a header row, then a row of values for each point.",
                            "Such as 'month, revenue', then 'Oct, 5020'; or 'data: sales.csv'.", code="invalid-data")
    (_, header), body = rows[0], rows[1:]
    if len(set(header)) != len(header) or not all(header):
        raise context.error(rows[0][0], f"the header names each column once: {', '.join(header)}.",
                            code="invalid-data")
    for number, cells in body:
        if len(cells) != len(header):
            raise context.error(number, f"this row has {len(cells)} values; the header ({', '.join(header)}) has "
                                        f"{len(header)}.", code="invalid-data")
    frame = pd.DataFrame([cells for _, cells in body], columns=header)
    for column in header:
        cells = [str(cell).strip() for cell in frame[column]]
        numbers = [_number(cell) for cell in cells]
        if all(n is not None for n in numbers):
            frame[column] = numbers
            frame.attrs.setdefault("units", {})[column] = _unit(cells)
    return frame, options


def _unit(cells: list[str]) -> tuple[str, str]:
    """The currency sign every cell starts with and the ``%`` every cell ends with, if they share one."""
    bare = [re.sub(r"^[+\-−]", "", cell) for cell in cells]
    first = bare[0][:1] if bare else ""
    prefix = first if first and first in "$€£¥" and all(cell.startswith(first) for cell in bare) else ""
    suffix = "%" if cells and all(cell.endswith("%") for cell in cells) else ""
    return prefix, suffix


def _data(option: tuple[int, str], context: Context) -> t.Any:
    """The table ``data:`` names: one passed as ``--data name=...`` (or ``data=``), or a file."""
    import pandas as pd

    from briefing._frames import to_pandas

    number, name = option
    if name in context.data:
        try:
            return to_pandas(context.data[name])
        except BriefingError as exc:
            raise context.error(number, f"the table {name!r}: {exc}", code="invalid-data") from exc
    path = context.folder / name
    if not path.is_file():
        given = f"; the tables passed are {sorted(context.data)!r}" if context.data else ""
        raise context.error(number, f"there is no file {name!r} next to {context.where}{given}.",
                            "Give a CSV file next to the Markdown file, or pass it: --data sales=sales.csv.",
                            code="missing-file")
    try:
        if path.suffix.lower() == ".csv":
            return pd.read_csv(path)
        if path.suffix.lower() in (".parquet", ".pq"):
            return pd.read_parquet(path)
    except (ImportError, ValueError, OSError) as exc:
        raise context.error(number, f"{name!r} can't be read: {exc}", code="invalid-data") from exc
    raise context.error(number, f"a chart reads .csv and .parquet files, not {Path(name).suffix or name!r}.",
                        code="invalid-data")


def chart(node: Chart, context: Context) -> Block:
    """A ``Plot`` of the chart *node* describes, in the context's theme."""
    import pandas as pd

    from briefing._mdfile import closest
    from briefing.blocks.asset import Plot

    if node.kind not in KINDS:
        given = f"'chart {node.kind}'" if node.kind else "'chart' without a kind"
        raise context.error(node.line, f"{given}: a chart is one of {', '.join(KINDS)}.", closest(node.kind, KINDS))
    frame, options = _read(node, context)
    columns = [str(c) for c in frame.columns]
    frame.columns = columns

    def column(name: str, key: str) -> str:
        if name not in columns:
            raise context.error(options[key][0], f"there is no column {name!r}; the columns are "
                                                 f"{', '.join(columns)}.", closest(name, columns), code="invalid-data")
        return name

    x = column(options["x"][1], "x") if "x" in options else columns[0]
    ys = [column(name, "y") for name in _split(options["y"][1])] if "y" in options else \
        [c for c in columns if c != x]
    if not ys:
        raise context.error(node.line, "this chart has no column to draw: it needs a y column beside x.",
                            code="invalid-data")
    for y in ys:
        if not pd.api.types.is_numeric_dtype(frame[y]) or pd.api.types.is_bool_dtype(frame[y]):
            at = options["y"][0] if "y" in options else node.line
            raise context.error(at, f"the column {y!r} holds text, and a chart draws numbers.",
                                "Choose numeric columns with 'y:', or write numbers in it.", code="invalid-data")
    if node.kind == "scatter" and not pd.api.types.is_numeric_dtype(frame[x]):
        raise context.error(node.line, f"a scatter chart's x column ({x!r}) holds numbers too.",
                            "Use 'chart bar' or 'chart line' for categories.", code="invalid-data")
    highlight = _split(options["highlight"][1]) if "highlight" in options else []
    xs = [_label(value) for value in frame[x]]
    series = [h for h in highlight if h in ys]
    points = [h for h in highlight if h not in ys]
    unknown = [h for h in points if h not in xs]
    if unknown:
        raise context.error(options["highlight"][0], f"'highlight:' names {unknown[0]!r}, which is neither a value "
                                                     f"of {x!r} nor a y column.", closest(unknown[0], xs + ys),
                            code="invalid-data")
    if series and points:
        raise context.error(options["highlight"][0], "'highlight:' names y columns or values of x, not both.",
                            code="invalid-data")
    draw = _mpl_figure if context.output == "email" else _figure  # mail apps show a picture (#319)
    try:
        return Plot(draw(node.kind, frame, x, ys, series, points, context.formatting))
    except BriefingError as exc:
        raise context.error(node.line, str(exc), code="invalid-data") from exc


def _label(value: t.Any) -> str:
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


def _figure(kind: str, frame: t.Any, x: str, ys: list[str], series: list[str], points: list[str],
            formatting: t.Any) -> t.Any:
    """The Plotly figure: the theme's colours, or the accent on what's highlighted and a tint elsewhere."""
    import plotly.graph_objects as go

    from briefing import color
    from briefing.renderers.formatting import Formatting

    fmt = formatting if formatting is not None else Formatting()
    accent, tint = fmt.accent_color, color.mix(fmt.accent_color, fmt.bg_color, 0.6)
    quiet = color.mix(fmt.muted_color, fmt.bg_color, 0.45)
    palette = fmt.categorical()
    xs = [_label(value) for value in frame[x]] if kind != "scatter" else list(frame[x])
    marked = [label in points for label in (_label(v) for v in frame[x])]
    fig = go.Figure()
    for index, y in enumerate(ys):
        colour = palette[index % len(palette)]
        if series:
            colour = accent if y in series else quiet
        if points and len(ys) == 1:
            colours: t.Any = [accent if hit else tint for hit in marked]
        else:
            colours = colour
        values = list(frame[y])
        if kind == "bar":
            fig.add_trace(go.Bar(x=xs, y=values, name=y, marker_color=colours))
        elif kind == "scatter":
            fig.add_trace(go.Scatter(x=xs, y=values, name=y, mode="markers", marker={"color": colours, "size": 16}))
        else:
            trace: dict[str, t.Any] = {"x": xs, "y": values, "name": y, "mode": "lines",
                                       "line": {"color": colour, "width": 3}}
            if kind == "area":
                trace.update(stackgroup="one") if len(ys) > 1 else trace.update(fill="tozeroy")
            if points:
                trace.update(mode="lines+markers",
                             marker={"size": [12 if hit else 0 for hit in marked], "color": accent})
            fig.add_trace(go.Scatter(**trace))
    fig.update_layout(template=fmt.plotly_template(), showlegend=len(ys) > 1, margin={"l": 8, "r": 8, "t": 8, "b": 8},
                      legend={"orientation": "h", "y": 1.02, "yanchor": "bottom", "x": 0},
                      xaxis_title=x, yaxis_title=ys[0] if len(ys) == 1 else None, separators=".,",
                      bargap=0.25, hovermode="x unified" if kind in ("line", "area") else "closest")
    units = {frame.attrs.get("units", {}).get(y, ("", "")) for y in ys}
    prefix, suffix = units.pop() if len(units) == 1 else ("", "")
    fig.update_yaxes(tickformat=",~r", tickprefix=prefix, ticksuffix=suffix,
                     rangemode="tozero" if kind in ("bar", "area") else "normal")
    if kind != "scatter":
        fig.update_xaxes(type="category")
    return fig


def _mpl_figure(kind: str, frame: t.Any, x: str, ys: list[str], series: list[str], points: list[str],
                formatting: t.Any) -> t.Any:
    """The chart as a Matplotlib figure, for an email (#319): the same colours as the Plotly one."""
    from matplotlib.figure import Figure
    from matplotlib.ticker import FuncFormatter

    from briefing import color
    from briefing.renderers.formatting import Formatting

    fmt = formatting if formatting is not None else Formatting()
    from matplotlib import font_manager

    style = fmt.mpl_style()
    installed = {entry.name for entry in font_manager.fontManager.ttflist}
    family = [name for name in style[f"font.{style['font.family']}"] if name in installed] or ["DejaVu Sans"]
    accent, tint = fmt.accent_color, color.mix(fmt.accent_color, fmt.bg_color, 0.6)
    quiet = color.mix(fmt.muted_color, fmt.bg_color, 0.45)
    palette = fmt.categorical()
    labels = [_label(value) for value in frame[x]]
    marked = [label in points for label in labels]
    positions = list(range(len(labels))) if kind != "scatter" else list(frame[x])
    fig = Figure(figsize=(6.4, 3.2), dpi=100, facecolor=fmt.bg_color)
    ax = fig.subplots()
    ax.set_facecolor(fmt.bg_color)
    width = 0.75 / len(ys)
    for index, y in enumerate(ys):
        colour = accent if series and y in series else quiet if series else palette[index % len(palette)]
        colours: t.Any = [accent if hit else tint for hit in marked] if points and len(ys) == 1 else colour
        values = list(frame[y])
        if kind == "bar":
            shift = (index - (len(ys) - 1) / 2) * width
            ax.bar([p + shift for p in positions], values, width=width, color=colours, label=y, zorder=2)
        elif kind == "scatter":
            ax.scatter(positions, values, c=colours, s=60, label=y, zorder=2)
        else:
            ax.plot(positions, values, color=colour, linewidth=2.5, label=y, zorder=2)
            if kind == "area":
                ax.fill_between(positions, values, color=colour, alpha=0.25, linewidth=0, zorder=1)
            if points:
                hits = [(p, v) for p, v, hit in zip(positions, values, marked, strict=True) if hit]
                ax.scatter([p for p, _ in hits], [v for _, v in hits], color=accent, s=60, zorder=3)
    units = {frame.attrs.get("units", {}).get(y, ("", "")) for y in ys}
    prefix, suffix = units.pop() if len(units) == 1 else ("", "")
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{prefix}{v:,.10g}{suffix}"))
    if kind != "scatter":
        ax.set_xticks(positions, labels)
    if kind in ("bar", "area"):
        ax.set_ylim(bottom=0)
    ax.set_xlabel(x, color=fmt.text_color, fontfamily=family)
    if len(ys) == 1:
        ax.set_ylabel(ys[0], color=fmt.text_color, fontfamily=family)
    ax.tick_params(colors=fmt.text_color, labelfontfamily=family, length=0)
    ax.grid(axis="y", color=fmt.border_color, linewidth=0.8, zorder=0)
    for side, spine in ax.spines.items():
        spine.set_visible(side == "bottom")
        spine.set_color(fmt.border_color)
    if len(ys) > 1:
        legend = ax.legend(frameon=False, loc="lower left", bbox_to_anchor=(0, 1.0), ncols=len(ys))
        for text in legend.get_texts():
            text.set_color(fmt.text_color)
            text.set_fontfamily(family)
    fig.tight_layout()
    return fig
