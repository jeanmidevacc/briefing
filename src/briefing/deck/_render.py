"""How a deck renders (#197): one HTML page of slides, every block drawn by its own renderer.

The slides sit on a stage drawn at :data:`WIDTH` × :data:`HEIGHT` and scaled to the window by
``static/deck.js``, which also moves between them, fits what overflows and opens the overview.
Without JavaScript the slides show one under another, at their full size.
"""
from __future__ import annotations

import base64
import html as _html
import re
import warnings
from collections.abc import Sequence

from briefing._error import BriefingError
from briefing._version import __version__
from briefing.blocks.banner import Banner
from briefing.blocks.base import Block, ContainerBlock
from briefing.blocks.layout import Briefing
from briefing.blocks.text import BigNumber, Text
from briefing.deck._blocks import Deck, Slide
from briefing.deck._slides import Agenda, Closing, Cover, KeyMessage, Section, agenda_sections, section_number
from briefing.renderers.formatting import Formatting
from briefing.renderers.html import (
    _CSS,
    _JS,
    _jinja_env,
    _load_static,
    block_scripts,
    footer_text,
    inputs_in_head,
    render_block,
    with_block_styles,
)
from briefing.renderers.inline import inline_markdown, inline_plain
from briefing.renderers.links import claim_slide_links
from briefing.renderers.plot import get_runtime_scripts, on_slide, runtime_script, runtime_sources, scan_for_plots
from briefing.renderers.registry import IdGen, iter_blocks, renderer_for
from briefing.renderers.size import Part, block_parts, runtime_label

#: The size every slide is drawn at, in CSS pixels (16:9); deck.js scales it to the window.
WIDTH, HEIGHT = 1280, 720
#: Above this many words of text, a slide is flagged: it reads best with less.
MAX_WORDS = 120

_DECK_CSS = _load_static("deck.css")
_DECK_JS = _load_static("deck.js")
_WORD = re.compile(r"[^\W_]+(?:['’-][^\W_]+)*")


def _one_line(block: Block) -> bool:
    """Whether *block* is a Text of one line: the context a big number may have beside it."""
    return isinstance(block, Text) and "\n" not in block.content.strip()


def _kind(slide: Slide) -> str:
    """The slide's extra class: a section slide (only a title), a title slide (only a Banner), a
    big number (a BigNumber alone, or with one line of text), or a slide whose content stays at
    the top (``align="top"``)."""
    if not slide.blocks:
        return " bf-slide--section"
    if len(slide.blocks) == 1 and isinstance(slide.blocks[0], Banner) and slide.title is None:
        return " bf-slide--banner"
    numbers = [block for block in slide.blocks if isinstance(block, BigNumber)]
    rest = [block for block in slide.blocks if not isinstance(block, BigNumber)]
    big = " bf-slide--number" if len(numbers) == 1 and len(rest) <= 1 and all(map(_one_line, rest)) else ""
    return big + (" bf-slide--top" if slide.align == "top" else "")


def _data_url(data: bytes, mime: str) -> str:
    return f"data:{mime};base64,{base64.b64encode(data).decode('ascii')}"


def _p(cls: str, html: str | None) -> str:
    return f'<p class="{cls}">{html}</p>' if html else ""


def _cover(slide: Cover | Closing) -> tuple[str, str]:
    """A cover or a closing slide: its classes, and what it holds."""
    picture = ""
    classes = " bf-slide--cover" + (" bf-slide--closing" if isinstance(slide, Closing) else "")
    if slide.image is not None and slide.image_mime is not None:
        classes += " bf-slide--image"
        picture = (f'<div class="bf-cover__image" aria-hidden="true" '
                   f'style="background-image: url(\'{_data_url(slide.image, slide.image_mime)}\')"></div>')
    logo = ""
    if slide.logo is not None and slide.logo_mime is not None:
        logo = f'<img class="bf-cover__logo" src="{_data_url(slide.logo, slide.logo_mime)}" alt="">'
    title = f'<h2 class="bf-cover__title">{inline_markdown(slide.title or "")}</h2>'
    if isinstance(slide, Cover):
        lines = _p("bf-cover__subtitle", inline_markdown(slide.subtitle) if slide.subtitle else None)
        who = " · ".join(_html.escape(part) for part in (slide.by, slide.date) if part)
        lines += _p("bf-cover__by", who or None)
    else:
        lines = _p("bf-cover__subtitle", inline_markdown(slide.note) if slide.note else None)
        lines += _p("bf-cover__by", _html.escape(slide.contact) if slide.contact else None)
    return classes, f'{picture}<div class="bf-cover">{logo}{title}{lines}</div>'


def _divider(slide: Section, slides: Sequence[Slide]) -> tuple[str, str]:
    """A section divider: its classes, and what it holds; *slides* are the deck's, which number it."""
    classes = " bf-slide--divider" + (" bf-slide--quiet" if slide.quiet else "")
    shown = section_number(slide, slides)
    number = f'<span class="bf-divider__number">{_html.escape(shown)}</span>' if shown is not None else ""
    title = f'<h2 class="bf-divider__title">{inline_markdown(slide.title or "")}</h2>'
    note = _p("bf-divider__note", inline_markdown(slide.note) if slide.note else None)
    return classes, (f'<div class="bf-divider__block" aria-hidden="true">{number}</div>'
                     f'<div class="bf-divider__text">{title}{note}</div>')


def _message(slide: KeyMessage) -> tuple[str, str]:
    """A key message: its class, and what it holds."""
    note = _p("bf-message__note", inline_markdown(slide.note) if slide.note else None)
    return " bf-slide--message", (f'<div class="bf-message"><p class="bf-message__text">'
                                  f'{inline_markdown(slide.message)}</p>{note}</div>')


def _agenda(slide: Agenda, slides: Sequence[Slide]) -> tuple[str, str]:
    """An agenda: the deck's sections, numbered, each a link to its slide; *current* highlighted."""
    items = []
    for i, (place, section, number) in enumerate(agenda_sections(slides), start=1):
        here = slide.current == i
        note = f'<span class="bf-agenda__note">{inline_markdown(section.note)}</span>' if section.note else ""
        current = ' aria-current="step"' if here else ""
        items.append(
            f'<li class="bf-agenda__item{" bf-agenda__item--current" if here else ""}">'
            f'<a class="bf-agenda__link" href="#{place}"{current}>'
            f'<span class="bf-agenda__number">{_html.escape(number)}</span>'
            f'<span class="bf-agenda__text"><span class="bf-agenda__title">{inline_markdown(section.title or "")}'
            f'</span>{note}</span></a></li>'
        )
    classes = " bf-slide--agenda" + (" bf-slide--agenda-current" if slide.current is not None else "")
    title = f'<h2 class="bf-slide__title">{inline_markdown(slide.title or "")}</h2>'
    return classes, f'{title}<div class="bf-agenda"><ol class="bf-agenda__list">{"".join(items)}</ol></div>'


def _special(slide: Slide, slides: Sequence[Slide] = ()) -> tuple[str, str] | None:
    """A special slide's classes and HTML (#273), or ``None`` for a slide of blocks; *slides* are
    the deck's, which an agenda lists."""
    if isinstance(slide, Agenda):
        return _agenda(slide, slides)
    if isinstance(slide, Cover | Closing):
        return _cover(slide)
    if isinstance(slide, Section):
        return _divider(slide, slides)
    if isinstance(slide, KeyMessage):
        return _message(slide)
    return None


def source_of(slide: Slide, default: str | None) -> str | None:
    """The source line *slide* shows: its own, or the deck's *default* when it holds blocks (a
    title slide of only a Banner, a section slide and the special slides go without)."""
    if slide.source is not None:
        return slide.source
    plain = type(slide) is Slide and slide.blocks and " bf-slide--banner" not in _kind(slide)
    return default if plain else None


def slide_html(slide: Slide, idgen: IdGen, number: int | None = None, total: int | None = None,
               footer: str = "", slides: Sequence[Slide] = (), source: str | None = None) -> str:
    """A slide: its title, its blocks top to bottom, and with *number* its footer line and number.
    *slides* are the deck's, which an agenda lists; *source* is the deck's default source line."""
    special = _special(slide, slides)
    if special is not None:
        kind, inner = special
    else:
        kind = _kind(slide)
        title = f'<h2 class="bf-slide__title">{inline_markdown(slide.title)}</h2>' if slide.title else ""
        with on_slide():  # charts at slide sizes (#308)
            body = "\n".join(render_block(child, idgen) for child in slide.blocks)
        body = f'<div class="bf-slide__body"><div class="bf-slide__content">{body}</div></div>' if body else ""
        inner = title + body
    foot = ""
    attrs = ""
    if number is not None and total is not None:
        line = source_of(slide, source)
        # The source in two lines at most, its whole text in a tooltip (#309); who made it after it.
        cited = (f'<span class="bf-slide__source" title="Source: {_html.escape(inline_plain(line))}">'
                 f'Source: {inline_markdown(line)}</span>') if line else ""
        made = f'<span class="bf-slide__by">{"· " if line else ""}{footer}</span>'
        foot = (f'<footer class="bf-slide__footer"><span class="bf-slide__made">{cited}{made}</span>'
                f'<span class="bf-slide__number">{number} / {total}</span></footer>')
        label = f"Slide {number} of {total}" + (f": {inline_plain(slide.title)}" if slide.title else "")
        attrs = f' data-bf-slide="{number}" aria-label="{_html.escape(label)}"'
    return f'<section class="bf-slide{kind}"{attrs}>{inner}{foot}</section>'


def on_accent(fmt: Formatting) -> str:
    """The colour of text on the theme's accent (#273): white or the darkest of the text colours,
    whichever contrasts more with it."""
    from briefing import color

    accent = color.check_hex(fmt.accent_color, "accent_color")
    candidates = ["#ffffff", color.check_hex(fmt.text_color, "text_color"), "#000000"]
    return max(candidates, key=lambda c: color.contrast(c, accent))


@renderer_for(Slide)
def render_slide(block: Slide, idgen: IdGen) -> str:
    """A slide drawn on its own, without its place in a deck (``validate`` draws blocks this way)."""
    return slide_html(block, idgen)


def check_deck(deck: object) -> Deck:
    """*deck*, checked again: its slides may have changed since it was built."""
    if not isinstance(deck, Deck):
        hint = " For a report, use bf.save or bf.stringify." if isinstance(deck, Briefing) else ""
        raise BriefingError(f"bf.deck saves a bf.deck.Deck, not {type(deck).__name__}.{hint}")
    return Deck(*deck.slides, footer=deck.footer, source=deck.source)


def render_slides(deck: Deck, idgen: IdGen) -> str:
    """The HTML of *deck*'s slides, with the link ids their names claim (a named slide scopes names)."""
    claim_slide_links(deck.slides, idgen)
    footer = footer_text(deck.footer)
    total = len(deck.slides)
    html = "\n".join(_with_link(slide_html(slide, idgen, i, total, footer, deck.slides, deck.source),
                                 idgen.link(slide))
                     for i, slide in enumerate(deck.slides, start=1))
    idgen.check_links()
    return html


def _with_link(html: str, link: str | None) -> str:
    """Put a named slide's link id on its ``<section>``, as a report does for a named block."""
    if link is None:
        return html
    return html.replace("<section ", f'<section id="{_html.escape(link)}" data-bf-link ', 1)


def _words(slide: Slide) -> int:
    """How many words of text *slide* holds, in its Text blocks however deep."""
    return sum(len(_WORD.findall(block.content)) for block in iter_blocks(slide) if isinstance(block, Text))


def long_text(deck: Deck) -> list[tuple[int, str]]:
    """Each slide with more text than a slide reads well with: its index, and what to say."""
    found = []
    for index, slide in enumerate(deck.slides):
        words = _words(slide)
        if words > MAX_WORDS:
            named = f" ({inline_plain(slide.title)!r})" if slide.title else ""
            found.append((index, f"Slide {index + 1}{named} holds {words} words of text; a slide reads best with "
                                 f"fewer than about {MAX_WORDS}. Shorten it, or split it over two slides."))
    return found


def _warn_long_text(deck: Deck, stacklevel: int) -> None:
    """Warn about :func:`long_text`; *stacklevel* as ``warnings.warn`` takes it."""
    for _, message in long_text(deck):
        warnings.warn(message, UserWarning, stacklevel=stacklevel)


def render_deck(
    deck: Deck,
    name: str = "Deck",
    formatting: Formatting | None = None,
    *,
    parts: list[Part] | None = None,
    stacklevel: int = 2,
) -> str:
    """Render *deck* to one self-contained HTML page; *parts*, when given, gets what it weighs (#38).

    *stacklevel* points warnings at the caller, as ``warnings.warn`` counts from here: 2 is
    render_deck's caller.
    """
    deck = check_deck(deck)
    _warn_long_text(deck, stacklevel + 1)
    fmt = formatting or Formatting()
    tree = Briefing(*deck.slides)
    libraries = scan_for_plots(tree)
    extra = block_scripts(tree)
    inputs = inputs_in_head(extra)  # scripts in the slides' HTML call briefing.inputs while the page loads (#259)
    scripts = [_JS, *extra, _DECK_JS, "briefing.init(document);"]
    idgen = IdGen(weigh=parts is not None)
    slides = render_slides(deck, idgen)
    if parts is not None:
        paths = {id(slide): f"/slides/{i}" for i, slide in enumerate(deck.slides)}
        for i, slide in enumerate(deck.slides):
            for j, child in enumerate(slide.blocks):
                _paths(child, f"/slides/{i}/blocks/{j}", paths)
        parts += block_parts(tree, idgen.weights or {}, paths)
        parts += [Part(runtime_label(defined), len(runtime_script(defined, source).encode()))
                  for defined, source in runtime_sources(libraries)]
    return _jinja_env.get_template("deck.html.j2").render(
        deck_name=_html.escape(name),
        css=f"{with_block_styles(_CSS, tree)}\n{_DECK_CSS}\n{fmt.to_css_vars()}"
            f":root {{ --bf-on-accent: {on_accent(fmt)}; }}\n",
        head_scripts=get_runtime_scripts(libraries) + inputs,
        slides_html=slides,
        version=__version__,
        width=WIDTH,
        height=HEIGHT,
        scripts="\n".join(scripts),
    )


def _paths(block: Block, path: str, paths: dict[int, str]) -> None:
    paths[id(block)] = path
    for i, child in enumerate(block.blocks if isinstance(block, ContainerBlock) else []):
        _paths(child, f"{path}/blocks/{i}", paths)


__all__ = ["HEIGHT", "MAX_WORDS", "WIDTH", "check_deck", "long_text", "on_accent", "render_deck", "render_slide",
           "render_slides", "slide_html"]
