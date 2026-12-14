"""The skills ``python -m briefing skill --markdown`` writes, shown as they are (#321).

``briefing-skill`` takes an output (deck, report or email) and shows that skill's ``SKILL.md``
from the installed briefing, so the page can't drift from what the command writes.
"""
from __future__ import annotations

import typing as t

from docutils import nodes
from sphinx.application import Sphinx
from sphinx.util.docutils import SphinxDirective


class SkillDirective(SphinxDirective):
    required_arguments = 1

    def run(self) -> list[nodes.Node]:
        from briefing._mdreference import skill

        text = skill(self.arguments[0])
        block = nodes.literal_block(text, text)
        block["language"] = "markdown"
        return [block]


def setup(app: Sphinx) -> dict[str, t.Any]:
    app.add_directive("briefing-skill", SkillDirective)
    return {"parallel_read_safe": True, "parallel_write_safe": True}
