"""Regenerate the sample images and PDF shown in guides/export.md, the gallery's thumbnails, the
built-in looks' thumbnails on the theming page (#350), and the worked example of the agent
skills' quick start (``agent-skills/worked-example/``, #323).

The documentation build has no browser, so these files are committed. Run
``nox -s docs-assets`` (or this script, with ``briefing[image]`` installed and
``playwright install chromium`` done) after changing the print or export code.
"""
from __future__ import annotations

import contextlib
import io
import os
import sys
import tempfile
from collections.abc import Sequence
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import briefing as bf  # noqa: E402
from briefing.export._render import open_report  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent / "_ext"))
import looks  # noqa: E402  (docs/_ext/looks.py: the sample report and deck every look shows)

OUT = Path(__file__).parent / "_static" / "export"
THUMBNAILS = Path(__file__).parent / "_static" / "gallery"
WORKED = Path(__file__).parent / "agent-skills" / "worked-example"


def sample_report(*, export: tuple[str, ...] = ()) -> bf.Briefing:
    rng = np.random.default_rng(6)
    days = np.arange(60)
    fig, ax = plt.subplots(figsize=(8, 2.8))
    ax.plot(days, 300 + days * 2 + rng.normal(0, 10, 60).cumsum(), color="#4F46E5")
    ax.set(xlabel="Day", ylabel="Orders")
    ax.spines[["top", "right"]].set_visible(False)
    orders = pd.DataFrame({
        "region": ["North", "South", "East", "West"],
        "orders": [3_120, 2_410, 2_870, 1_650],
        "revenue": [412_000, 287_500, 351_200, 198_300],
    })
    return bf.Briefing(
        bf.Page(
            bf.Group(
                bf.BigNumber("Revenue", 1_249_000, prev_value=1_156_500, format="${:,.0f}"),
                bf.BigNumber("Orders", 10_050, prev_value=9_757, format="{:,}"),
                bf.BigNumber("Margin", 0.296, prev_value=0.300, format="{:.1%}"),
                columns=3,
            ),
            bf.Plot(fig, caption="Daily orders"),
            title="Summary",
            name="summary",
        ),
        bf.Page(
            bf.DataTable(orders, caption="By region"),
            bf.Toggle(bf.Text("Revenue is recognised on shipment."), label="Method"),
            title="Detail",
            name="detail",
        ),
        export=export,
    )


def _wide_chart() -> object:
    """The daily orders again, wide and flat, to fit a slide under a row of numbers."""
    rng = np.random.default_rng(6)
    days = np.arange(60)
    fig, ax = plt.subplots(figsize=(10, 2.4))
    ax.plot(days, 300 + days * 2 + rng.normal(0, 10, 60).cumsum(), color="#4F46E5")
    ax.set(xlabel="Day", ylabel="Orders")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    return fig


def main() -> None:
    os.environ.setdefault("SOURCE_DATE_EPOCH", "1704067200")
    OUT.mkdir(parents=True, exist_ok=True)
    report = sample_report()
    name = "Q1 review"

    bf.save_image(report, OUT / "page.png", page="summary", width=1000, scale=1, name=name)
    bf.save_image(report, OUT / "og.png", page="summary", size="og", width=1000, scale=1, name=name)
    bf.save_pdf(report, OUT / "sample.pdf", name=name)

    # What a printed sheet looks like: the print layout at A4 width (794 CSS px).
    with open_report(report, width=794, scale=1, name=name) as session:
        session.page.emulate_media(media="print")
        session.page.evaluate("() => window.dispatchEvent(new Event('beforeprint'))")
        session.wait_drawn()
        session.page.screenshot(path=str(OUT / "print.png"), full_page=True)

    # The opt-in export menu in the report header.
    with open_report(sample_report(export=("png",)), width=1000, scale=1, name=name) as session:
        # Exports hide the menu (#100); show it again, since it is the subject here.
        session.page.add_style_tag(content="html .bf-report .bf-export { display: flex !important; }")
        session.page.locator(".bf-report__header").screenshot(path=str(OUT / "menu.png"))

    # The three outputs, for the landing page: a slide of a deck and an email digest.
    revenue = bf.BigNumber("Revenue", 1_249_000, prev_value=1_156_500, format="${:,.0f}")
    margin = bf.BigNumber("Margin", 0.296, prev_value=0.300, format="{:.1%}")
    deck = bf.deck.Deck(
        bf.deck.Slide(bf.Text("Revenue grew in **every** region; the margin slipped."),
                      bf.Group(revenue, margin, columns=2), bf.Plot(_wide_chart()), title="Q1 review"),
        footer="Sales analytics",
    )
    bf.deck.save_image(deck, OUT / "deck.png", slide=1, scale=0.75)
    digest = bf.email.Digest(
        bf.Text("## Q1 review\n\nRevenue grew in **every** region; the margin slipped."),
        bf.Group(revenue, margin, columns=2),
        link="https://example.com/q1.html",
        footer="Sales analytics",
    )
    html, _ = bf.email.to_html(digest)
    from playwright.sync_api import sync_playwright

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": 700, "height": 200})
        page.set_content(html)
        page.screenshot(path=str(OUT / "email.png"), full_page=True)
        browser.close()

    gallery_thumbnails()
    look_thumbnails()
    worked_example()
    for path in sorted([*OUT.iterdir(), *THUMBNAILS.iterdir(), *looks.THUMBNAILS.iterdir(), *WORKED.iterdir()]):
        print(f"{path.relative_to(Path(__file__).parent)}  {path.stat().st_size // 1024} KB")


def gallery_thumbnails(names: Sequence[str] | None = None) -> None:
    """A thumbnail of each template of the gallery (#278), or of those *names* lists: 4:3, 640 px wide.

    A report's is the top of the report; a deck's (#285) is its overview of every slide.
    """
    from playwright.sync_api import sync_playwright

    from briefing import gallery

    THUMBNAILS.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="briefing-gallery-") as tmp, sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": 1000, "height": 750}, device_scale_factor=0.64)
        for template in gallery.TEMPLATES:
            if names is not None and template.name not in names:
                continue
            source = Path(tmp) / f"{template.name}.html"
            source.write_text(gallery.render(template, "python"), encoding="utf-8")
            page.goto(source.as_uri())
            page.wait_for_load_state("load")
            page.wait_for_timeout(1500)  # the charts draw
            if template.output == "deck":
                page.keyboard.press("o")
                page.wait_for_timeout(1000)
            page.screenshot(path=str(THUMBNAILS / f"{template.name}.png"))
        browser.close()


def look_thumbnails(names: Sequence[str] | None = None) -> None:
    """A thumbnail of each built-in look (#350), or of those *names* lists: 960 by 540 px.

    The look's sample report on the left (the top of it); its deck's cover and chart slide on the right.
    """
    from PIL import Image
    from playwright.sync_api import sync_playwright

    looks.THUMBNAILS.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="briefing-looks-") as tmp, sync_playwright() as pw:
        browser = pw.chromium.launch()
        report_page = browser.new_page(viewport={"width": 720, "height": 810})
        deck_page = browser.new_page(viewport={"width": 1280, "height": 720})
        for look in looks.looks():
            if names is not None and look.name not in names:
                continue
            work = Path(tmp) / look.name
            work.mkdir()
            cwd = Path.cwd()
            os.chdir(work)
            try:
                exec(compile(looks.report_code(look.name), f"<{look.name}>", "exec"), {})  # noqa: S102 - our sample
            finally:
                os.chdir(cwd)
            deck = work / "deck.html"
            bf.deck.save(bf.deck.from_markdown(looks.DECK, formatting=look.name), deck, name="Q4 review")
            shots = []
            report_page.goto((work / f"{look.name}.html").as_uri())
            report_page.wait_for_timeout(1500)  # the chart draws
            shots.append(work / "report.png")
            report_page.screenshot(path=str(shots[-1]))
            for slide in (1, 2):
                deck_page.goto(f"{deck.as_uri()}#{slide}")
                deck_page.wait_for_timeout(1500)
                shots.append(work / f"slide-{slide}.png")
                deck_page.screenshot(path=str(shots[-1]))
            sheet = Image.new("RGB", (960, 540))
            sheet.paste(Image.open(shots[0]).convert("RGB").resize((480, 540), Image.LANCZOS), (0, 0))
            for i, shot in enumerate(shots[1:]):
                sheet.paste(Image.open(shot).convert("RGB").resize((480, 270), Image.LANCZOS), (480, 270 * i))
            sheet.save(looks.THUMBNAILS / f"{look.name}.png", optimize=True)
        browser.close()


def worked_example() -> None:
    """Rebuild what the worked example's run said and drew, from the files it kept (#323).

    The run wrote its notes, a first draft, the deck after ``validate`` and its reply; those stay
    as they came out. What ``validate`` said of the draft and of the deck, and the deck's PDF,
    are rebuilt here with briefing as it is now (``tests/test_agent_skills_docs.py`` checks them).
    """
    from briefing._cli import main as cli

    with tempfile.TemporaryDirectory(prefix="briefing-worked-") as tmp:
        for draft, said in (("draft-1.md", "validate-1.txt"), ("deck.md", "validate-2.txt")):
            deck = Path(tmp) / "deck.md"  # the run wrote, and validated, deck.md
            deck.write_text((WORKED / draft).read_text(encoding="utf-8"), encoding="utf-8")
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                cli(["validate", str(deck)])
            (WORKED / said).write_text(out.getvalue(), encoding="utf-8")
    bf.deck.save_pdf(bf.deck.from_markdown(WORKED / "deck.md"), WORKED / "deck.pdf")


if __name__ == "__main__":
    if sys.argv[1:] == ["looks"]:  # only the looks' thumbnails, after changing a theme
        os.environ.setdefault("SOURCE_DATE_EPOCH", "1704067200")
        look_thumbnails()
    else:
        main()
