# Starting a report project

`python -m briefing new` writes a project that runs as it is, so a new report starts from a
working one rather than a blank file. It writes a template of the {doc}`../gallery/index`,
by default the pipeline-health report:

```bash
python -m briefing new pipeline-health --title "Pipeline health"
cd pipeline-health
pip install briefing plotly
python build_report.py --open
```

| File | What it holds |
| --- | --- |
| `report.md` | The words, with `{values}` and `::: block` slots (see {doc}`markdown`). |
| `build_report.py` | `load()` reads the data; `build()` works out the numbers and builds the blocks. Its theme is `THEME`, near the top. |
| `README.md` | How to run it. |

Replace `load()` with your own data, and the words in `report.md`. The generated script is
also a good example to point an agent to.

- `--template NAME` starts from another template; `python -m briefing new --list` lists them.
- `--python-only` writes the template in Python alone: `build_report.py` holds the words too.
- `--markdown-only` writes the template in Markdown alone: `report.md` holds every number, table
  and chart's rows, typed in, and `python -m briefing render report.md` draws it (see
  {doc}`markdown-deck`). Nothing works the numbers out, so it suits a report written by hand or
  by an agent, not one rebuilt from data each day.
- `--title` sets the title (by default, the template's name, such as "KPI review"; without
  `--template`, the folder's name), and `--force` replaces the files if they are already there.

## The command line: `bf.run`

`build_report.py` ends with {func}`~briefing.run`, which gives the script its command line
and prints each file it writes, with its size:

```python
if __name__ == "__main__":
    bf.run(lambda: build(load()), out="reports/index.html", name="Pipeline health")
```

- `--out PATH`: where to write the HTML.
- `--open`: open it in the browser afterwards.
- `--max-size SIZE`: the size budget, such as `"25 MB"`, or `none`.
- `--spec`: also save the report's JSON next to it (`index.json`).
- `--diff PREVIOUS.json`: also write what changed since that saved run
  (`index-changes.html`, see {doc}`diff`).

A daily job can then run `python build_report.py --spec --diff reports/yesterday.json`
and keep yesterday's JSON to compare against tomorrow.
