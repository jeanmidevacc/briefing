"""The ``briefing-example`` directive: show code, run it, embed the report it saves.

Usage, from MyST Markdown::

    ```{briefing-example}
    :height: 420

    import briefing as bf
    bf.save(bf.Text("# Hello"), "hello.html", name="Hello")
    ```

The code runs at build time (see :mod:`gallery`) with ``SOURCE_DATE_EPOCH``
pinned. The report is copied to ``_examples/`` in the built site and shown in
an iframe that grows to the report's height, with an "Open full page" link.
A fragment (saved with ``full_html=False``, #122) goes into the page itself, so
the docs show it on a real host page. An exception or a warning while running an
example stops the build.

The ``briefing-template`` directive shows a template of the gallery (#278): its three
variants as tabs, "Markdown + Python", "Python" and "Markdown only" (#322), each file in a code block, the
command that writes them and a zip to download, then one live preview. It runs the
template's own files from the package, as ``python -m briefing new`` writes them.
``briefing-gallery`` lists the templates as cards, by what they make and their family.

The ``briefing-designs`` directive (#320) renders the Markdown deck it holds in each built-in
look, as tabs over live previews; ``briefing-swatches`` lists each look's colour tokens with a swatch.

``briefing-looks`` (#350) shows every built-in look as a card: its thumbnail (made by
``nox -s docs-assets``), name, mood, light or dark, chart palette and up/down colours, and the
three ways to use it, with a filter for light or dark looks; a card links to the look's section,
``(look-<name>)=``. ``briefing-look <name>`` fills that section: the same sample report
(``looks.py``), run live in the look, and its tokens as a table, both from the code.

``briefing-markdown`` (#323) renders a Markdown file live, as ``python -m briefing render`` does: the
file's path, next to the page, as its argument, or the Markdown as its body. ``:as: deck report
email`` shows it as each, in tabs; ``:source:`` shows the Markdown above. ``tests/test_docs_gallery.py``
runs every one against the contract.
"""
from __future__ import annotations

import html
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path
from typing import Any

from docutils import nodes
from docutils.parsers.rst import directives
from sphinx.application import Sphinx
from sphinx.errors import ExtensionError
from sphinx.util.docutils import SphinxDirective

sys.path.insert(0, str(Path(__file__).parent))
from gallery import ExampleError, markdown_outputs, render_markdown, run_example, run_template  # noqa: E402
from looks import THUMBNAILS as LOOK_THUMBNAILS  # noqa: E402
from looks import formatting_code, looks, report_code  # noqa: E402

OUTPUT_DIR = "_examples"
TEMPLATES_DIR = "_templates"  # each variant's files, zipped
THUMBNAILS = Path(__file__).resolve().parents[1] / "_static" / "gallery"


class BriefingExample(SphinxDirective):
    has_content = True
    option_spec = {
        "height": directives.positive_int,  # iframe height before the report loads, in px
        "title": directives.unchanged,  # accessible title of the iframe
    }

    def run(self) -> list[nodes.Node]:
        code = "\n".join(self.content).rstrip() + "\n"
        docname = self.env.docname
        where = f"{self.env.doc2path(docname)}:{self.lineno}"
        target = f"{docname.replace('/', '-')}-{self.env.new_serialno('briefing-example') + 1}.html"
        with tempfile.TemporaryDirectory(prefix="briefing-example-") as tmp:
            try:
                report = run_example(code, Path(tmp), where=where)
            except ExampleError as exc:
                raise ExtensionError(str(exc)) from exc
            saved = report.read_text(encoding="utf-8")
            out = Path(self.env.app.outdir) / OUTPUT_DIR
            out.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(report, out / target)
        self.env.note_dependency(__file__)

        literal = nodes.literal_block(code, code)
        literal["language"] = "python"
        if not saved.lstrip().startswith("<!DOCTYPE"):  # a fragment: live in the page
            fragment = f'<div class="bf-example bf-example--fragment">{saved}</div>'
            return [literal, nodes.raw("", fragment, format="html")]
        src = html.escape("../" * docname.count("/") + f"{OUTPUT_DIR}/{target}")
        title = html.escape(self.options.get("title", "Rendered report"))
        height = self.options.get("height", 360)
        frame = nodes.raw(
            "",
            f'<div class="bf-example">'
            f'<iframe class="bf-example__frame" src="{src}" title="{title}" loading="lazy" '
            f'style="height: {height}px"></iframe>'
            f'<a class="bf-example__open" href="{src}" target="_blank" rel="noopener">Open full page ↗</a>'
            f"</div>",
            format="html",
        )
        return [literal, frame]


def _raw(markup: str) -> nodes.raw:
    return nodes.raw("", markup, format="html")


def _frame(src: str, title: str, height: int) -> nodes.raw:
    src, title = html.escape(src), html.escape(title)
    return _raw(
        f'<div class="bf-example"><iframe class="bf-example__frame" src="{src}" title="{title}" loading="lazy" '
        f'style="height: {height}px"></iframe>'
        f'<a class="bf-example__open" href="{src}" target="_blank" rel="noopener">Open full page ↗</a></div>'
    )


class BriefingTemplate(SphinxDirective):
    """A template's three variants as tabs over one live preview (#278); ``:preview:`` shows only the preview."""

    required_arguments = 1
    option_spec = {"height": directives.positive_int, "preview": directives.flag}

    def run(self) -> list[nodes.Node]:
        from briefing import gallery
        from briefing._scaffold import _readme

        try:
            template = gallery.get(self.arguments[0])
        except Exception as exc:
            raise ExtensionError(f"{self.env.doc2path(self.env.docname)}:{self.lineno}: {exc}") from exc
        up = "../" * self.env.docname.count("/")
        out = Path(self.env.app.outdir)
        (out / TEMPLATES_DIR).mkdir(parents=True, exist_ok=True)
        (out / OUTPUT_DIR).mkdir(parents=True, exist_ok=True)

        result: list[nodes.Node] = []
        if "preview" in self.options:
            return self._preview(template, up, out)
        tabs = "".join(
            f'<button type="button" role="tab" class="bf-template__tab" data-variant="{variant}" '
            f'aria-selected="{str(i == 0).lower()}" tabindex="{0 if i == 0 else -1}">{html.escape(label)}</button>'
            for i, (variant, label) in enumerate(gallery.VARIANTS.items())
        )
        result.append(_raw(f'<div class="bf-template" data-bf-template="{template.name}"><div '
                           f'class="bf-template__tabs" role="tablist" aria-label="How it is written">{tabs}</div>'))
        for i, variant in enumerate(gallery.VARIANTS):
            hidden = "" if i == 0 else " hidden"
            result.append(_raw(f'<div class="bf-template__panel" role="tabpanel" data-variant="{variant}"{hidden}>'))
            command = f"python -m briefing new my-{template.output} --template {template.name}"
            command += {"python": " --python-only", "markdown_only": " --markdown-only"}.get(variant, "")
            result.append(_raw('<p class="bf-template__file">Write these files into a new folder:</p>'))
            block = nodes.literal_block(command, command)
            block["language"] = "bash"
            result.append(block)
            archive = out / TEMPLATES_DIR / f"{template.name}-{variant}.zip"
            with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as bundle:
                for file in template.files(variant):
                    path = template.path(variant, file)
                    self.env.note_dependency(str(path))
                    code = path.read_text(encoding="utf-8")
                    bundle.writestr(zipfile.ZipInfo(f"{template.name}/{file}", (2024, 1, 1, 0, 0, 0)), code)
                    result.append(_raw(f'<p class="bf-template__file"><code>{html.escape(file)}</code></p>'))
                    block = nodes.literal_block(code, code)
                    block["language"] = "markdown" if file.endswith(".md") else "python"
                    result.append(block)
                bundle.writestr(zipfile.ZipInfo(f"{template.name}/README.md", (2024, 1, 1, 0, 0, 0)),
                                _readme(template, variant, template.title))
            href = html.escape(f"{up}{TEMPLATES_DIR}/{archive.name}")
            result.append(_raw(f'<p><a class="bf-template__download" href="{href}" download>'
                               f"Download the files ({archive.name})</a></p></div>"))
        result.append(_raw("</div>"))
        return result + self._preview(template, up, out)

    def _preview(self, template: Any, up: str, out: Path) -> list[nodes.Node]:
        """The template's live preview, rendered from its Python variant."""
        with tempfile.TemporaryDirectory(prefix="briefing-template-") as tmp:
            try:
                rendered = run_template(template.name, Path(tmp))
            except ExampleError as exc:
                raise ExtensionError(str(exc)) from exc
            target = f"gallery-{template.name}.html"
            shutil.copyfile(rendered, out / OUTPUT_DIR / target)
        self.env.note_dependency(__file__)
        return [_frame(f"{up}{OUTPUT_DIR}/{target}", template.title, self.options.get("height", 900))]


class BriefingGallery(SphinxDirective):
    """The templates as cards, grouped by what they make and their family (#278)."""

    option_spec = {"output": directives.unchanged_required}

    def run(self) -> list[nodes.Node]:
        from briefing import gallery

        output = self.options.get("output", "report")
        up = "../" * self.env.docname.count("/")
        cards = []
        for family in gallery.FAMILIES:
            for template in (t for t in gallery.TEMPLATES if t.output == output and t.family == family):
                thumbnail = THUMBNAILS / f"{template.name}.png"
                if not thumbnail.is_file():
                    raise ExtensionError(f"no thumbnail for the {template.name} template: run nox -s docs-assets")
                self.env.note_dependency(str(thumbnail))
                page = self.env.app.builder.get_relative_uri(self.env.docname, f"gallery/{template.name}")
                cards.append(
                    f'<a class="bf-gallery__card" href="{html.escape(page)}">'
                    f'<img src="{html.escape(up)}_static/gallery/{template.name}.png" alt="" loading="lazy">'
                    f'<span class="bf-gallery__family">{html.escape(family)}</span>'
                    f'<span class="bf-gallery__title">{html.escape(template.title)}</span>'
                    f'<span class="bf-gallery__summary">{html.escape(template.summary)}</span></a>'
                )
        return [_raw(f'<div class="bf-gallery">{"".join(cards)}</div>')]


class BriefingDesigns(SphinxDirective):
    """The same Markdown deck in every built-in look, as tabs over live previews (#320, #350)."""

    has_content = True

    def run(self) -> list[nodes.Node]:
        import briefing as bf
        from briefing import _theme

        markdown = "\n".join(self.content) + "\n"
        where = f"{self.env.doc2path(self.env.docname)}:{self.lineno}"
        up = "../" * self.env.docname.count("/")
        out = Path(self.env.app.outdir) / OUTPUT_DIR
        out.mkdir(parents=True, exist_ok=True)
        looks = ["default", *_theme.PRESETS]
        tabs, panels = [], []
        for i, look in enumerate(looks):
            target = f"designs-{look}.html"
            try:
                deck = bf.deck.from_markdown(markdown, formatting=look)
                bf.deck.save(deck, out / target, name=f"The {look} look")
            except Exception as exc:  # noqa: BLE001 — any failure stops the build, with where it is
                raise ExtensionError(f"{where}: the {look} look: {exc}") from exc
            on = i == 0
            tabs.append(f'<button type="button" role="tab" class="bf-template__tab" data-variant="{look}" '
                        f'aria-selected="{str(on).lower()}" tabindex="{0 if on else -1}">{html.escape(look)}</button>')
            panels.append(f'<div class="bf-template__panel" role="tabpanel" data-variant="{look}"'
                          f'{"" if on else " hidden"}>')
            panels.append(_frame(f"{up}{OUTPUT_DIR}/{target}", f"The deck in the {look} look", 405).astext())
            panels.append("</div>")
        self.env.note_dependency(__file__)
        literal = nodes.literal_block(markdown, markdown)
        literal["language"] = "markdown"
        box = (f'<div class="bf-template" data-bf-key="bf-design-look"><div class="bf-template__tabs" '
               f'role="tablist" aria-label="Look">{"".join(tabs)}</div>{"".join(panels)}</div>')
        return [_raw(box), literal]


class BriefingMarkdown(SphinxDirective):
    """A Markdown file rendered live (#323), as one output or as several in tabs."""

    optional_arguments = 1
    has_content = True
    option_spec = {
        "as": directives.unchanged,  # deck, report or email, split by spaces; default: its own output:
        "height": directives.positive_int,
        "source": directives.flag,  # show the Markdown above
    }

    def run(self) -> list[nodes.Node]:
        docname = self.env.docname
        where = f"{self.env.doc2path(docname)}:{self.lineno}"
        if self.arguments:
            path = Path(self.env.doc2path(docname)).parent / self.arguments[0]
            self.env.note_dependency(str(path))
            markdown = path.read_text(encoding="utf-8")
        else:
            markdown = "\n".join(self.content) + "\n"
        try:
            outputs: tuple[str | None, ...] = markdown_outputs(self.options) or (None,)
        except ExampleError as exc:
            raise ExtensionError(f"{where}: {exc}") from exc
        up = "../" * docname.count("/")
        out = Path(self.env.app.outdir) / OUTPUT_DIR
        out.mkdir(parents=True, exist_ok=True)
        serial = self.env.new_serialno("briefing-markdown") + 1
        height = self.options.get("height", 420)
        frames = []
        for output in outputs:
            target = f"{docname.replace('/', '-')}-md{serial}-{output or 'own'}.html"
            with tempfile.TemporaryDirectory(prefix="briefing-markdown-") as tmp:
                try:
                    rendered = render_markdown(markdown, Path(tmp), output, where=where)
                except ExampleError as exc:
                    raise ExtensionError(str(exc)) from exc
                shutil.copyfile(rendered, out / target)
            title = f"The Markdown as {'an' if output == 'email' else 'a'} {output}" if output else "The Markdown"
            frames.append(_frame(f"{up}{OUTPUT_DIR}/{target}", title, height))
        self.env.note_dependency(__file__)
        result: list[nodes.Node] = []
        if "source" in self.options:
            literal = nodes.literal_block(markdown, markdown)
            literal["language"] = "markdown"
            result.append(literal)
        if len(frames) == 1:
            return [*result, frames[0]]
        tabs, panels = [], []
        for i, (output, frame) in enumerate(zip(outputs, frames, strict=True)):
            on = i == 0
            tabs.append(f'<button type="button" role="tab" class="bf-template__tab" data-variant="{output}" '
                        f'aria-selected="{str(on).lower()}" tabindex="{0 if on else -1}">'
                        f"{html.escape(str(output).capitalize())}</button>")
            panels.append(f'<div class="bf-template__panel" role="tabpanel" data-variant="{output}"'
                          f'{"" if on else " hidden"}>{frame.astext()}</div>')
        box = (f'<div class="bf-template" data-bf-key="bf-markdown-output"><div class="bf-template__tabs" '
               f'role="tablist" aria-label="What it makes">{"".join(tabs)}</div>{"".join(panels)}</div>')
        return [*result, _raw(box)]


class BriefingLooks(SphinxDirective):
    """Every built-in look as a card, with a light/dark filter; a card links to its section (#350)."""

    def run(self) -> list[nodes.Node]:
        import briefing as bf

        up = "../" * self.env.docname.count("/")
        cards = []
        for look in looks():
            missing = LOOK_THUMBNAILS / f"{look.name}.png"
            if not missing.exists():
                raise ExtensionError(f"{self.env.doc2path(self.env.docname)}:{self.lineno}: no thumbnail for the "
                                     f"{look.name} look; run nox -s docs-assets")
            fmt = bf.Formatting.preset(look.name)
            ground = "dark" if look.dark else "light"
            uses = (("Python", f"formatting={formatting_code(look.name)}"),
                    ("Markdown", f"theme: {look.name}"), ("Command line", f"--theme {look.name}"))
            cards.append(
                f'<article class="bf-look" data-ground="{ground}">'
                f'<a class="bf-look__shot" href="#look-{look.name}">'
                f'<img src="{up}_static/looks/{look.name}.png" alt="The {look.name} look: a report, and a deck\'s '
                f'cover and chart slide" loading="lazy"></a>'
                f'<div class="bf-look__head"><a class="bf-look__name" href="#look-{look.name}">'
                f"<code>{look.name}</code></a>"
                f'<span class="bf-look__ground">{ground}</span></div>'
                f'<p class="bf-look__mood">{html.escape(look.mood)}</p>'
                f'<div class="bf-look__colours">{_dots(fmt.categorical(), "Chart palette")}'
                f'{_dots([fmt.up_color, fmt.down_color], "Up and down")}</div>'
                + "".join(f'<div class="bf-look__use"><span>{what}</span><div class="highlight"><pre>'
                          f"{html.escape(code)}</pre></div></div>" for what, code in uses)
                + "</article>"
            )
        filter_ = "".join(
            f'<button type="button" data-ground="{ground}" aria-pressed="{str(ground == "all").lower()}">'
            f"{label}</button>" for ground, label in (("all", "All"), ("light", "Light"), ("dark", "Dark")))
        self.env.note_dependency(__file__)
        return [_raw(f'<div class="bf-looks"><div class="bf-looks__filter" role="group" aria-label="Show">'
                     f'{filter_}</div><div class="bf-looks__grid">{"".join(cards)}</div></div>')]


def _dots(colours: list[str], label: str) -> str:
    """A row of colour dots, each with its hex as a tooltip."""
    dots = "".join(f'<span class="bf-swatch" style="background: {html.escape(c)}" title="{html.escape(c)}"></span>'
                   for c in colours)
    named = html.escape(", ".join(colours))
    return f'<span class="bf-look__dots" title="{label}" aria-label="{label}: {named}">{dots}</span>'


class BriefingLook(SphinxDirective):
    """One built-in look's section (#350): its mood, the sample report run live in it, and its tokens."""

    required_arguments = 1

    def run(self) -> list[nodes.Node]:
        import briefing as bf
        from briefing import _theme

        name = self.arguments[0]
        where = f"{self.env.doc2path(self.env.docname)}:{self.lineno}"
        found = {look.name: look for look in looks()}
        if name not in found:
            raise ExtensionError(f"{where}: {name!r} is not a built-in look; one of {', '.join(found)}")
        look = found[name]
        code = report_code(name)
        target = f"look-{name}.html"
        with tempfile.TemporaryDirectory(prefix="briefing-look-") as tmp:
            try:
                report = run_example(code, Path(tmp), where=where)
            except ExampleError as exc:
                raise ExtensionError(str(exc)) from exc
            out = Path(self.env.app.outdir) / OUTPUT_DIR
            out.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(report, out / target)
        self.env.note_dependency(__file__)
        fmt = bf.Formatting.preset(name)
        rows = []
        for token in _theme.tokens():
            value = getattr(fmt, token)
            if token == "palette":
                colours = fmt.categorical()
                shown = (_dots(colours, "Chart palette") + f" <code>{html.escape(', '.join(colours))}</code>"
                         + ("" if value else " <em>(derived)</em>"))
            elif token in _theme.colours():
                shown = f'{_dots([value], token)} <code>{html.escape(value)}</code>'
            else:
                shown = f"<code>{html.escape(str(value))}</code>"
            rows.append(f"<tr><th><code>{token}</code></th><td>{shown}</td></tr>")
        ground = "dark" if look.dark else "light"
        intro = _raw(f'<p class="bf-look__about"><span class="bf-look__ground">{ground}</span> '
                     f"{html.escape(look.mood)}.</p>")
        literal = nodes.literal_block(code, code)
        literal["language"] = "python"
        up = "../" * self.env.docname.count("/")
        tokens = _raw(f'<details class="bf-look__tokens"><summary>Its tokens</summary><div class="bf-swatches">'
                      f'<table class="docutils"><tbody>{"".join(rows)}</tbody></table></div></details>')
        return [intro, _frame(f"{up}{OUTPUT_DIR}/{target}", f"The sample report in the {name} look", 640),
                _raw('<details class="bf-look__code"><summary>The code</summary>'), literal, _raw("</details>"),
                tokens]


class BriefingSwatches(SphinxDirective):
    """The colour tokens of each built-in look, a row each, with a swatch (#320, #350)."""

    def run(self) -> list[nodes.Node]:
        from briefing import _theme

        return [_raw(_swatches(["default", *_theme.PRESETS]))]


def _swatches(names: list[str]) -> str:
    """The colour tokens (columns) of each look (rows) as swatches, hex in the tooltip, then the chart palette."""
    import briefing as bf
    from briefing import _theme

    tokens = _theme.colours()
    head = "".join(f"<th><code>{token.removesuffix('_color')}</code></th>" for token in tokens)
    rows = []
    for name in names:
        fmt = bf.Formatting.preset(name)
        cells = "".join(f"<td>{_dots([getattr(fmt, token)], token)}</td>" for token in tokens)
        rows.append(f'<tr><th><a href="theming.html#look-{name}"><code>{name}</code></a></th>{cells}'
                    f'<td>{_dots(fmt.categorical(), "Chart palette")}</td></tr>')
    return (f'<div class="bf-swatches"><table class="docutils"><thead><tr><th>Look</th>{head}<th>palette</th>'
            f'</tr></thead><tbody>{"".join(rows)}</tbody></table></div>')


def setup(app: Sphinx) -> dict[str, Any]:
    app.add_directive("briefing-example", BriefingExample)
    app.add_directive("briefing-template", BriefingTemplate)
    app.add_directive("briefing-gallery", BriefingGallery)
    app.add_directive("briefing-designs", BriefingDesigns)
    app.add_directive("briefing-swatches", BriefingSwatches)
    app.add_directive("briefing-looks", BriefingLooks)
    app.add_directive("briefing-look", BriefingLook)
    app.add_directive("briefing-markdown", BriefingMarkdown)
    app.add_css_file("briefing-example.css")
    app.add_js_file("briefing-example.js")
    return {"version": "1.0", "parallel_read_safe": True, "parallel_write_safe": True}
