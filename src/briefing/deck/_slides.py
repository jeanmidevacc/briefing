"""Special slides (#273): a constructor for each kind of slide that isn't a title over blocks.

Each is a :class:`~briefing.deck.Slide` whose arguments are the slide's placeholders: a deck
takes it wherever it takes a slide, the JSON form gives it its own ``type``, and the deck draws
it in its own style. They hold no blocks.
"""
from __future__ import annotations

import typing as t
from pathlib import Path

from briefing._error import BriefingError
from briefing.blocks.banner import _image_type
from briefing.blocks.base import BlockId
from briefing.deck._blocks import Slide


def _line(value: object, what: str, kind: str) -> str | None:
    """*value* as one line of text, or ``None``; *what* names it in the error."""
    if value is None:
        return None
    if not isinstance(value, str) or "\n" in value.strip():
        raise BriefingError(f"{kind} '{what}' is one line of text, such as 'Sales analytics', not {value!r}.")
    return value.strip() or None


def _picture(value: str | Path | bytes | None, what: str, kind: str) -> tuple[bytes | None, str | None]:
    """An image argument read as a Banner's is, kept as given: its bytes and MIME type, or ``None``s."""
    if value is None:
        return None, None
    if isinstance(value, bytes):
        data = value
    elif isinstance(value, str | Path):
        path = Path(value).expanduser()
        if not path.is_file():
            raise BriefingError(f"{kind}: {what} file not found: {path}")
        data = path.read_bytes()
    else:
        raise BriefingError(f"{kind} '{what}' is an image file's path or its bytes, not {type(value).__name__}.")
    mime = _image_type(data)
    if mime is None:
        raise BriefingError(f"{kind}: the {what} must be a PNG, JPEG, GIF, WebP or SVG file (or its bytes).")
    return data, mime


class Cover(Slide):
    """The deck's first slide: its title, large and left-aligned, on the theme's accent colour.

    With ``image=``, a full-bleed picture takes the place of the colour, darkened under the
    text so the title keeps its contrast. Everything but the title is optional.

    Args:
        title: The deck's title, with inline Markdown as in captions.
        subtitle: A line under the title.
        by: Who presents it, such as ``"A. Martin, Data team"``.
        date: When, as text: ``"12 Dec 2026"``.
        logo: A logo shown above the title: an image file's path, or its bytes.
        image: A full-bleed background picture: an image file's path, or its bytes.
        name: Stable slide id (letters, digits, ``_`` and ``-``): its link in the deck (``#name``).

    Example::

        bf.deck.Cover("Q4 review: revenue and what's next", subtitle="Sales analytics",
                      by="A. Martin, Data team", date="12 Dec 2026")
    """

    logo: bytes | None
    logo_mime: str | None
    image: bytes | None
    image_mime: str | None

    def __init__(
        self,
        title: str,
        subtitle: str | None = None,
        by: str | None = None,
        date: str | None = None,
        logo: str | Path | bytes | None = None,
        image: str | Path | bytes | None = None,
        name: BlockId | None = None,
    ) -> None:
        kind = type(self).__name__
        if not isinstance(title, str) or not title.strip():
            raise BriefingError(f"{kind} needs a title, such as {kind}('Q4 review'); not {title!r}.")
        super().__init__(title=title, name=name)
        self.subtitle = _line(subtitle, "subtitle", kind)
        self.by = _line(by, "by", kind)
        self.date = _line(date, "date", kind)
        self.logo, self.logo_mime = _picture(logo, "logo", kind)
        self.image, self.image_mime = _picture(image, "image", kind)

    def __repr__(self) -> str:
        return f"Cover({self.title!r})"


class Closing(Slide):
    """The deck's last slide: the cover's look, with the main takeaway or next step and a contact.

    Args:
        title: What it says, large: ``"Questions?"`` by default.
        note: The takeaway or the next step, a line under the title.
        contact: How to reach the presenter, such as an address or a channel.
        logo: A logo shown above the title: an image file's path, or its bytes.
        image: A full-bleed background picture: an image file's path, or its bytes.
        name: Stable slide id (letters, digits, ``_`` and ``-``): its link in the deck (``#name``).

    Example::

        bf.deck.Closing("Questions?", note="Next step: a pilot in January", contact="data-team@example.com")
    """

    logo: bytes | None
    logo_mime: str | None
    image: bytes | None
    image_mime: str | None

    def __init__(
        self,
        title: str = "Questions?",
        note: str | None = None,
        contact: str | None = None,
        logo: str | Path | bytes | None = None,
        image: str | Path | bytes | None = None,
        name: BlockId | None = None,
    ) -> None:
        kind = type(self).__name__
        if not isinstance(title, str) or not title.strip():
            raise BriefingError(f"{kind} needs a title, such as 'Questions?'; not {title!r}.")
        super().__init__(title=title, name=name)
        self.note = _line(note, "note", kind)
        self.contact = _line(contact, "contact", kind)
        self.logo, self.logo_mime = _picture(logo, "logo", kind)
        self.image, self.image_mime = _picture(image, "image", kind)

    def __repr__(self) -> str:
        return f"Closing({self.title!r})"


class Section(Slide):
    """A section divider: the section's number and title on a block of the accent colour.

    ``quiet=True`` draws it in a neutral colour, for the appendix divider. The deck's
    :class:`Agenda` lists its sections.

    Args:
        title: The section's title, with inline Markdown as in captions.
        number: Its number, shown large. Left out, it is the section's place among the deck's
            numbered sections, the number the :class:`Agenda` gives it; ``False`` leaves the
            block empty. A quiet section has no number unless one is given.
        note: A line under the title, such as what the section covers.
        quiet: Draw it in a neutral colour, as for the appendix.
        name: Stable slide id (letters, digits, ``_`` and ``-``): its link in the deck (``#name``).

    Example::

        bf.deck.Section("Where we are", note="Revenue through Q3")   # numbered 1, 2… in turn
        bf.deck.Section("Appendix", quiet=True)
    """

    def __init__(
        self,
        title: str,
        number: int | bool | None = None,
        note: str | None = None,
        quiet: bool = False,
        name: BlockId | None = None,
    ) -> None:
        if not isinstance(title, str) or not title.strip():
            raise BriefingError(f"Section needs a title, such as Section('Where we are'); not {title!r}.")
        if number is True or (number is not None and number is not False
                              and (not isinstance(number, int) or number < 0)):
            raise BriefingError(f"Section 'number' is a whole number such as 1, or False for none; not {number!r}.")
        if not isinstance(quiet, bool):
            raise BriefingError(f"Section 'quiet' is True or False, not {quiet!r}.")
        super().__init__(title=title, name=name)
        self.number = number
        self.note = _line(note, "note", "Section")
        self.quiet = quiet

    def __repr__(self) -> str:
        number = f", number={self.number!r}" if self.number is not None else ""
        quiet = ", quiet=True" if self.quiet else ""
        return f"Section({self.title!r}{number}{quiet})"


class KeyMessage(Slide):
    """One finding, in one sentence: large and centred, with an optional supporting line.

    Args:
        message: The sentence, with inline Markdown as in captions.
        note: A supporting line under it, such as the evidence.
        name: Stable slide id (letters, digits, ``_`` and ``-``): its link in the deck (``#name``).

    Example::

        bf.deck.KeyMessage("Churn drops 30% after the onboarding redesign", note="12 weeks, 48,000 users")
    """

    def __init__(self, message: str, note: str | None = None, name: BlockId | None = None) -> None:
        if not isinstance(message, str) or not message.strip():
            raise BriefingError(
                f"KeyMessage needs its sentence, such as KeyMessage('Churn drops 30%'); not {message!r}."
            )
        super().__init__(title=message, name=name)
        self.message = t.cast(str, self.title)
        self.note = _line(note, "note", "KeyMessage")

    def __repr__(self) -> str:
        return f"KeyMessage({self.message!r})"


class Agenda(Slide):
    """The talk's structure: the deck's sections, numbered in the accent colour, each a link to its slide.

    It lists the :class:`Section` slides of its deck, but the quiet ones (the appendix), with
    their numbers, or their place in the list when they have none. Put it after the cover, and
    again between sections with ``current=`` to show how far the talk has come.

    Args:
        current: Which section to highlight, by its place in the list (1 for the first); the
            others are muted. Leave it out to show them all alike.
        title: The slide's heading.
        name: Stable slide id (letters, digits, ``_`` and ``-``): its link in the deck (``#name``).

    Example::

        bf.deck.Agenda()            # after the cover
        bf.deck.Agenda(current=2)   # before the second section
    """

    def __init__(self, current: int | None = None, title: str = "Agenda", name: BlockId | None = None) -> None:
        if current is not None and (isinstance(current, bool) or not isinstance(current, int) or current < 1):
            raise BriefingError(f"Agenda 'current' is a section's place in the list, 1 or more; not {current!r}.")
        if not isinstance(title, str) or not title.strip():
            raise BriefingError(f"Agenda 'title' is text such as 'Agenda', not {title!r}.")
        super().__init__(title=title, name=name)
        self.current = current

    def check_in(self, slides: t.Sequence[Slide]) -> None:
        sections = agenda_sections(slides)
        if not sections:
            raise BriefingError("This deck's Agenda has nothing to list: it lists the deck's bf.deck.Section "
                                "slides. Add them, or leave the Agenda out.")
        if self.current is not None and self.current > len(sections):
            raise BriefingError(f"Agenda(current={self.current}), but the deck has {len(sections)} section(s) "
                                "to list: current is a section's place in the list, from 1.")

    def __repr__(self) -> str:
        current = f"current={self.current}" if self.current is not None else ""
        return f"Agenda({current})"


def agenda_sections(slides: t.Sequence[Slide]) -> list[tuple[int, Section, str]]:
    """What an Agenda lists: each Section that isn't quiet, with its place among the slides
    (from 1) and the number it shows."""
    found: list[tuple[int, Section, str]] = []
    for place, slide in enumerate(slides, start=1):
        if isinstance(slide, Section) and not slide.quiet:
            given = slide.number
            number = given if isinstance(given, int) and not isinstance(given, bool) else len(found) + 1
            found.append((place, slide, str(number)))
    return found


def section_number(section: Section, slides: t.Sequence[Slide]) -> str | None:
    """The number *section* shows on its accent block (#307): the one given, else its number in
    the agenda of *slides*; none for ``number=False``, for a quiet section given none, and for a
    section drawn outside a deck."""
    given = section.number
    if given is False or (given is None and section.quiet):
        return None
    if isinstance(given, int):
        return str(given)
    for _place, listed, number in agenda_sections(slides):
        if listed is section:
            return number
    return None


#: The special slides, by the ``type`` their JSON form has.
SPECIAL_SLIDES: dict[str, type[Slide]] = {
    "Cover": Cover, "Closing": Closing, "Section": Section, "KeyMessage": KeyMessage, "Agenda": Agenda,
}

__all__ = ["SPECIAL_SLIDES", "Agenda", "Closing", "Cover", "KeyMessage", "Section", "agenda_sections", "section_number"]
