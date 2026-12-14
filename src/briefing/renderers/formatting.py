"""Formatting and theming configuration for briefing reports."""
from __future__ import annotations

import math
import typing as t
from collections.abc import Sequence
from dataclasses import dataclass, field
from enum import StrEnum

from briefing._error import BriefingError


class Width(StrEnum):
    """Content width of a report; :class:`Formatting` also accepts any CSS width.

    Example::

        bf.Formatting(width=bf.Width.NARROW)  # or width="narrow", or width="60rem"
    """

    NARROW = "narrow"   # max-width: 48rem  (768px)
    MEDIUM = "medium"   # max-width: 75rem  (1200px)
    FULL = "full"       # max-width: 100%


class TextAlignment(StrEnum):
    """Paragraph alignment in ``Text`` blocks.

    Example::

        bf.Formatting(text_alignment=bf.TextAlignment.JUSTIFY)
    """

    LEFT = "left"
    CENTER = "center"
    RIGHT = "right"
    JUSTIFY = "justify"


_WIDTH_CSS: dict[Width, str] = {
    Width.NARROW: "48rem",
    Width.MEDIUM: "75rem",
    Width.FULL: "100%",
}


def _rgb_triplet(color: str) -> str:
    """``"#0f172a"`` → ``"15, 23, 42"``, for ``rgba(var(--bf-bg-rgb), a)`` veils (Banner)."""
    import re
    import warnings

    c = color.strip()
    hexes = re.fullmatch(r"#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})", c)
    if hexes:
        h = hexes.group(1)
        h = "".join(ch * 2 for ch in h) if len(h) == 3 else h
        return f"{int(h[0:2], 16)}, {int(h[2:4], 16)}, {int(h[4:6], 16)}"
    rgb = re.fullmatch(r"rgba?\(\s*(\d+)[\s,]+(\d+)[\s,]+(\d+).*\)", c)
    if rgb:
        return ", ".join(rgb.groups())
    warnings.warn(f"Formatting: bg_color {color!r} isn't a hex or rgb() colour; banner veils use white.", stacklevel=3)
    return "255, 255, 255"


@dataclass
class Formatting:
    """Controls the visual theme of a briefing report.

    All values are injected as CSS custom properties on ``:root``.  The full
    set of tokens maps to every visual decision in the built-in stylesheet —
    colours, typography, spacing and shape.

    Quick start — built-in presets::

        bf.save(blocks, "dark.html",      formatting=bf.Formatting.dark())
        bf.save(blocks, "corp.html",      formatting=bf.Formatting.corporate())
        bf.save(blocks, "minimal.html",   formatting=bf.Formatting.minimal())
        bf.save(blocks, "ocean.html",     formatting=bf.Formatting.ocean())

    Fine-tuning a preset::

        fmt = bf.Formatting.dark(accent_color="#f43f5e")
        bf.save(blocks, "out.html", formatting=fmt)

    Building from scratch::

        bf.save(
            blocks, "out.html",
            formatting=bf.Formatting(
                accent_color="#0369a1",
                bg_color="#f8fafc",
                surface_color="#e2e8f0",
                border_color="#cbd5e1",
                text_color="#0f172a",
                muted_color="#64748b",
                radius="0.25rem",
                width=bf.Width.NARROW,
            ),
        )

    Token reference
    ---------------
    ``accent_color``   — tab underlines, active borders, links, focus rings
    ``bg_color``       — page background
    ``text_color``     — body / heading text
    ``muted_color``    — labels, captions, axis text, icons
    ``border_color``   — table borders, card borders, dividers
    ``surface_color``  — card / table-header / code-block backgrounds
    ``up_color``       — a BigNumber's ▲, ``"up"`` chips and accents
    ``down_color``     — a BigNumber's ▼, ``"down"`` chips and accents
    ``font``           — CSS font-family stack
    ``radius``         — border-radius applied to cards, badges, buttons
    ``width``          — report container max-width (NARROW / MEDIUM / FULL or CSS value)
    ``text_alignment`` — paragraph text alignment
    ``palette``        — the colours charts draw their series in, in order
    ``cover``          — a deck's cover, closing and section slides: ``"accent"`` or ``"quiet"``

    Built-in looks by name — sixteen presets, listed by :meth:`presets`::

        bf.Formatting.preset("dungeon-ledger")

    Args:
        accent_color: Tab underlines, active borders, links and focus rings.
        bg_color: Page background (hex or ``rgb()``; banner veils use it).
        text_color: Body and heading text.
        muted_color: Labels, captions, axis text and icons.
        border_color: Table, card and divider borders.
        surface_color: Card, table-header and code-block backgrounds.
        up_color: Things that went up: a BigNumber's ▲, and ``"up"`` chips and accents.
        down_color: Things that went down: a BigNumber's ▼, and ``"down"`` chips and accents.
        font: CSS ``font-family`` stack.
        radius: Corner radius of cards, badges and buttons.
        width: Content width: a :class:`Width` (``NARROW``, ``MEDIUM``, ``FULL``) or a CSS value.
        text_alignment: Paragraph alignment in ``Text`` blocks (a :class:`TextAlignment`).
        palette: The colours charts draw their series in, in order (hex): what
            :meth:`plotly_template`, :meth:`mpl_style` and a Markdown file's charts use. Without
            it, :meth:`categorical` derives them from the accent.
        cover: A deck's cover, closing and section slides: ``"accent"`` fills them with the
            accent colour; ``"quiet"`` keeps the page's background, the title in the text colour
            under an accent rule and the section's number in the accent.
    """

    # ── primary colours ───────────────────────────────────────────────────────
    accent_color: str = "#4F46E5"
    bg_color: str = "#ffffff"
    text_color: str = "#111827"
    muted_color: str = "#6b7280"
    border_color: str = "#e5e7eb"
    surface_color: str = "#f9fafb"
    up_color: str = "#16a34a"
    down_color: str = "#dc2626"

    # ── typography & shape ────────────────────────────────────────────────────
    #: Fonts every system has (#28): each preset's stack names a font from macOS, Windows and
    #: Linux before its generic family, so a preset looks the same to every reader.
    font: str = "system-ui, -apple-system, 'Segoe UI', Roboto, 'Noto Sans', 'Liberation Sans', Arial, sans-serif"
    radius: str = "0.5rem"

    # ── layout ────────────────────────────────────────────────────────────────
    width: Width | str = Width.MEDIUM
    text_alignment: TextAlignment | str = TextAlignment.LEFT

    # ── charts and decks (#350) ───────────────────────────────────────────────
    palette: t.Sequence[str] | None = field(default=None)  # a tuple once built
    cover: str = "accent"

    def __post_init__(self) -> None:
        from briefing import color

        if self.palette is not None:
            if isinstance(self.palette, str) or not isinstance(self.palette, Sequence) or not self.palette:
                raise BriefingError(f"Formatting: palette is a list of hex colours, such as ['#a8452c', '#2a9d8f'], "
                                    f"not {self.palette!r}.")
            self.palette = tuple(color.check_hex(c, "Formatting: palette: each colour") for c in self.palette)
        if self.cover not in COVERS:
            raise BriefingError(f"Formatting: cover is {' or '.join(map(repr, COVERS))}, not {self.cover!r}.")

    # ── helpers ───────────────────────────────────────────────────────────────

    def to_css_vars(self, selector: str = ":root") -> str:
        """Render the theme as a CSS rule that sets the ``--bf-*`` variables.

        Args:
            selector: The CSS selector the variables are set on. ``:root`` themes the
                whole page; an element's selector (``#revenue``) themes only that element,
                so outputs with different themes can share a page.

        Example::

            bf.Formatting.dark().to_css_vars("#revenue")  # a "#revenue { --bf-bg: ...; }" rule
        """
        try:
            w = _WIDTH_CSS[Width(self.width)]
        except ValueError:
            w = self.width  # caller passed a raw CSS value like "60rem"
        return (
            f"{selector} {{\n"
            f"  --bf-bg:         {self.bg_color};\n"
            f"  --bf-bg-rgb:     {_rgb_triplet(self.bg_color)};\n"
            f"  --bf-accent:     {self.accent_color};\n"
            f"  --bf-font:       {self.font};\n"
            f"  --bf-max-width:  {w};\n"
            f"  --bf-text-align: {self.text_alignment};\n"
            f"  --bf-text:       {self.text_color};\n"
            f"  --bf-muted:      {self.muted_color};\n"
            f"  --bf-border:     {self.border_color};\n"
            f"  --bf-surface:    {self.surface_color};\n"
            f"  --bf-up:         {self.up_color};\n"
            f"  --bf-down:       {self.down_color};\n"
            f"  --bf-radius:     {self.radius};\n"
            "}\n"
        )

    # ── built-in presets ──────────────────────────────────────────────────────

    # ── charts that follow the theme (#39) ────────────────────────────────────

    #: Seven hues for light pages and seven for dark ones, chosen to stay apart for normal vision,
    #: protanopia and deuteranopia, with 3:1 contrast against a white (or slate) page.
    CATEGORICAL_LIGHT: t.ClassVar[tuple[str, ...]] = (
        "#005b8b", "#ee5e23", "#00a16e", "#b56ae7", "#9f0051", "#a44d00", "#6c4bcc")
    CATEGORICAL_DARK: t.ClassVar[tuple[str, ...]] = (
        "#00c3fc", "#ee5e23", "#4ca77b", "#a670f3", "#fcdf00", "#ff89bf", "#ffa10e")

    def categorical(self) -> list[str]:
        """The theme's categorical palette: its ``palette`` when it has one (#350); else its
        accent, then the hues that stay apart from it.

        Example::

            px.bar(df, x="region", y="sales", color="channel",
                   color_discrete_sequence=bf.Formatting.dark().categorical())
        """
        from briefing import color

        if self.palette:
            return list(self.palette)
        dark = color.lightness(color.check_hex(self.bg_color, "bg_color")) < 0.5
        base = self.CATEGORICAL_DARK if dark else self.CATEGORICAL_LIGHT
        accent = color.check_hex(self.accent_color, "accent_color")

        def apart(a: str, b: str) -> bool:
            return color.distance(a, b) >= 14 and all(
                color.distance(color.simulate(a, k), color.simulate(b, k)) >= 10
                for k in ("protanopia", "deuteranopia"))

        return [accent, *(c for c in base if apart(accent, c))]

    def _palette(self, palette: t.Any) -> list[str]:
        from briefing import color
        from briefing.scale import Scale

        if palette is None:
            return self.categorical()
        if isinstance(palette, Scale):
            return list(palette.colors)
        if isinstance(palette, str) or not isinstance(palette, Sequence) or not palette:
            raise BriefingError(f"palette is a bf.Scale or a list of hex colours, not {palette!r}.")
        return [color.check_hex(c, "palette: each colour") for c in palette]

    def plotly_template(self, palette: t.Any = None) -> t.Any:
        """A Plotly template in the report's theme: its font, text and border colours, see-through
        backgrounds, and ``palette`` (else the theme's own, :meth:`categorical`) as the colours of
        the traces.

        Args:
            palette: A :class:`~briefing.Scale` (a named palette) or a list of hex colours.

        Example::

            fmt = bf.Formatting.dark()
            fig = px.line(df, x="day", y="sales", color="region", template=fmt.plotly_template())
        """
        import plotly.graph_objects as go
        import plotly.io as pio

        axis = {"gridcolor": self.border_color, "linecolor": self.border_color,
                "zerolinecolor": self.border_color, "tickcolor": self.border_color}
        template = go.layout.Template(pio.templates["plotly_white"])
        template.layout.update(
            font={"family": self.font, "color": self.text_color},
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            colorway=self._palette(palette), xaxis=axis, yaxis=axis,
            hoverlabel={"bgcolor": self.surface_color, "bordercolor": self.border_color,
                        "font": {"family": self.font, "color": self.text_color}},
            legend={"bgcolor": "rgba(0,0,0,0)"},
        )
        return template

    def mpl_style(self, palette: t.Any = None) -> dict[str, t.Any]:
        """Matplotlib settings in the report's theme, for ``plt.rc_context(...)`` or ``plt.style.use(...)``.

        Args:
            palette: A :class:`~briefing.Scale` (a named palette) or a list of hex colours.

        Example::

            with plt.rc_context(bf.Formatting.dark().mpl_style()):
                fig, ax = plt.subplots()
        """
        from cycler import cycler

        families = [f.strip().strip("'\"") for f in self.font.split(",")]
        generic = "serif" if families[-1] == "serif" else "sans-serif"
        named = [f for f in families if f not in ("serif", "sans-serif", "system-ui", "-apple-system")]
        text, border = self.text_color, self.border_color
        fallback = "DejaVu Serif" if generic == "serif" else "DejaVu Sans"  # Matplotlib's own, always there
        return {
            "font.family": generic, f"font.{generic}": [*named, fallback],
            "text.color": text, "axes.labelcolor": text, "axes.titlecolor": text,
            "xtick.color": text, "ytick.color": text, "axes.edgecolor": border, "grid.color": border,
            "figure.facecolor": "none", "axes.facecolor": "none", "savefig.facecolor": "none",
            "legend.frameon": False, "axes.prop_cycle": cycler(color=self._palette(palette)),
        }

    @classmethod
    def from_accent(cls, accent: str, dark: bool = False, **overrides: t.Any) -> Formatting:
        """A whole theme from one brand colour (#179).

        The background, surfaces, borders and text are neutrals tinted a little toward the
        accent's hue; the accent keeps its hue, its lightness moved until it reads as a
        link (4.5:1 against the background). Text reaches 7:1 and muted text 4.5:1.

        Args:
            accent: The brand colour, as hex.
            dark: A near-black page instead of a near-white one.
            **overrides: Any token to set by hand, as for the presets.

        Example::

            bf.Formatting.from_accent("#f5479a", dark=True)
        """
        from briefing import color

        lightness, a, b = color.to_oklab(color.check_hex(accent, "Formatting.from_accent: accent"))
        chroma = math.hypot(a, b)
        da, db = (a / chroma, b / chroma) if chroma > 1e-6 else (0.0, 0.0)

        def tint(level: float, amount: float) -> str:
            return color.from_oklab((level, da * amount, db * amount))

        def reach(level: float, amount: float, against: str, ratio: float, step: float) -> str:
            """Move *level* by *step* until the tinted colour has *ratio* contrast against *against*."""
            for _ in range(200):
                candidate = tint(level, amount)
                if color.contrast(candidate, against) >= ratio:
                    return candidate
                level = min(1.0, max(0.0, level + step))
            return candidate

        if dark:
            bg, surface, border = tint(0.18, 0.012), tint(0.22, 0.015), tint(0.32, 0.018)
            text = reach(0.93, 0.008, bg, 7.0, 0.01)
            muted = reach(0.72, 0.014, bg, 4.5, 0.01)
            step = 0.01
        else:
            bg, surface, border = tint(0.995, 0.003), tint(0.975, 0.006), tint(0.91, 0.01)
            text = reach(0.24, 0.02, bg, 7.0, -0.01)
            muted = reach(0.54, 0.02, bg, 4.5, -0.01)
            step = -0.01
        level = lightness
        brand = color.from_oklab((level, a, b))
        for _ in range(200):  # same hue and chroma, lighter or darker until it reads as a link
            if color.contrast(brand, bg) >= 4.5:
                break
            level = min(1.0, max(0.0, level + step))
            brand = color.from_oklab((level, a, b))
        return cls(**{
            "bg_color": bg, "surface_color": surface, "border_color": border,
            "text_color": text, "muted_color": muted, "accent_color": brand,
            **overrides,
        })

    @classmethod
    def preset(cls, name: str, **overrides: t.Any) -> Formatting:
        """A built-in look by its name (#350), as theme files and ``--theme`` name it.

        Args:
            name: The preset's name, as :meth:`presets` lists them: ``"dark"``,
                ``"dungeon-ledger"``… (``"default"`` is briefing's own look).
            **overrides: Any token to set by hand.

        Example::

            bf.Formatting.preset("afterglow-night", radius="0")
        """
        if name == "default":
            return cls(**overrides)
        if name in _CLASSIC:
            return t.cast(Formatting, getattr(cls, name)(**overrides))
        if name not in _LOOKS:
            raise BriefingError(f"There is no preset {name!r}. Pass one of: {', '.join(PRESET_NAMES)}.")
        return cls(**{**_LOOKS[name], **overrides})

    @classmethod
    def presets(cls) -> list[Preset]:
        """Every built-in look (#350): its name, its mood in a line, and whether its page is dark.

        Example::

            [p.name for p in bf.Formatting.presets() if p.dark]
        """
        from briefing import color

        return [Preset(name, _MOODS[name], color.lightness(cls.preset(name).bg_color) < 0.5)
                for name in PRESET_NAMES]

    @classmethod
    def dark(cls, **overrides: t.Any) -> Formatting:
        """Slate dark theme — easy on the eyes, great for dashboards."""
        return cls(**{
            "bg_color": "#0f172a", "surface_color": "#1e293b",
            "border_color": "#334155", "text_color": "#e2e8f0",
            "muted_color": "#94a3b8", "accent_color": "#818cf8",
            "up_color": "#3ab95f",  # lighter than the default green, so it stays apart from red for every reader
            **overrides,
        })

    @classmethod
    def corporate(cls, **overrides: t.Any) -> Formatting:
        """Clean blue corporate style — neutral tones, blue accent."""
        return cls(**{
            "bg_color": "#f8fafc", "surface_color": "#f1f5f9",
            "border_color": "#e2e8f0", "text_color": "#0f172a",
            "muted_color": "#617188", "accent_color": "#0369a1",
            "down_color": "#c30008",  # darker than the default red: apart from green for every reader
            "radius": "0.25rem",
            "font": "'Helvetica Neue', Helvetica, Arial, 'Nimbus Sans', 'Liberation Sans', sans-serif",
            **overrides,
        })

    @classmethod
    def minimal(cls, **overrides: t.Any) -> Formatting:
        """Ultra-clean minimal style — white space, black text, hairline borders."""
        return cls(**{
            "bg_color": "#ffffff", "surface_color": "#fafafa",
            "border_color": "#d4d4d4", "text_color": "#171717",
            "muted_color": "#737373", "accent_color": "#171717",
            "up_color": "#1da64d", "down_color": "#c6000d",
            "radius": "0.125rem",
            "font": "Avenir, 'Avenir Next', Corbel, 'URW Gothic', 'URW Gothic L', sans-serif",
            **overrides,
        })

    @classmethod
    def ocean(cls, **overrides: t.Any) -> Formatting:
        """Deep teal ocean theme — rich mid-dark, emerald accent."""
        return cls(**{
            "bg_color": "#0d2137", "surface_color": "#112d45",
            "border_color": "#1e4060", "text_color": "#e0f2fe",
            "muted_color": "#7ab8d4", "accent_color": "#10b981",
            "up_color": "#3ebd62", "down_color": "#e02b29",
            "font": "Seravek, 'Gill Sans Nova', Calibri, Ubuntu, 'DejaVu Sans', sans-serif",
            **overrides,
        })

    @classmethod
    def warm(cls, **overrides: t.Any) -> Formatting:
        """Warm sand theme — cream backgrounds, amber accent."""
        return cls(**{
            "bg_color": "#fefce8", "surface_color": "#fef9c3",
            "border_color": "#fde68a", "text_color": "#1c1917",
            "muted_color": "#77706b", "accent_color": "#b45309",
            "down_color": "#c30008",
            "font": "Charter, 'Bitstream Charter', 'Sitka Text', Cambria, Georgia, 'DejaVu Serif', serif",
            **overrides,
        })


#: What a deck's cover, closing and section slides can be: filled with the accent, or quiet (#350).
COVERS: tuple[str, ...] = ("accent", "quiet")


@dataclass(frozen=True)
class Preset:
    """A built-in look, as :meth:`Formatting.presets` lists it.

    Args:
        name: Its name, for :meth:`Formatting.preset`, a theme file's ``"preset"`` and ``--theme``.
        mood: What it looks like, in a line.
        dark: Whether its page is dark.
    """

    name: str
    mood: str
    dark: bool


#: The first five presets, each also a class method (Formatting.dark()…).
_CLASSIC: tuple[str, ...] = ("dark", "corporate", "minimal", "ocean", "warm")

#: Each preset's mood, in a line: what the docs, ``theme --list`` and skills show.
_MOODS: dict[str, str] = {
    "dark": "Slate at night: easy on the eyes, an indigo accent",
    "corporate": "Clean and neutral: cool greys, a blue accent",
    "minimal": "White space, black text, hairline borders",
    "ocean": "Deep teal water, an emerald accent",
    "warm": "Cream paper, an amber accent, serif",
    "afterglow": "Warm sand at sunset, glowing teal light, an indigo night",
    "afterglow-night": "The same, after dark: indigo, embers, glyph glow",
    "dungeon-ledger": "Dark-fantasy ledger: parchment, oxblood, brass, serif",
    "neon-arcade": "Arcade at night: magenta, cyan, mono type, no corners",
    "orbital-hud": "Sci-fi HUD: deep navy, cyan, condensed type, sharp",
    "pixel-meadow": "Cozy farm: cream, leaf green, round corners",
    "frostbound": "Survival in the cold: ice, slate, quiet blue",
    "ink-and-vermilion": "Martial-arts epic: rice paper, ink, seal red",
    "pit-lane": "Race telemetry: carbon, signal orange, full width",
    "handheld": "Pocket console: olive greens, mono type, no corners",
    "close-quarters": "Tactical night: near-black, signal red, pale steel, condensed and sharp",
}

_OPTIMA = "Optima, Candara, 'Segoe UI', 'Noto Sans', sans-serif"
_MONO = "Menlo, Consolas, 'DejaVu Sans Mono', monospace"

#: The presets designed on 13 Dec 2026 (#350), as tokens. Each passes bf.color.check (its palette
#: and its up/down pair) and keeps text, muted text and the accent at 4.5:1 on the background and
#: the surface (tests/test_presets.py). Three accents were darkened a shade (OKLab distance 1 or
#: less) to reach 4.5:1 on the surface: pixel-meadow, frostbound and ink-and-vermilion.
_LOOKS: dict[str, dict[str, t.Any]] = {
    # Inspired by: thatgamecompany, the art of Journey (2012) and Sky: Children of the Light (2019):
    #   desert dunes at sunset, a deep red cloth, glowing glyph light, pastel cloud kingdoms, candle gold.
    #   Palette family and mood only; no logo, font, name or symbol is taken from the games.
    "afterglow": {
        "bg_color": "#fbf6ee", "surface_color": "#f4e9d8", "border_color": "#e8d6bb", "text_color": "#2a2340",
        "muted_color": "#6f6480", "accent_color": "#a8452c", "up_color": "#1d7471", "down_color": "#7a2440",
        "font": _OPTIMA, "radius": "0.75rem",
        "palette": ("#a8452c", "#2a9d8f", "#b07d1e", "#6a5ca8", "#2a2340"),
    },
    "afterglow-night": {
        "bg_color": "#16132a", "surface_color": "#211c3a", "border_color": "#342d55", "text_color": "#f3ecdf",
        "muted_color": "#b5aac6", "accent_color": "#e08a5a", "up_color": "#5fd3c6", "down_color": "#e0688a",
        "font": _OPTIMA, "radius": "0.75rem",
        "palette": ("#d9734a", "#8ee6dc", "#e8c36a", "#8b7bd6", "#f08aa6"), "cover": "quiet",
    },
    # The eight moods below are original: no single source.
    "dungeon-ledger": {
        "bg_color": "#f4ecd8", "surface_color": "#ebdfc4", "border_color": "#d6c6a3", "text_color": "#2b1d14",
        "muted_color": "#6b5a48", "accent_color": "#8b1e2d", "up_color": "#253f19", "down_color": "#b5401d",
        "font": "Charter, 'Bitstream Charter', 'Iowan Old Style', Georgia, serif", "radius": "0.125rem",
        "palette": ("#691722", "#366743", "#ac7c14", "#2c3f6b", "#1b110a"),
    },
    "neon-arcade": {
        "bg_color": "#0d0b1a", "surface_color": "#17142b", "border_color": "#2c2650", "text_color": "#f2efff",
        "muted_color": "#a39cc7", "accent_color": "#ff3ea5", "up_color": "#3ef2c2", "down_color": "#ff8a3d",
        "font": _MONO, "radius": "0",
        "palette": ("#ff3ea5", "#3ef2c2", "#ffe14d", "#8f7bff", "#ff8a3d"), "cover": "quiet",
    },
    "orbital-hud": {
        "bg_color": "#07131f", "surface_color": "#0d1f30", "border_color": "#1d3a52", "text_color": "#d8ecf7",
        "muted_color": "#7fa3b8", "accent_color": "#35d0ff", "up_color": "#5ce08a", "down_color": "#ff5c6c",
        "font": "Bahnschrift, 'DIN Alternate', 'Roboto Condensed', 'Arial Narrow', sans-serif", "radius": "0",
        "palette": ("#35d0ff", "#6de396", "#ffb624", "#ff23c0", "#dbeeff"), "cover": "quiet",
    },
    "pixel-meadow": {
        "bg_color": "#fbf6e9", "surface_color": "#f1ead3", "border_color": "#e2d6b5", "text_color": "#3a2f23",
        "muted_color": "#6e604c", "accent_color": "#3c772b", "up_color": "#1e3b16", "down_color": "#b04a2e",
        "font": "'Trebuchet MS', 'Segoe UI', 'Noto Sans', sans-serif", "radius": "0.9rem",
        "palette": ("#305c23", "#2f6fa8", "#c0632a", "#a3426e", "#3a2f23"),
    },
    "frostbound": {
        "bg_color": "#eef4f8", "surface_color": "#e1ebf2", "border_color": "#c9d7e2", "text_color": "#1b2b38",
        "muted_color": "#566b7c", "accent_color": "#2e6e9e", "up_color": "#113c32", "down_color": "#b8443a",
        "font": "system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif", "radius": "0.25rem",
        "palette": ("#2f6f9f", "#1a5b4d", "#c2622d", "#4b3d82", "#1b2b38"),
    },
    "ink-and-vermilion": {
        "bg_color": "#f7f3ea", "surface_color": "#efe8da", "border_color": "#ddd3c2", "text_color": "#161412",
        "muted_color": "#665e54", "accent_color": "#c0380f", "up_color": "#152f25", "down_color": "#9b2c2c",
        "font": "'Iowan Old Style', 'Palatino Linotype', Palatino, 'Book Antiqua', serif", "radius": "0",
        "palette": ("#af3410", "#161412", "#2f6b55", "#2f4f8a", "#b0862e"),
    },
    "pit-lane": {
        "bg_color": "#16181c", "surface_color": "#1f2227", "border_color": "#30343b", "text_color": "#eceff3",
        "muted_color": "#9aa1ab", "accent_color": "#ff6a13", "up_color": "#39d98a", "down_color": "#ff394c",
        "font": "'Helvetica Neue', Helvetica, Arial, sans-serif", "radius": "0.25rem", "width": "full",
        "palette": ("#ff6a13", "#39c2ff", "#39d98a", "#ebecef", "#ac5cfb"), "cover": "quiet",
    },
    "handheld": {
        "bg_color": "#e3ecc2", "surface_color": "#cfdca3", "border_color": "#a9bd78", "text_color": "#22301a",
        "muted_color": "#3f5129", "accent_color": "#2f4a1f", "up_color": "#172b0f", "down_color": "#7a3b1d",
        "font": _MONO, "radius": "0",
        "palette": ("#172b0f", "#5f8a2c", "#7a3b1d", "#2a4a6b"),
    },
    # Inspired by: Ubisoft, Tom Clancy's Rainbow Six Siege, its website (screenshot of 13 Dec 2026):
    #   near-black bars, the signal red-orange of its navigation, pale steel lettering, embers and smoke.
    #   Colours sampled from the page; no logo, font, name or symbol is taken from the game.
    "close-quarters": {
        "bg_color": "#0c0c12", "surface_color": "#15161e", "border_color": "#2a3036", "text_color": "#dde5ee",
        "muted_color": "#aebac6", "accent_color": "#fc3c2a", "up_color": "#7fb8e8", "down_color": "#fc3c2a",
        "font": "'Bahnschrift Condensed', Bahnschrift, 'DIN Condensed', 'Roboto Condensed', 'Arial Narrow', "
                "sans-serif",
        "radius": "0",
        "palette": ("#fc3c2a", "#ccd8e4", "#f0a070", "#5b8fc8"), "cover": "quiet",
    },
}

#: Every preset's name, in the order the docs and ``theme --list`` show them.
PRESET_NAMES: tuple[str, ...] = (*_CLASSIC, *_LOOKS)


__all__ = ["COVERS", "PRESET_NAMES", "Formatting", "Preset", "TextAlignment", "Width"]
