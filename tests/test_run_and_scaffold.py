"""bf.run and python -m briefing new (#193)."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

import briefing as bf
from briefing._cli import main
from tests.contract import RULES, parse_report


def _report(value: int = 1) -> bf.Briefing:
    return bf.Briefing(bf.BigNumber("N", value, name="n"), bf.Text("Hello"))


def test_run_writes_the_report_and_says_so(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    out = tmp_path / "reports" / "index.html"
    path = bf.run(_report, out=out, name="Daily", argv=[])
    assert path == out and out.is_file() and "<title>Daily</title>" in out.read_text(encoding="utf-8")
    assert capsys.readouterr().out.startswith(f"{out}: ")


def test_run_options(tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch) -> None:
    opened: list[str] = []
    monkeypatch.setattr("webbrowser.open", opened.append)
    first = tmp_path / "a.html"
    bf.run(lambda: _report(1), argv=["--out", str(first), "--spec", "--max-size", "none"])
    spec = json.loads(first.with_suffix(".json").read_text(encoding="utf-8"))
    assert spec["blocks"][0]["value"] == 1
    second = tmp_path / "b.html"
    bf.run(lambda: [bf.BigNumber("N", 2, name="n"), bf.Text("Hello")],
           argv=["--out", str(second), "--diff", str(first.with_suffix(".json")), "--open"])
    changes = (tmp_path / "b-changes.html").read_text(encoding="utf-8")
    assert "1 block changed" in changes and opened == [second.resolve().as_uri()]
    printed = capsys.readouterr().out
    assert "a.json" in printed and "b-changes.html" in printed


def test_spec_warns_when_json_cant_hold_the_report(tmp_path: Path) -> None:
    frame = pd.DataFrame({"a": [2, 1]}).sort_values("a")  # an index of its own: not inline
    with pytest.warns(UserWarning, match=r"--spec: datatable-1 can't be written into JSON"):
        bf.run(lambda: bf.Briefing(bf.DataTable(frame)), argv=["--out", str(tmp_path / "r.html"), "--spec"])


def test_diff_says_when_the_saved_json_isnt_the_whole_report(tmp_path: Path,
                                                              capsys: pytest.CaptureFixture[str]) -> None:
    # A Styler can't be written into JSON: --diff used to fail with a traceback (#278).
    styled = pd.DataFrame({"a": [1.5, 2.25]}).style.format("{:.1f}")
    out = tmp_path / "r.html"
    with pytest.warns(UserWarning, match="a pandas Styler"):
        bf.run(lambda: bf.Briefing(bf.Table(styled)), argv=["--out", str(out), "--spec"])
    with pytest.raises(SystemExit) as stop:
        bf.run(lambda: bf.Briefing(bf.Table(styled)), argv=["--out", str(out), "--diff", str(out.with_suffix(".json"))])
    assert stop.value.code == 1
    err = capsys.readouterr().err
    assert "error: --diff:" in err and "doesn't hold table-1" in err and "DataTable(formats=)" in err


def _deck() -> bf.deck.Deck:
    return bf.deck.Deck(bf.deck.Cover("Q4"), bf.deck.Slide(bf.BigNumber("N", 1), title="One"))


def test_run_saves_a_deck_when_build_returns_one(tmp_path: Path, capsys: pytest.CaptureFixture[str],
                                                  monkeypatch: pytest.MonkeyPatch) -> None:
    opened: list[str] = []
    monkeypatch.setattr("webbrowser.open", opened.append)
    out = tmp_path / "reports" / "index.html"
    assert bf.run(_deck, out=out, name="Q4 review", argv=["--spec", "--open"]) == out
    html = out.read_text(encoding="utf-8")
    assert "data-bf-deck" in html and "<title>Q4 review</title>" in html and html.count("data-bf-slide=") == 2
    spec = json.loads(out.with_suffix(".json").read_text(encoding="utf-8"))
    assert [slide.get("type") for slide in spec["slides"]] == ["Cover", None]
    assert opened == [out.resolve().as_uri()]
    printed = capsys.readouterr().out
    assert f"{out}: " in printed and "index.json" in printed


@pytest.mark.parametrize("flag", [["--diff", "previous.json"], ["--deck"]])
def test_report_only_options_are_errors_for_a_deck(tmp_path: Path, flag: list[str],
                                                   capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as stop:
        bf.run(_deck, out=tmp_path / "index.html", argv=flag)
    assert stop.value.code == 2
    assert f"error: {flag[0]} is for reports, and this script builds a deck." in capsys.readouterr().err
    assert not (tmp_path / "index.html").exists()


def _digest() -> bf.email.Digest:
    return bf.email.Digest(bf.Text("**2 sources** below target."), bf.BigNumber("Calls", 1284))


def test_run_writes_an_email_to_look_at_and_its_message(tmp_path: Path, capsys: pytest.CaptureFixture[str],
                                                         monkeypatch: pytest.MonkeyPatch) -> None:
    opened: list[str] = []
    monkeypatch.setattr("webbrowser.open", opened.append)
    out = tmp_path / "reports" / "index.html"
    assert bf.run(_digest, out=out, name="Daily digest", argv=["--open"]) == out
    assert "<title>Daily digest</title>" in out.read_text(encoding="utf-8")
    message = out.with_suffix(".eml").read_text(encoding="utf-8")
    assert "Subject: Daily digest" in message
    assert opened == [out.resolve().as_uri()]
    printed = capsys.readouterr().out
    assert f"{out}: " in printed and "index.eml: " in printed


@pytest.mark.parametrize("flag", [["--spec"], ["--diff", "previous.json"], ["--deck"]])
def test_report_only_options_are_errors_for_an_email(tmp_path: Path, flag: list[str],
                                                     capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as stop:
        bf.run(_digest, out=tmp_path / "index.html", argv=flag)
    assert stop.value.code == 2
    assert f"error: {flag[0]} is for reports, and this script builds an email." in capsys.readouterr().err


def test_deck_also_writes_a_draft_deck(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    out = tmp_path / "index.html"
    report = bf.Briefing(bf.Page(bf.Text("## One\n\na\n\n## Two\n\nb"), title="Summary", name="summary"))
    with pytest.warns(bf.ExperimentalWarning):
        from briefing import _experimental

        _experimental._warned.discard("bf.deck.from_report")
        bf.run(lambda: report, out=out, name="Daily", argv=["--deck"])
    deck = tmp_path / "index-deck.html"
    html = deck.read_text(encoding="utf-8")
    assert "data-bf-deck" in html and "<title>Daily</title>" in html and html.count('data-bf-slide=') == 2
    assert f"{deck}:" in capsys.readouterr().out


def test_run_rejects_a_bad_size(tmp_path: Path) -> None:
    with pytest.raises(SystemExit):
        bf.run(_report, argv=["--out", str(tmp_path / "r.html"), "--max-size", "huge"])


# ── python -m briefing new ────────────────────────────────────────────────────


def test_new_writes_a_project(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    folder = tmp_path / "pipeline-health"
    assert main(["new", str(folder)]) == 0
    assert sorted(p.name for p in folder.iterdir()) == ["README.md", "build_report.py", "report.md"]
    assert 'TITLE = "Pipeline health"' in (folder / "build_report.py").read_text(encoding="utf-8")
    assert "python build_report.py --open" in capsys.readouterr().out  # the pipeline-health template (#278)


def test_a_template_gives_its_own_name_as_the_title(tmp_path: Path) -> None:
    """#311: `new some-folder --template kpi-review` is titled "KPI review", not "Some folder"."""
    def title(folder: Path) -> str:
        script = (folder / "build_report.py").read_text(encoding="utf-8")
        return script.split("TITLE = ", 1)[1].split("\n", 1)[0]

    main(["new", str(tmp_path / "some-folder"), "--template", "kpi-review"])
    assert title(tmp_path / "some-folder") == '"KPI review"'
    assert "# KPI review" in (tmp_path / "some-folder" / "README.md").read_text(encoding="utf-8")
    main(["new", str(tmp_path / "mine"), "--template", "kpi-review", "--title", "Sales in May"])
    assert title(tmp_path / "mine") == '"Sales in May"'  # --title still wins
    main(["new", str(tmp_path / "my-report")])  # without --template: the folder's name, as before
    assert title(tmp_path / "my-report") == '"My report"'


def test_new_wont_overwrite_without_force(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    main(["new", str(tmp_path), "--title", "One"])
    assert main(["new", str(tmp_path), "--title", "Two"]) == 1
    assert "already holds build_report.py" in capsys.readouterr().err
    assert main(["new", str(tmp_path), "--title", 'Two "quoted"', "--force"]) == 0
    assert "TITLE = 'Two \"quoted\"'" in (tmp_path / "build_report.py").read_text(encoding="utf-8")


def test_the_new_project_runs_and_its_report_keeps_the_contract(tmp_path: Path) -> None:
    main(["new", str(tmp_path / "demo"), "--title", "Demo"])
    project = tmp_path / "demo"
    done = subprocess.run([sys.executable, "build_report.py", "--spec"], cwd=project, capture_output=True,
                          text=True, timeout=300, check=False)
    assert done.returncode == 0, done.stderr
    assert not done.stderr.strip(), done.stderr  # no warning either
    html = (project / "reports" / "index.html").read_text(encoding="utf-8")
    soup = parse_report(html)
    for rule in RULES.values():
        rule(soup)
    assert "The last run, on November 20, 2026, loaded" in soup.get_text()
    again = subprocess.run([sys.executable, "build_report.py", "--diff", "reports/index.json"], cwd=project,
                           capture_output=True, text=True, timeout=300, check=False)
    assert again.returncode == 0, again.stderr
    assert "Nothing changed" in (project / "reports" / "index-changes.html").read_text(encoding="utf-8")


