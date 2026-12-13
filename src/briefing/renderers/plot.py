"""Plot block rendering — library-agnostic figure-to-HTML conversion.

Detection strategy
------------------
We use duck typing on the figure's module path rather than ``isinstance``
checks so that briefing never hard-imports any plotting library.  Only the
library actually used is imported at render time.

Library support summary
-----------------------
| Library    | Output   | Self-contained | Notes                              |
|------------|----------|----------------|------------------------------------|
| Matplotlib | SVG      | ✓ always       | Handles Figure and Axes objects    |
| Seaborn    | SVG      | ✓ always       | Via underlying Matplotlib figure   |
| Plotnine   | SVG      | ✓ always       | Via underlying Matplotlib figure   |
| Plotly     | HTML+JS  | ✓ if installed | plotlyjs embedded once per report  |
| Bokeh      | iframe   | ✓ always       | INLINE resources, base64 srcdoc    |
| Altair     | HTML+JS  | ✓ with         | Vega runtime embedded once per     |
|            |          | vl-convert     | report (briefing[altair])          |

Maps (#257)
-----------
Plotly's outline maps (``scattergeo``, ``choropleth``) draw from a TopoJSON file per scope
and resolution, which plotly.js downloads from cdn.plot.ly unless
``window.PlotlyGeoAssets.topojson[name]`` already holds it. :func:`scan_for_plots` lists
the files a report's maps need (``geo:world_110m``), and each is embedded once per page like
a chart runtime, from ``static/geo/`` (Natural Earth; ``tools/update_geo.py`` rebuilds them).
Tile maps (``scattermap``, ``*_mapbox``…) and Bokeh tile sources load their tiles from the
internet: ``Plot`` warns about them (:class:`~briefing.OnlineMapWarning`).
"""
from __future__ import annotations

import base64
import contextlib
import contextvars
import functools
import html as _html
import io
import re
import typing as t
from importlib.resources import files

from briefing._error import BriefingError, OnlineMapWarning
from briefing.renderers.inline import inline_markdown
from briefing.renderers.pack import UNPACK_JS, pack
from briefing.renderers.registry import IdGen
from briefing.renderers.script_json import script_json

if t.TYPE_CHECKING:
    from briefing.blocks.asset import Plot
    from briefing.blocks.base import Block

_SUPPORTED = {"altair", "bokeh", "matplotlib", "plotly"}


# ── detection ─────────────────────────────────────────────────────────────────


def detect_library(fig: t.Any) -> str:
    """Return the library name for *fig*, or raise :class:`~briefing.BriefingError`."""
    module = type(fig).__module__.split(".")[0]

    if module == "plotly":
        return "plotly"
    if module in ("altair",):
        return "altair"
    if module == "bokeh":
        return "bokeh"
    # matplotlib-compatible: matplotlib, seaborn FacetGrid, plotnine ggplot
    if hasattr(fig, "savefig") or hasattr(fig, "get_figure"):
        return "matplotlib"

    raise BriefingError(
        f"Unsupported figure type: {type(fig).__module__}.{type(fig).__qualname__!r}. "
        f"Supported libraries: {', '.join(sorted(_SUPPORTED))}."
    )


#: The oldest version of each chart library briefing renders (#40).
MIN_VERSIONS: dict[str, tuple[int, int]] = {"plotly": (5, 0), "altair": (5, 0), "bokeh": (3, 0), "matplotlib": (3, 7)}


def check_version(library: str) -> None:
    """Raise when the installed *library* is older than briefing supports, naming the version it needs."""
    from importlib.metadata import PackageNotFoundError, version

    if library not in MIN_VERSIONS:
        return
    try:
        installed = version(library)
    except PackageNotFoundError:  # a figure from a library pip doesn't know: nothing to compare
        return
    found = tuple(int(n) for n in re.findall(r"\d+", installed)[:2])
    needed = MIN_VERSIONS[library]
    if found < needed:
        raise BriefingError(
            f"briefing needs {library} {needed[0]}.{needed[1]} or newer; this is {installed}. "
            f"Upgrade it: pip install -U {library}"
        )


# ── tree scan (pre-pass) ──────────────────────────────────────────────────────


def scan_for_plots(root: Block) -> set[str]:
    """Walk *root* depth-first and return the set of libraries used in Plot blocks.

    It also holds the outline files their Plotly maps draw from, as ``geo:<name>``
    (``geo:world_110m``, #257): :func:`runtime_sources` embeds each once.
    """
    from briefing.blocks.asset import Plot as PlotBlock
    from briefing.blocks.base import ContainerBlock

    needed: set[str] = set()
    stack: list[Block] = [root]

    while stack:
        block = stack.pop()
        if isinstance(block, PlotBlock):
            # An unknown figure type is surfaced properly at render time.
            with contextlib.suppress(BriefingError):
                library = detect_library(block.figure)
                needed.add(library)
                if library == "plotly":
                    needed.update(GEO + name for name in geo_outlines(block.figure))
        if isinstance(block, ContainerBlock):
            stack.extend(block.blocks)

    return needed


# ── maps (#257) ───────────────────────────────────────────────────────────────

#: Plotly traces drawn on a geo subplot, whose outlines come from a TopoJSON file.
_GEO_TRACES = frozenset({"scattergeo", "choropleth"})
#: Plotly traces drawn over map tiles, which the browser loads from the internet.
_TILE_TRACES = frozenset({"scattermap", "densitymap", "choroplethmap",
                          "scattermapbox", "densitymapbox", "choroplethmapbox"})
#: How :func:`scan_for_plots` names an outline file a report needs: ``geo:world_110m``.
GEO = "geo:"
#: Scopes plotly.js knows that the vendored build has no file for: drawn from the world file,
#: which plotly.js clips to the scope's frame, as it does its own files.
_FROM_WORLD = ("antarctica", "oceania")


def geo_outlines(fig: t.Any) -> set[str]:
    """The outline files a Plotly figure's maps draw from, by the names plotly.js gives them.

    One per geo subplot a ``scattergeo`` or ``choropleth`` trace is on, from its ``scope`` and
    ``resolution`` (``world_110m``, ``north-america_50m``), and only those briefing ships.
    """
    used = {getattr(trace, "geo", None) or "geo"
            for trace in getattr(fig, "data", ()) if getattr(trace, "type", None) in _GEO_TRACES}
    if not used:
        return set()
    layout = fig.layout.to_plotly_json()
    template = ((layout.get("template") or {}).get("layout") or {}).get("geo") or {}
    names = set()
    for subplot in used:
        geo = layout.get(subplot) or {}
        scope = str(geo.get("scope") or template.get("scope") or "world").replace(" ", "-")
        resolution = int(geo.get("resolution") or template.get("resolution") or 110)
        name = f"{scope}_{resolution}m"
        if _geo_file(name) is not None:
            names.add(name)
    return names


def _geo_file(name: str) -> t.Any:
    """The vendored file plotly.js's outline file *name* is drawn from, or ``None``."""
    scope, _, resolution = name.rpartition("_")
    entry = files("briefing") / "static" / "geo" / f"{'world' if scope in _FROM_WORLD else scope}_{resolution}.json"
    return entry if entry.is_file() else None


def _geo_global(name: str) -> str:
    return f"PlotlyGeoAssets.topojson.{name}"


@functools.cache
def _geo_source(name: str) -> str:
    """The script that puts the outline file *name* where plotly.js looks before downloading it."""
    topology = _geo_file(name).read_text(encoding="utf-8")
    return ("var assets = window.PlotlyGeoAssets || (window.PlotlyGeoAssets = {});\n"
            f'(assets.topojson || (assets.topojson = {{}}))["{name}"] = {topology};')


def online_map(fig: t.Any) -> str | None:
    """What in *fig* loads map tiles from the internet (``"Its scattermap trace"``), or ``None``."""
    module = type(fig).__module__
    if module.startswith("plotly"):
        kinds = sorted({str(trace.type) for trace in getattr(fig, "data", ())
                        if getattr(trace, "type", None) in _TILE_TRACES})
        if kinds:
            return f"Its {' and '.join(kinds)} trace{'s' if len(kinds) > 1 else ''}"
    elif module.startswith("bokeh") and any(type(r).__name__ == "TileRenderer" for r in getattr(fig, "renderers", ())):
        return "Its tile source"
    return None


def warn_online_map(fig: t.Any, stacklevel: int = 3) -> None:
    """Warn that *fig*'s map loads its tiles from the internet (#257), if it does."""
    what = online_map(fig)
    if what is None:
        return
    import warnings

    warnings.warn(OnlineMapWarning(
        f"This Plot's map loads its tiles from the internet when the report opens ({what.lower()}): offline it "
        "stays blank, and OpenStreetMap blocks the tiles of a report opened from a file. For a map that works "
        "offline, draw an outline map with Plotly's px.scatter_geo or px.choropleth: briefing embeds its outlines "
        "(countries, coastlines, US states; no streets)."), stacklevel=stacklevel)


# ── runtime JS (embedded once in <head>) ──────────────────────────────────────


def get_runtime_scripts(libraries: set[str], tagged: bool = False) -> str:
    """Return ``<script>`` tags to embed in ``<head>`` for *libraries*.

    Plotly and Altair (Vega) need a bundled runtime; other libraries either
    need no JS (Matplotlib/SVG) or embed their runtime per-figure (Bokeh/iframe).
    Each tag holds :func:`runtime_script`. *tagged* names each tag's global
    (``data-bf-runtime="Plotly"``), so the copy-embed button can put it into a
    copied fragment as it is (#124).
    """
    return "\n".join(
        f'<script data-bf-runtime="{defined}">{runtime_script(defined, source)}</script>'
        if tagged else f"<script>{runtime_script(defined, source)}</script>"
        for defined, source in runtime_sources(libraries)
    )


@functools.cache
def packed_runtime(source: str) -> tuple[str, int]:
    """A chart runtime packed for ``briefingUnpack`` (#38), inside a function that hides
    RequireJS's ``define`` (and CommonJS's ``module``/``exports``) from it, so it defines its
    global even on a page that loads RequireJS (a notebook, a docs site)."""
    return pack(f"(function (define, module, exports) {{\n{source}\n}}).call(window);")


def runtime_script(defined: str, source: str) -> str:
    """The text of the ``<script>`` that defines a chart runtime's global, once per page (#38).

    It carries ``unpack.js`` and the runtime packed (about 40 % of its size); as it runs, it
    unpacks the runtime and puts it in a ``<script>`` right after itself, which runs at once,
    before any chart below it. Reports, fragments and copy-embed copies all use this text.
    """
    data, size = packed_runtime(source)
    return (
        f"{UNPACK_JS}\n"
        f"if (!{_defined(defined)}) (function (script, here) {{\n"
        f'  script.text = window.briefingUnpack("{data}", {size});\n'
        "  if (here && here.parentNode) here.parentNode.insertBefore(script, here.nextSibling);\n"
        "  else document.head.appendChild(script);\n"
        "})(document.createElement('script'), document.currentScript);"
    )


def _defined(defined: str) -> str:
    """The test that the global *defined* names is there: ``window.Plotly``, or each step of a path."""
    if "." not in defined:
        return f"window.{defined}"
    steps = ["window" + "".join(f'["{part}"]' for part in defined.split(".")[: i + 1])
             for i in range(defined.count(".") + 1)]
    return f"({' && '.join(steps)})"


#: The global each library's runtime defines.
_GLOBALS = {"plotly": "Plotly", "altair": "vegaEmbed"}


def runtime_sources(libraries: set[str]) -> list[tuple[str, str]]:
    """The chart runtimes *libraries* need, as (the global each one defines, its source).

    Map outlines (``geo:world_110m``, #257) come after the runtimes, one each.
    """
    sources: list[tuple[str, str]] = []
    if "plotly" in libraries:
        sources.append(("Plotly", _plotlyjs()))
    if "altair" in libraries:
        vega = _vega_bundle()
        if vega is not None:  # without it, each Altair chart renders an install hint
            sources.append(("vegaEmbed", vega))
    for need in sorted(n for n in libraries if n.startswith(GEO)):
        sources.append((_geo_global(need.removeprefix(GEO)), _geo_source(need.removeprefix(GEO))))
    return sources


def runtime_globals(libraries: set[str]) -> list[str]:
    """The globals :func:`runtime_sources` would define for *libraries*, without loading them, sorted."""
    names = [_GLOBALS[lib] for lib in libraries if lib in _GLOBALS]
    names += [_geo_global(n.removeprefix(GEO)) for n in libraries if n.startswith(GEO)]
    return sorted(names)


_ALTAIR_INSTALL_HINT = (
    "Altair charts need vl-convert-python to embed the Vega runtime offline. "
    "Install it with: pip install briefing[altair]"
)


@functools.cache
def _vega_bundle() -> str | None:
    """Vega, Vega-Lite and vega-embed as one script (it sets ``window.vegaEmbed``), or ``None``.

    The bundle comes from vl-convert-python, the package Altair's own inline
    HTML export uses, matched to the installed Altair's Vega-Lite version.
    """
    try:
        import vl_convert
    except ImportError:
        return None
    try:
        from altair.utils._importers import vl_version_for_vl_convert

        version: str | None = vl_version_for_vl_convert()
    except Exception:  # private helper; fall back to vl-convert's default Vega-Lite
        version = None
    return vl_convert.javascript_bundle(_VEGA_GLOBALS, vl_version=version)


#: Bundled after the libraries: exposes them to report.js as globals.
_VEGA_GLOBALS = "window.vegaEmbed = vegaEmbed; window.vegaLite = vegaLite; window.vega = vega;"


def _plotlyjs() -> str:
    try:
        from plotly.offline import get_plotlyjs

        return str(get_plotlyjs())
    except ImportError as exc:
        raise BriefingError(
            "plotly is not installed. Run: pip install plotly"
        ) from exc


# ── per-library renderers ─────────────────────────────────────────────────────


def _render_matplotlib(fig: t.Any, responsive: bool, salt: str, scoped: bool = False) -> str:
    import matplotlib

    # Accept both Figure and Axes-like objects (seaborn, plotnine, etc.)
    actual = fig.get_figure() if (hasattr(fig, "get_figure") and not hasattr(fig, "savefig")) else fig

    # A salt from the render's IdGen (instead of a random one) and no date
    # metadata keep the SVG byte-identical from one render to the next.
    buf = io.StringIO()
    with matplotlib.rc_context({"svg.hashsalt": salt}):
        actual.savefig(buf, format="svg", bbox_inches="tight", metadata={"Date": None})
    svg = buf.getvalue()
    buf.close()

    # Strip XML / DOCTYPE preamble — keep only the <svg> element
    if "<svg" in svg:
        svg = svg[svg.index("<svg"):]

    svg = _scope_svg_ids(svg, prefix=f"{salt}-")
    if scoped:
        # An inline SVG's <style> applies to the whole page. With prefixed ids (a fragment, #122,
        # or a report whose parts can be copied, #124) it applies to this SVG only, by its id.
        from briefing.renderers.css_scope import scope_css

        svg = svg.replace("<svg", f'<svg id="{salt}"', 1)
        svg = _SVG_STYLE.sub(lambda m: f"{m.group(1)}{scope_css(m.group(2), root=f'#{salt}')}{m.group(3)}", svg)

    if responsive:
        # Matplotlib 3.10+ escapes quotes inside SVG attributes (width=\"500pt\")
        svg = re.sub(r'(<svg\b[^>]*?)\s+width=\\?"[^"\\]*\\?"', r'\1 width="100%"', svg, count=1)
        svg = re.sub(r'(<svg\b[^>]*?)\s+height=\\?"[^"\\]*\\?"', r'\1', svg, count=1)

    return svg


_SVG_ID = re.compile(r'(?<![\w-])id="([^"]+)"')
_SVG_STYLE = re.compile(r"(<style\b[^>]*>)(.*?)(</style>)", re.S)
_SVG_URL_REF = re.compile(r"url\(#([^)\s]+)\)")
_SVG_HREF_REF = re.compile(r'((?:xlink:)?href)="#([^"]+)"')


def _scope_svg_ids(svg: str, prefix: str) -> str:
    """Prefix every id in *svg*, and every reference to it, with *prefix*.

    Matplotlib names its groups ``figure_1``, ``axes_1``… and its glyphs
    ``DejaVuSans-48`` in every figure; inlined side by side, two figures would
    share those ids and their references could resolve into the other one.
    """
    ids = set(_SVG_ID.findall(svg))
    if not ids:
        return svg
    svg = _SVG_ID.sub(lambda m: f'id="{prefix}{m.group(1)}"', svg)
    svg = _SVG_URL_REF.sub(lambda m: f"url(#{prefix}{m.group(1)})" if m.group(1) in ids else m.group(0), svg)
    return _SVG_HREF_REF.sub(
        lambda m: f'{m.group(1)}="#{prefix}{m.group(2)}"' if m.group(2) in ids else m.group(0), svg
    )


# ── slide sizes (#308) ───────────────────────────────────────────────────────

#: Plotly font sizes on a 1280 × 720 slide, in CSS pixels: ticks and legend, then axis titles.
SLIDE_FONT_SIZE = 14
SLIDE_AXIS_TITLE_SIZE = 16

_ON_SLIDE: contextvars.ContextVar[bool] = contextvars.ContextVar("briefing_plot_on_slide", default=False)


@contextlib.contextmanager
def on_slide() -> t.Iterator[None]:
    """Draw the charts rendered inside it at slide sizes (a deck's slides, #308)."""
    token = _ON_SLIDE.set(True)
    try:
        yield
    finally:
        _ON_SLIDE.reset(token)


def slide_sized(fig: t.Any) -> t.Any:
    """A copy of the Plotly figure *fig* with fonts that read on a slide: ticks and legend at
    :data:`SLIDE_FONT_SIZE`, axis titles at :data:`SLIDE_AXIS_TITLE_SIZE`; each only where neither
    the figure nor its template sets a size of its own."""
    import plotly.graph_objects as go

    fig = go.Figure(fig)
    template = fig.layout.template.layout if fig.layout.template else None

    def unset(own: t.Any, path: tuple[str, ...]) -> bool:
        if own is not None:
            return False
        value: t.Any = template
        for key in path:
            value = getattr(value, key, None) if value is not None else None
        return value is None

    if unset(fig.layout.font.size, ("font", "size")):
        fig.update_layout(font_size=SLIDE_FONT_SIZE)
    for kind, axes in (("xaxis", fig.select_xaxes()), ("yaxis", fig.select_yaxes())):
        for axis in axes:
            if unset(axis.title.font.size, (kind, "title", "font", "size")):
                axis.title.font.size = SLIDE_AXIS_TITLE_SIZE
    return fig


def _render_plotly(fig: t.Any, responsive: bool, div_id: str) -> str:
    try:
        import plotly.io as pio
    except ImportError as exc:
        raise BriefingError("plotly is not installed. Run: pip install plotly") from exc

    if _ON_SLIDE.get():
        fig = slide_sized(fig)

    return str(
        pio.to_html(
            fig,
            full_html=False,
            include_plotlyjs=False,  # already embedded in <head> via get_runtime_scripts()
            config={"responsive": responsive},
            div_id=div_id,  # Plotly's default is a random uuid
        )
    )


def _render_altair(fig: t.Any, responsive: bool, div_id: str) -> str:
    try:
        import altair as alt  # noqa: F401
    except ImportError as exc:
        raise BriefingError("altair is not installed. Run: pip install altair") from exc
    if _vega_bundle() is None:
        raise BriefingError(_ALTAIR_INSTALL_HINT)

    if responsive:
        with contextlib.suppress(Exception):
            fig = fig.properties(width="container")

    # Drawn in the page by report.js with the Vega runtime embedded in <head>.
    return (
        f'<div class="bf-altair" id="{div_id}"></div>'
        f'<script type="application/json" class="bf-altair__spec">{script_json(fig.to_dict())}</script>'
    )


def _render_bokeh(fig: t.Any) -> str:
    try:
        from bokeh.embed import file_html
        from bokeh.resources import INLINE
    except ImportError as exc:
        raise BriefingError("bokeh is not installed. Run: pip install bokeh") from exc

    full_html = file_html(fig, resources=INLINE)
    b64 = base64.b64encode(full_html.encode("utf-8")).decode("ascii")
    return (
        f'<iframe src="data:text/html;base64,{b64}" '
        f'width="100%" height="500" style="border:none;" title="Bokeh chart" '
        f'loading="lazy"></iframe>'
    )


# ── public render entry ───────────────────────────────────────────────────────


def render_figure(block: Plot, idgen: IdGen | None = None) -> str:
    """Render a :class:`~briefing.Plot` block to a self-contained HTML fragment.

    *idgen* is the render pass's id generator; chart ids and salts come from it
    so the output is deterministic and unique within the report.
    """
    idgen = idgen or IdGen()
    fig = block.figure

    # Normalise Axes → Figure for matplotlib-compatible objects
    if hasattr(fig, "get_figure") and not hasattr(fig, "savefig"):
        fig = fig.get_figure()

    try:
        lib = detect_library(fig)
        check_version(lib)
    except BriefingError as exc:
        return (
            f'<div class="bf-placeholder">'
            f"⚠ {_html.escape(str(exc))}"
            f"</div>"
        )

    try:
        if lib == "matplotlib":
            inner = _render_matplotlib(fig, block.responsive, salt=idgen.next("mpl"), scoped=bool(idgen.prefix))
        elif lib == "plotly":
            inner = _render_plotly(fig, block.responsive, div_id=idgen.next("plotly"))
        elif lib == "altair":
            inner = _render_altair(fig, block.responsive, div_id=idgen.next("altair"))
        elif lib == "bokeh":
            inner = _render_bokeh(fig)
        else:
            inner = f'<div class="bf-placeholder">Unknown library: {lib}</div>'
    except BriefingError as exc:
        return f'<div class="bf-placeholder">⚠ {_html.escape(str(exc))}</div>'

    caption_html = (
        f'<figcaption class="bf-plot__caption">{inline_markdown(block.caption)}</figcaption>'
        if block.caption
        else ""
    )
    return f'<figure class="bf-block bf-plot">{inner}{caption_html}</figure>'


__all__ = [
    "MIN_VERSIONS", "check_version", "detect_library", "geo_outlines", "get_runtime_scripts",
    "online_map", "render_figure", "runtime_globals", "scan_for_plots", "warn_online_map",
]
