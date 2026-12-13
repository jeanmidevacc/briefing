class BriefingError(Exception):
    """Raised for invalid input; the message says what to pass instead.

    Example::

        try:
            bf.Group("a", "b", columns=2, widths=[1])  # one width for two columns
        except bf.BriefingError as exc:
            print(exc)
    """


class OnlineMapWarning(UserWarning):
    """Warns that a chart's map loads its tiles from the internet, so it stays blank offline (#257).

    ``bf.Plot`` warns it for Plotly's tile maps (``px.scatter_map``, ``px.density_map``,
    ``px.choropleth_map`` and the older ``*_mapbox`` ones) and for Bokeh's tile sources;
    ``bf.validate`` reports it as ``online-map``. Plotly's outline maps (``px.scatter_geo``,
    ``px.line_geo``, ``px.choropleth``) work offline: briefing embeds their outlines.

    Example::

        import warnings
        warnings.filterwarnings("ignore", category=bf.OnlineMapWarning)
    """
