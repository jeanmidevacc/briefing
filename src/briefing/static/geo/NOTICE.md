# Map outlines

The files in this folder are the outlines Plotly's outline maps draw (`scatter_geo`, `line_geo`,
`choropleth`). briefing embeds the ones a report needs, so the map draws offline (#257).

- **Data:** [Natural Earth](https://www.naturalearthdata.com/), in the public domain.
  Made with Natural Earth. Free vector and raster map data @ naturalearthdata.com.
- **Build:** [sane-topojson](https://github.com/etpinard/sane-topojson) 4.0.0, the files
  plotly.js reads, minified. Rebuilt with `python tools/update_geo.py`.

## sane-topojson's licence

The MIT License (MIT)

Copyright (c) 2015  Étienne Tétreault-Pinard

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
