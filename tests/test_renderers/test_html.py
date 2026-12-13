"""Tests for the HTML renderer.

All structural assertions parse the rendered HTML with BeautifulSoup so we
make real DOM-level checks rather than brittle string matching.
"""
from __future__ import annotations

import pytest
from bs4 import BeautifulSoup, Comment

import briefing as bf
from briefing.blocks.layout import Briefing, Group, Select, SelectType, Toggle
from briefing.blocks.text import HTML, Alert, AlertLevel, BigNumber, Code, Text
from briefing.renderers.formatting import Formatting, Width
from briefing.renderers.html import render_report
from tests.banner_images import RED_SVG
from tests.html_helpers import attr, classes, find_one, parse

# ── helpers ───────────────────────────────────────────────────────────────────


def render(blocks: Briefing, **kwargs) -> BeautifulSoup:
    return parse(render_report(blocks, **kwargs))


def blocks(*args) -> Briefing:
    return Briefing(*args)


# ── self-contained guarantee ──────────────────────────────────────────────────


class TestSelfContained:
    def test_no_external_script_src(self):
        soup = render(blocks(Text("hi")))
        for tag in soup.find_all("script", src=True):
            assert not attr(tag, "src").startswith("http"), f"External script: {attr(tag, 'src')}"

    def test_no_external_link_href(self):
        soup = render(blocks(Text("hi")))
        for tag in soup.find_all("link", href=True):
            assert not attr(tag, "href").startswith("http"), f"External link: {attr(tag, 'href')}"

    def test_no_external_img_src(self):
        soup = render(blocks(Text("hi")))
        for tag in soup.find_all("img", src=True):
            assert not attr(tag, "src").startswith("http"), f"External image: {attr(tag, 'src')}"

    def test_output_is_parseable_html(self):
        soup = render(blocks(Text("# Hello")))
        assert soup.find("html") is not None
        assert soup.find("body") is not None


# ── document structure ────────────────────────────────────────────────────────


class TestDocumentStructure:
    def test_title_in_head(self):
        soup = render(blocks(Text("hi")), name="My Report")
        assert find_one(soup, "title").text == "My Report"

    def test_name_is_escaped_in_title_and_header(self):
        name = 'Q1 </title><script>alert(1)</script><img src=x onerror=alert(1)> & "co"'
        soup = render(blocks(Text("hi")), name=name)
        assert soup.find_all("script", string=lambda s: s is not None and "alert" in s) == []
        assert soup.find_all("img") == []
        assert find_one(soup, "title").get_text() == name
        assert find_one(soup, ".bf-report__title").get_text() == name

    def test_header_shown_when_name_not_default(self):
        soup = render(blocks(Text("hi")), name="Sales Q1")
        assert soup.find(class_="bf-report__header") is not None

    def test_header_hidden_when_default_name(self):
        soup = render(blocks(Text("hi")), name="Report")
        assert soup.find(class_="bf-report__header") is None

    def test_report_date_present_in_header(self):
        soup = render(blocks(Text("hi")), name="X")
        assert soup.find("time") is not None


class TestFooter:
    MADE_WITH = f"Made with briefing {bf.__version__}"

    def test_every_report_says_which_version_made_it(self):
        soup = render(blocks(Text("hi")))
        assert find_one(soup, "footer.bf-report__footer").get_text() == self.MADE_WITH

    def test_the_footer_comes_after_the_content(self):
        soup = render(blocks(Text("hi")))
        assert find_one(soup, ".bf-report__body ~ .bf-report__footer")

    def test_a_prefix_goes_before_the_version(self):
        soup = render(Briefing(Text("hi"), footer="Analytics team"))
        assert find_one(soup, ".bf-report__footer").get_text() == f"Analytics team · {self.MADE_WITH}"

    @pytest.mark.parametrize("footer", [None, ""])
    def test_no_value_turns_the_footer_off(self, footer):
        soup = render(Briefing(Text("hi"), footer=footer))
        assert find_one(soup, ".bf-report__footer").get_text() == self.MADE_WITH

    def test_pages_have_one_footer(self):
        soup = render(Briefing(bf.Page(Text("a"), title="A"), bf.Page(Text("b"), title="B"), footer="Team"))
        assert len(soup.select(".bf-report__footer")) == 1

    def test_a_block_passed_on_its_own_gets_the_footer_too(self):
        assert self.MADE_WITH in bf.stringify(Text("hi"))

    def test_css_in_style_tag(self):
        soup = render(blocks(Text("hi")))
        styles = soup.find_all("style")
        assert any("bf-report" in s.text for s in styles)

    def test_js_in_script_tag(self):
        soup = render(blocks(Text("hi")))
        scripts = [s for s in soup.find_all("script") if not s.get("src")]
        assert any("bf-select" in s.text for s in scripts)

    def test_formatting_css_vars_injected(self):
        fmt = Formatting(accent_color="#ff0000")
        soup = render(blocks(Text("hi")), formatting=fmt)
        style_text = " ".join(s.text for s in soup.find_all("style"))
        assert "#ff0000" in style_text


# ── Text block ────────────────────────────────────────────────────────────────


class TestTextRendering:
    def test_markdown_h1_rendered(self):
        soup = render(blocks(Text("# Hello World")))
        assert "Hello World" in find_one(soup, "h1").text

    def test_markdown_bold(self):
        soup = render(blocks(Text("**bold text**")))
        assert soup.find("strong") is not None

    def test_markdown_link(self):
        soup = render(blocks(Text("[click me](https://example.com)")))
        link = soup.find("a")
        assert link is not None

    def test_markdown_table_rendered(self):
        soup = render(blocks(Text("| a | b |\n| :-- | --: |\n| 1 | 2 |\n| 3 | 4 |")))
        table = find_one(soup, ".bf-text table")
        assert [th.get_text() for th in table.select("thead th")] == ["a", "b"]
        assert [[td.get_text() for td in tr.find_all("td")] for tr in table.select("tbody tr")] == [
            ["1", "2"],
            ["3", "4"],
        ]
        assert "text-align:right" in attr(table.select("tbody td")[1], "style")

    def test_wrapped_in_fl_text(self):
        soup = render(blocks(Text("hello")))
        assert soup.find(class_="bf-text") is not None


# ── HTML block ────────────────────────────────────────────────────────────────


class TestHTMLRendering:
    def test_raw_html_preserved(self):
        soup = render(blocks(HTML("<b>bold</b>")))
        assert find_one(soup, "b").text == "bold"

    def test_wrapped_in_fl_html(self):
        soup = render(blocks(HTML("<span>x</span>")))
        assert soup.find(class_="bf-html") is not None


class TestRawMarkupStaysInItsBlock:
    """An unclosed comment, <script> or <style> used to hide every later block (#45)."""

    @pytest.mark.parametrize("block", [Text("Intro\n\n<!-- draft note"), HTML("<!-- draft note")], ids=["text", "html"])
    def test_an_unclosed_comment_ends_with_its_block(self, block):
        first, second = render(blocks(block, Text("after"))).select(".bf-block")
        assert [c.strip() for c in first.find_all(string=lambda s: isinstance(s, Comment))] == ["draft note"]
        assert second.get_text(strip=True) == "after"

    @pytest.mark.parametrize("tag", ["script", "style", "textarea"])
    @pytest.mark.parametrize("make", [Text, HTML], ids=["text", "html"])
    def test_an_unclosed_raw_text_element_ends_with_its_block(self, make, tag):
        first, second = render(blocks(make(f"<{tag}>"), Text("after"))).select(".bf-block")
        assert find_one(first, tag).get_text() == ""
        assert second.get_text(strip=True) == "after"

    def test_banner_text_is_closed_too(self):
        soup = render(blocks(bf.Banner("# Cover\n\n<!-- draft", image=RED_SVG), Text("after")))
        comments = find_one(soup, ".bf-banner__text").find_all(string=lambda s: isinstance(s, Comment))
        assert [c.strip() for c in comments] == ["draft"]
        assert soup.select(".bf-text")[-1].get_text(strip=True) == "after"


# ── Code block ────────────────────────────────────────────────────────────────


class TestCodeRendering:
    def test_pre_code_present(self):
        soup = render(blocks(Code("x = 1")))
        assert soup.find("pre") is not None
        assert soup.find("code") is not None

    def test_language_in_class(self):
        soup = render(blocks(Code("SELECT 1", language="sql")))
        assert "language-sql" in classes(find_one(soup, "code"))

    def test_python_is_highlighted(self):
        soup = render(blocks(Code("def f(x):\n    return x + 1  # add one", language="python")))
        code = find_one(soup, ".bf-code pre code")
        tokens = {(classes(span)[0], span.get_text()) for span in code.find_all("span")}
        assert {("k", "def"), ("nf", "f"), ("k", "return"), ("mi", "1"), ("c1", "# add one")} <= tokens
        assert code.get_text() == "def f(x):\n    return x + 1  # add one"

    def test_sql_is_highlighted(self):
        soup = render(blocks(Code("SELECT name FROM users WHERE id = 'x'", language="sql")))
        tokens = {(classes(span)[0], span.get_text()) for span in find_one(soup, ".bf-code code").find_all("span")}
        assert {("k", "SELECT"), ("k", "FROM"), ("k", "WHERE"), ("s1", "'x'")} <= tokens

    def test_unknown_language_is_plain_text(self):
        soup = render(blocks(Code("a <b> & c", language="no-such-language")))
        code = find_one(soup, ".bf-code code")
        assert code.find_all("span") == []
        assert code.get_text() == "a <b> & c"
        assert "language-no-such-language" in classes(code)

    def test_code_is_escaped(self):
        soup = render(blocks(Code("x = '<script>alert(1)</script>'", language="python")))
        assert soup.select(".bf-code script") == []
        assert "<script>alert(1)</script>" in find_one(soup, ".bf-code code").get_text()

    def test_highlighting_is_deterministic(self):
        b = blocks(Code("for i in range(3):\n    print(i)", language="python"))
        assert render_report(b) == render_report(b)

    def test_caption_rendered(self):
        soup = render(blocks(Code("x", caption="My snippet")))
        assert "My snippet" in soup.get_text()

    def test_no_caption_when_none(self):
        soup = render(blocks(Code("x")))
        assert soup.find(class_="bf-code__caption") is None


# ── BigNumber block ───────────────────────────────────────────────────────────


def test_a_row_of_big_numbers_shares_the_widest_values_width() -> None:
    # Python writes each value's width in em; in a Group, the widest one for all (#271).
    from briefing.renderers.html import value_ems

    soup = parse(bf.stringify(Briefing(
        Group(BigNumber("Revenue", "$4,200,000"), BigNumber("NPS", 41), Group(BigNumber("Deep", 7)), columns=3),
        BigNumber("Alone", "12%"))))
    widths = [attr(v, "style") for v in soup.select(".bf-bignumber__value")]
    assert widths[:2] == [f"--bf-value-ems: {value_ems('$4,200,000'):g}"] * 2  # the row's widest
    assert widths[2:] == [f"--bf-value-ems: {value_ems('7'):g}", f"--bf-value-ems: {value_ems('12%'):g}"]
    assert value_ems("$4,200,000") == pytest.approx(8 * 0.7 + 2 * 0.38)  # digits and $, then two commas
    assert value_ems("") == 1.0


class TestBigNumberColour:
    """The arrow follows is_upward_change; the colour can follow is_positive_intent (#14)."""

    @staticmethod
    def _fragment(block: BigNumber) -> str:
        from briefing.renderers.html import _render_bignumber
        from briefing.renderers.registry import IdGen

        return _render_bignumber(block, IdGen())

    def test_existing_calls_render_unchanged(self):
        # Exact output of 0.1.0 for calls that don't use the new flag, plus the value's width (#271).
        assert self._fragment(BigNumber("Revenue", "$4.2M", change="-12%", is_upward_change=False)) == (
            '<div class="bf-block bf-bignumber"><div class="bf-bignumber__heading">Revenue</div>'
            '<div class="bf-bignumber__value" style="--bf-value-ems: 3.52">$4.2M</div>'
            '<div class="bf-bignumber__change bf-bignumber__change--down">▼ -12%</div></div>'
        )
        assert self._fragment(BigNumber("Users", "142K", change="+3%", is_upward_change=True)) == (
            '<div class="bf-block bf-bignumber"><div class="bf-bignumber__heading">Users</div>'
            '<div class="bf-bignumber__value" style="--bf-value-ems: 2.88">142K</div>'
            '<div class="bf-bignumber__change bf-bignumber__change--up">▲ +3%</div></div>'
        )

    def test_change_without_direction_is_neutral(self):
        soup = render(blocks(BigNumber("Users", "142K", change="+3%")))
        change = find_one(soup, ".bf-bignumber__change")
        assert change.get_text() == "+3%"  # no arrow
        assert classes(change) == ["bf-bignumber__change", "bf-bignumber__change--neutral"]

    @pytest.mark.parametrize(("positive", "tone"), [(True, "good"), (False, "bad")])
    def test_colour_without_direction(self, positive, tone):
        soup = render(blocks(BigNumber("NPS", 41, change="+2", is_positive_intent=positive)))
        change = find_one(soup, ".bf-bignumber__change")
        assert change.get_text() == "+2"
        assert classes(change) == ["bf-bignumber__change", f"bf-bignumber__change--{tone}"]

    @pytest.mark.parametrize(
        ("upward", "positive", "arrow", "tone"),
        [
            (True, True, "▲", "good"),  # went up, and that's good (revenue)
            (True, False, "▲", "bad"),  # went up, and that's bad (return rate)
            (False, True, "▼", "good"),  # went down, and that's good (churn)
            (False, False, "▼", "bad"),  # went down, and that's bad (revenue)
        ],
    )
    def test_arrow_and_colour_are_independent(self, upward, positive, arrow, tone):
        soup = render(blocks(BigNumber("KPI", 1, change="+1%", is_upward_change=upward, is_positive_intent=positive)))
        change = find_one(soup, ".bf-bignumber__change")
        assert change.get_text().startswith(arrow)
        assert f"bf-bignumber__change--{tone}" in classes(change)
        assert f"bf-bignumber__change--{'up' if upward else 'down'}" in classes(change)


class TestBigNumberRendering:
    def test_value_present(self):
        soup = render(blocks(BigNumber("Revenue", "$4.2M")))
        assert "$4.2M" in soup.get_text()

    def test_heading_present(self):
        soup = render(blocks(BigNumber("Revenue", "$4.2M")))
        assert "Revenue" in soup.get_text()

    def test_upward_change_class(self):
        soup = render(blocks(BigNumber("x", 1, change="+5%", is_upward_change=True)))
        assert soup.find(class_="bf-bignumber__change--up") is not None

    def test_downward_change_class(self):
        soup = render(blocks(BigNumber("x", 1, change="-5%", is_upward_change=False)))
        assert soup.find(class_="bf-bignumber__change--down") is not None

    def test_no_change_element_when_absent(self):
        soup = render(blocks(BigNumber("x", 1)))
        assert soup.find(class_="bf-bignumber__change") is None


# ── Alert block ───────────────────────────────────────────────────────────────


class TestAlertRendering:
    @pytest.mark.parametrize("level", list(AlertLevel))
    def test_level_class_present(self, level: AlertLevel):
        soup = render(blocks(Alert("msg", level=level)))
        assert soup.find(class_=f"bf-alert--{level.value}") is not None

    def test_message_rendered(self):
        soup = render(blocks(Alert("Something went wrong.")))
        assert "Something went wrong." in soup.get_text()

    def test_title_rendered_when_set(self):
        soup = render(blocks(Alert("msg", title="Heads up")))
        assert "Heads up" in soup.get_text()
        assert soup.find(class_="bf-alert__title") is not None

    def test_no_title_element_when_absent(self):
        soup = render(blocks(Alert("msg")))
        assert soup.find(class_="bf-alert__title") is None


# ── Group block ───────────────────────────────────────────────────────────────


class TestGroupRendering:
    def test_fl_group_present(self):
        soup = render(blocks(Group(Text("a"), Text("b"), columns=2)))
        assert soup.find(class_="bf-group") is not None

    def test_column_count_in_style(self):
        soup = render(blocks(Group(Text("a"), Text("b"), columns=2)))
        group = find_one(soup, ".bf-group")
        assert "--bf-cols: 2" in attr(group, "style")

    def test_custom_widths_in_style(self):
        soup = render(blocks(Group(Text("a"), Text("b"), columns=2, widths=[3, 1])))
        group = find_one(soup, ".bf-group")
        assert "3fr" in attr(group, "style")
        assert "1fr" in attr(group, "style")

    def test_children_rendered(self):
        soup = render(blocks(Group(Text("**hello**"), Text("world"), columns=2)))
        assert soup.find("strong") is not None


# ── Select block ──────────────────────────────────────────────────────────────


class TestSelectRendering:
    def test_tab_buttons_rendered(self):
        s = Select(Text("a", label="Tab A"), Text("b", label="Tab B"))
        soup = render(blocks(s))
        tabs = soup.find_all(class_="bf-select__tab")
        assert len(tabs) == 2

    def test_tab_labels_used(self):
        s = Select(Text("a", label="First"), Text("b", label="Second"))
        soup = render(blocks(s))
        text = soup.get_text()
        assert "First" in text
        assert "Second" in text

    def test_panels_rendered(self):
        s = Select(Text("content A", label="A"), Text("content B", label="B"))
        soup = render(blocks(s))
        panels = soup.find_all(class_="bf-select__panel")
        assert len(panels) == 2

    def test_dropdown_select_element_present(self):
        s = Select(
            Text("a", label="A"), Text("b", label="B"), type=SelectType.DROPDOWN
        )
        soup = render(blocks(s))
        assert soup.find("select") is not None

    def test_fallback_tab_label(self):
        # No label set on children → should fall back to "Tab N"
        s = Select(Text("a"), Text("b"))
        soup = render(blocks(s))
        assert "Tab 1" in soup.get_text()


# ── Toggle block ──────────────────────────────────────────────────────────────


class TestToggleRendering:
    def test_toggle_header_present(self):
        soup = render(blocks(Toggle(Text("details"), label="Show more")))
        assert soup.find(class_="bf-toggle__header") is not None

    def test_label_in_header(self):
        soup = render(blocks(Toggle(Text("x"), label="Click me")))
        assert "Click me" in soup.get_text()

    def test_body_present(self):
        soup = render(blocks(Toggle(Text("inner content"), label="Toggle")))
        assert soup.find(class_="bf-toggle__body") is not None

    def test_aria_expanded_false_by_default(self):
        soup = render(blocks(Toggle(Text("x"), label="T")))
        header = find_one(soup, ".bf-toggle__header")
        assert attr(header, "aria-expanded") == "false"


# ── public API ────────────────────────────────────────────────────────────────


class TestPublicAPI:
    def test_save_report_writes_file(self, tmp_path):
        report = bf.Briefing(bf.Text("# Hello"))
        dest = tmp_path / "out.html"
        bf.save(report, str(dest), name="Test")
        assert dest.exists()
        assert dest.stat().st_size > 0
        content = dest.read_text(encoding="utf-8")
        assert "<!DOCTYPE html>" in content

    def test_save_report_self_contained(self, tmp_path):
        report = bf.Briefing(bf.Text("hi"))
        dest = tmp_path / "out.html"
        bf.save(report, str(dest))
        soup = parse(dest.read_text(encoding="utf-8"))
        for tag in soup.find_all(src=True):
            assert not str(tag.get("src", "")).startswith("http")

    def test_stringify_report_returns_string(self):
        report = bf.Briefing(bf.Text("hello"))
        result = bf.stringify(report)
        assert isinstance(result, str)
        assert "<!DOCTYPE html>" in result

    def test_save_report_accepts_list(self, tmp_path):
        dest = tmp_path / "out.html"
        bf.save([bf.Text("a"), bf.Text("b")], str(dest))
        assert dest.exists()

    def test_save_report_accepts_single_block(self, tmp_path):
        dest = tmp_path / "out.html"
        bf.save(bf.Text("solo"), str(dest))
        assert dest.exists()

    def test_formatting_applied(self, tmp_path):
        dest = tmp_path / "out.html"
        bf.save(
            bf.Briefing(bf.Text("hi")),
            str(dest),
            formatting=bf.Formatting(accent_color="#cafe00"),
        )
        assert "#cafe00" in dest.read_text(encoding="utf-8")

    def test_width_narrow_in_css(self, tmp_path):
        dest = tmp_path / "out.html"
        bf.save(
            bf.Briefing(bf.Text("hi")),
            str(dest),
            formatting=bf.Formatting(width=Width.NARROW),
        )
        assert "48rem" in dest.read_text(encoding="utf-8")


def test_a_dropdown_points_only_to_panels_it_has() -> None:
    # #29: aria-controls names the shown panel; an empty dropdown has none to name.
    import warnings

    from tests.html_helpers import attr, find_one, parse

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        empty = bf.Select(type="dropdown")
    select = find_one(parse(bf.stringify(bf.Briefing(empty))), "select.bf-select__select")
    assert select.get("aria-controls") is None
    full = parse(bf.stringify(bf.Briefing(bf.Select(bf.Text("a", label="A"), bf.Text("b", label="B"),
                                                    type="dropdown", label="Pick"))))
    select = find_one(full, "select.bf-select__select")
    assert attr(select, "aria-label") == "Pick" and full.find(id=attr(select, "aria-controls")) is not None
