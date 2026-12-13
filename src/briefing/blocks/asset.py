"""Asset-based blocks: Plot, Table, DataTable.

These blocks hold external data (figures, DataFrames) and are serialised
into the HTML as inline assets during the render pass.

``Table`` / ``DataTable`` accept any dataframe library ``briefing`` can
normalise (see :mod:`briefing._frames`); the data is stored internally as a
pandas DataFrame.
"""
from __future__ import annotations

import string
import typing as t
import warnings
from collections.abc import Callable

from briefing._error import BriefingError
from briefing._frames import is_pandas_dataframe, to_pandas
from briefing.blocks.base import _MAX_CAPTION_LEN, Block, BlockId, _truncate

if t.TYPE_CHECKING:
    import pandas as pd
    from pandas.io.formats.style import Styler


class Plot(Block):
    """Chart / figure block — library agnostic.

    Auto-detects the figure type at render time:

    - **Plotly** → embedded as interactive HTML (inline JS)
    - **Altair / Vega-Lite** → embedded as Vega spec (inline runtime)
    - **Matplotlib / Seaborn / Plotnine** → embedded as inline SVG
    - **Bokeh** → embedded with inline resources

    Plotly's outline maps (``px.scatter_geo``, ``px.choropleth``) work offline: briefing embeds
    the outlines they draw. A tile map (``px.scatter_map``, a Bokeh tile source) loads its tiles
    from the internet when the report opens, so it warns.

    Args:
        figure: A Plotly, Altair, Matplotlib (or Seaborn / Plotnine) or Bokeh figure.
        caption: Optional caption shown below the chart.
        responsive: Let the chart fill the width of its container. Size the figure in
            its plotting library, e.g. Matplotlib's ``figsize=(w, h)``.
        name: Stable block id (letters, digits, ``_`` and ``-``), its link in the report (``#page/name``).
        label: Tab or dropdown label when the block is inside a ``Select``.

    Example::

        bf.Plot(plotly_fig, caption="Revenue over time")
        bf.Plot(altair_chart, label="Chart", responsive=True)
    """

    embed_noun: t.ClassVar[str | None] = "chart"

    def __init__(
        self,
        figure: t.Any,
        caption: str | None = None,
        responsive: bool = True,
        name: BlockId | None = None,
        label: str | None = None,
    ) -> None:
        super().__init__(name=name, label=label)
        self.figure = figure
        self.caption = _truncate(caption, _MAX_CAPTION_LEN) if caption else caption
        self.responsive = responsive
        from briefing.renderers.plot import warn_online_map

        warn_online_map(figure)  # a tile map stays blank offline (#257)


class Table(Block):
    """Static HTML table rendered from a dataframe or a pandas Styler.

    Best for multidimensional DataFrames where you want pandas' Styler
    formatting to be preserved. A Styler is used verbatim; any other frame
    (pandas, polars, pyarrow, …) is normalised to pandas.

    Args:
        data: A dataframe (as for :class:`DataTable`) or a pandas ``Styler``, kept as-is.
        caption: Optional caption below the table.
        name: Stable block id (letters, digits, ``_`` and ``-``), its link in the report (``#page/name``).
        label: Tab or dropdown label when the block is inside a ``Select``.

    Example::

        bf.Table(df)
        bf.Table(df.style.highlight_max(color="lightgreen"))
    """

    embed_noun: t.ClassVar[str | None] = "table"

    def __init__(
        self,
        data: pd.DataFrame | Styler | t.Any,
        caption: str | None = None,
        name: BlockId | None = None,
        label: str | None = None,
    ) -> None:
        super().__init__(name=name, label=label)
        # A Styler carries its own formatting rules — keep it as-is. Everything
        # else goes through the dataframe intake layer.
        if type(data).__name__ == "Styler" or is_pandas_dataframe(data):
            self.data = data
        else:
            self.data = to_pandas(data, block="Table")
        self.caption = _truncate(caption, _MAX_CAPTION_LEN) if caption else caption


class DataTable(Block):
    """Interactive, sortable and searchable table rendered from a pandas DataFrame.

    Handles large datasets via client-side pagination. Viewers can also sort
    columns and filter rows by typing in the search box.

    Args:
        df: The data: pandas, polars, pyarrow, anything with the dataframe
            interchange protocol, or a dict of columns.
        caption: Optional caption below the table.
        max_rows: Rows beyond this are dropped with a warning.
        formats: How to show a column's values: ``{"revenue": "€ {:,.0f}", "share": "{:.1%}",
            "day": "{:%d %b %Y}"}``, Python format strings (as in pandas' ``Styler.format``)
            or functions. Cells still sort by their raw value; missing values stay empty.
        links: Columns whose cells link somewhere: ``{"doi": "https://doi.org/{}", "title":
            "{url}"}``, a URL template where ``{}`` is the cell's value and ``{url}`` the value
            of the column ``url`` in the same row. Only ``http(s)://`` and ``mailto:`` URLs
            make links (anything else stays text, with a warning); they open in a new tab.
        wrap: Columns whose text wraps onto several lines, instead of making the table
            scroll sideways: a list of column names, or ``True`` for every column.
        download: Put a "CSV" button above the table: it downloads the rows matching the
            reader's search, in their order, with their raw values (not the formatted
            text), as a file named after the table's ``name`` or caption.
        name: Stable block id (letters, digits, ``_`` and ``-``), its link in the report (``#page/name``).
        label: Tab or dropdown label when the block is inside a ``Select``.

    Example::

        bf.DataTable(df, caption="Top 1 000 orders")
        bf.DataTable(papers, formats={"citations": "{:,}"}, links={"doi": "https://doi.org/{}"})
        bf.DataTable(orders, download=True)  # readers can take the data out
    """

    embed_noun: t.ClassVar[str | None] = "table"

    #: Maximum rows rendered by default; larger DataFrames are truncated with a warning.
    MAX_ROWS: t.ClassVar[int] = 10_000
    #: Tables up to this many rows keep every row in the HTML. Bigger ones keep the first
    #: page there (what a reader without JavaScript sees) and the rows as compressed JSON,
    #: which the page's script shows, sorts and searches (#38).
    HTML_ROWS: t.ClassVar[int] = 1_000

    def __init__(
        self,
        df: pd.DataFrame | t.Any,
        caption: str | None = None,
        max_rows: int = MAX_ROWS,
        formats: dict[str, str | Callable[[t.Any], str]] | None = None,
        links: dict[str, str] | None = None,
        wrap: bool | list[str] = False,
        download: bool = False,
        name: BlockId | None = None,
        label: str | None = None,
    ) -> None:
        super().__init__(name=name, label=label)
        df = to_pandas(df, block="DataTable")
        if not isinstance(download, bool):
            raise BriefingError(f"DataTable: download is True or False, not {download!r}.")
        if not isinstance(wrap, bool):
            if not isinstance(wrap, list | tuple) or not all(isinstance(c, str) for c in wrap):
                raise BriefingError(f"DataTable: wrap is True, False or a list of column names, not {wrap!r}.")
            _columns_named("wrap", wrap, df)
            wrap = list(wrap)
        self.wrap = wrap
        self.download = download
        self.formats = _check_formats(formats, df) if formats else None
        self.links = _check_links(links, df) if links else None

        if len(df) > max_rows:
            warnings.warn(
                f"DataTable: DataFrame has {len(df):,} rows — truncating to {max_rows:,}. "
                "Increase 'max_rows' to render more.",
                stacklevel=2,
            )
            df = df.head(max_rows)

        self.df = df
        self.caption = _truncate(caption, _MAX_CAPTION_LEN) if caption else caption
        self.max_rows = max_rows


def _columns_named(option: str, names: t.Iterable[t.Any], df: pd.DataFrame) -> None:
    for column in names:
        if column not in df.columns:
            raise BriefingError(
                f"DataTable: {option} names the column {column!r}, which the table doesn't have. "
                f"Its columns: {', '.join(map(str, df.columns)) or 'none'}."
            )


def _fields(template: str, option: str) -> list[str]:
    """The replacement fields of a format string or URL template (``""`` for ``{}``)."""
    try:
        return [field for _, field, _, _ in string.Formatter().parse(template) if field is not None]
    except ValueError as exc:
        raise BriefingError(f"DataTable: {option} {template!r} isn't a valid template: {exc}.") from exc


def _check_formats(formats: t.Any, df: pd.DataFrame) -> dict[str, str | Callable[[t.Any], str]]:
    if not isinstance(formats, dict):
        raise BriefingError(f"DataTable: formats is a dict of columns and formats such as {{'revenue': '{{:,.0f}}'}}, "
                            f"not {type(formats).__name__}.")
    _columns_named("formats", formats, df)
    for column, how in formats.items():
        if callable(how):
            continue
        if not isinstance(how, str) or [f for f in _fields(how, "format") if f not in ("", "0")] or not _fields(
            how, "format"
        ):
            raise BriefingError(
                f"DataTable: the format of {column!r} must be a format string with one {{}} for the value, "
                f"such as '{{:,.0f}}' or '€ {{:.2f}}', or a function; not {how!r}."
            )
    return dict(formats)


def _check_links(links: t.Any, df: pd.DataFrame) -> dict[str, str]:
    if not isinstance(links, dict):
        raise BriefingError(f"DataTable: links is a dict of columns and URL templates such as "
                            f"{{'doi': 'https://doi.org/{{}}'}}, not {type(links).__name__}.")
    _columns_named("links", links, df)
    for column, template in links.items():
        if not isinstance(template, str):
            raise BriefingError(f"DataTable: the link of {column!r} must be a URL template such as "
                                f"'https://doi.org/{{}}' or '{{url}}', not {template!r}.")
        named = [f for f in _fields(template, "link") if f not in ("", "0")]
        _columns_named(f"the link of {column!r}", named, df)
    return dict(links)


# ── public re-exports ─────────────────────────────────────────────────────────

__all__: list[str] = ["DataTable", "Plot", "Table"]
