"""Rebuild the map outlines briefing embeds for Plotly's outline maps (#257): ``python tools/update_geo.py``.

Plotly's ``scatter_geo``, ``line_geo`` and ``choropleth`` draw countries, coastlines and US states
from a TopoJSON file per scope and resolution (``world_110m``, ``europe_50m``…), which plotly.js
downloads from cdn.plot.ly when the chart opens. briefing embeds the ones a report needs instead
(``renderers/plot.py``), so the map draws offline. This script writes them to
``src/briefing/static/geo/``, from ``sane-topojson`` (plotly's own build of Natural Earth, the
files plotly.js 2 fetched), pinned below with its checksum:

- the JSON is minified, nothing else changes;
- ``NOTICE.md`` credits Natural Earth (public domain) and carries sane-topojson's MIT licence.

Nothing is fetched when a report renders: run this only to move to another release.
"""
from __future__ import annotations

import base64
import hashlib
import io
import json
import sys
import tarfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "src" / "briefing" / "static" / "geo"

VERSION = "4.0.0"
URL = f"https://registry.npmjs.org/sane-topojson/-/sane-topojson-{VERSION}.tgz"
#: The tarball's ``dist.integrity`` on npm.
INTEGRITY = "sha512-bJILrpBboQfabG3BNnHI2hZl52pbt80BE09u4WhnrmzuF2JbMKZdl62G5glXskJ46p+gxE2IzOwGj/awR4g8AA=="

NOTICE = """# Map outlines

The files in this folder are the outlines Plotly's outline maps draw (`scatter_geo`, `line_geo`,
`choropleth`). briefing embeds the ones a report needs, so the map draws offline (#257).

- **Data:** [Natural Earth](https://www.naturalearthdata.com/), in the public domain.
  Made with Natural Earth. Free vector and raster map data @ naturalearthdata.com.
- **Build:** [sane-topojson](https://github.com/etpinard/sane-topojson) {version}, the files
  plotly.js reads, minified. Rebuilt with `python tools/update_geo.py`.

## sane-topojson's licence

{licence}
"""


def _check(data: bytes) -> None:
    algorithm, expected = INTEGRITY.split("-", 1)
    found = base64.b64encode(hashlib.new(algorithm, data).digest()).decode()
    if found != expected:
        raise SystemExit(f"The download doesn't match {INTEGRITY}: got {algorithm}-{found}. Nothing was written.")


def main() -> int:
    with urllib.request.urlopen(URL, timeout=60) as response:  # noqa: S310 — a pinned https URL
        data = response.read()
    _check(data)
    written = []
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as archive:
        members = {m.name: m for m in archive.getmembers() if m.isfile()}
        licence = archive.extractfile(members["package/LICENSE"]).read().decode()  # type: ignore[union-attr]
        OUT.mkdir(parents=True, exist_ok=True)
        for old in OUT.glob("*.json"):
            old.unlink()
        for name, member in sorted(members.items()):
            if name.startswith("package/dist/") and name.endswith(".json"):
                topology = json.loads(archive.extractfile(member).read())  # type: ignore[union-attr]
                target = OUT / Path(name).name
                target.write_text(json.dumps(topology, separators=(",", ":")), encoding="utf-8")
                written.append(target.name)
    (OUT / "NOTICE.md").write_text(NOTICE.format(version=VERSION, licence=licence.strip()), encoding="utf-8")
    print(f"Wrote {len(written)} outline files and NOTICE.md to {OUT.relative_to(ROOT)}: {', '.join(written)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
