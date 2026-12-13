"""The core package must import and render with no visualisation library present.

`plotly` / `altair` / `bokeh` / `matplotlib` are optional: the `Plot` block
imports one only when handed a figure from it, and the report grammar itself
(Text, Table, BigNumber, layout, ...) must not need any of them.

Run in a subprocess so the block on those imports is airtight regardless of what
the test session has already imported.
"""
from __future__ import annotations

import json
import subprocess
import sys
import textwrap
from pathlib import Path

_VIZ_LIBS = ("plotly", "altair", "bokeh", "matplotlib", "seaborn", "plotnine")

_SCRIPT = textwrap.dedent(
    """
    import sys

    class _Blocked:
        def find_spec(self, name, path=None, target=None):
            root = name.split(".")[0]
            if root in {blocked!r}:
                raise ImportError(f"{{name}} is blocked for this test")
            return None

    sys.meta_path.insert(0, _Blocked())
    for _m in list(sys.modules):
        if _m.split(".")[0] in {blocked!r}:
            del sys.modules[_m]

    import datetime
    import briefing as bf

    for _m in {blocked!r}:
        assert _m not in sys.modules, f"importing briefing pulled in {{_m}}"

    report = bf.Briefing(
        bf.Text("# Offline report"),
        bf.Group(
            bf.BigNumber("Rows", 1234),
            bf.BigNumber("Cols", 7),
            columns=2,
        ),
        bf.Alert("No plotting library installed — core still renders.", level="info"),
        bf.Table({{"a": [1, 2, 3], "b": [4, 5, 6]}}),
    )
    html = bf.stringify(report, now=datetime.datetime(2020, 1, 1))
    assert "<table" in html
    assert "Offline report" in html
    print("OK", len(html))
    """
).format(blocked=set(_VIZ_LIBS))


def test_core_imports_and_renders_without_viz_libraries() -> None:
    result = subprocess.run(
        [sys.executable, "-c", _SCRIPT],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, (
        f"core failed without visualisation libraries\n"
        f"STDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
    )
    assert result.stdout.startswith("OK ")


def test_importing_briefing_doesnt_import_pandas() -> None:
    # pandas is a core dependency (#40), but a report without tables never loads it.
    script = "import sys, briefing; assert 'pandas' not in sys.modules and 'numpy' not in sys.modules"
    subprocess.run([sys.executable, "-c", script], check=True)


# ── Markdown files and the charts extra (#317) ───────────────────────────────

_BLOCK = textwrap.dedent(
    """
    import sys

    class _Blocked:
        def find_spec(self, name, path=None, target=None):
            if name.split(".")[0] in {blocked!r}:
                raise ImportError(f"{{name}} is blocked for this test")
            return None

    sys.meta_path.insert(0, _Blocked())
    from briefing._cli import main
    code = main(sys.argv[1:])
    for _m in {blocked!r}:
        assert _m not in sys.modules, f"pulled in {{_m}}"
    sys.exit(code)
    """
).format(blocked=set(_VIZ_LIBS))

_WITHOUT_CHARTS = "---\ntitle: Q4 review\n---\n\n## Revenue fell 11%\n\n::: kpis\nRevenue | $6,600 | -11.4%\n:::\n"
_WITH_A_CHART = _WITHOUT_CHARTS + "\n## November was best\n\n```chart bar\nmonth, revenue\nOct, 5020\nNov, 7380\n```\n"


def _cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, "-c", _BLOCK, *args], capture_output=True, text=True, check=False)


def test_a_markdown_file_without_charts_needs_no_chart_library(tmp_path: Path) -> None:
    path = tmp_path / "q4.md"
    path.write_text(_WITHOUT_CHARTS, encoding="utf-8")
    assert _cli("validate", str(path)).returncode == 0
    result = _cli("render", str(path))
    assert result.returncode == 0, result.stderr
    assert (tmp_path / "q4.html").exists()


def test_a_chart_without_its_library_gives_the_install_line_before_drawing(tmp_path: Path) -> None:
    path = tmp_path / "q4.md"
    path.write_text(_WITH_A_CHART, encoding="utf-8")
    result = _cli("validate", str(path), "--json")
    assert result.returncode == 1
    [problem] = json.loads(result.stdout)
    assert (problem["severity"], problem["code"], problem["path"]) == ("error", "missing-library", "q4.md:13")
    assert problem["hint"] == 'Install it with: pip install "briefing[charts]"'
    result = _cli("render", str(path))
    assert result.returncode == 1 and 'pip install "briefing[charts]"' in result.stderr
    assert not (tmp_path / "q4.html").exists()
