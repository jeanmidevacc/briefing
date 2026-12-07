briefing.inputs
===============

Fields declared in Python whose values a report's own HTML uses in the browser: a
sentence, a CSS gauge or a script follows them. Experimental: what they render may change
in any release, without a deprecation period. See the :doc:`../guides/inputs` guide for
the HTML side (``data-bf-value``, the CSS variables and ``briefing.inputs.watch``).

.. currentmodule:: briefing.inputs

.. autoclass:: Slider
.. autoclass:: Range
.. autoclass:: Number
.. autoclass:: Text
.. autoclass:: Switch
.. autoclass:: Choice
.. autoclass:: Bar
.. autoclass:: Input
