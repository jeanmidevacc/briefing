"""Sphinx configuration for the briefing documentation."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent / "_ext"))

from briefing import __version__  # noqa: E402

project = "briefing"
author = "jeanmidevacc"
copyright = "2026, jeanmidevacc"
release = __version__
version = ".".join(__version__.split(".")[:2])

extensions = [
    "sphinx.ext.autodoc",
    "sphinx.ext.napoleon",
    "sphinx.ext.viewcode",
    "myst_parser",
    "sphinx_copybutton",  # a copy button on code blocks, for the agent prompt (#234)
    "briefing_example",  # docs/_ext: live report examples
    "llms",  # docs/_ext: llms.txt and llms-full.txt, the reference for agents (#32)
    "briefing_skills",  # docs/_ext: the skills python -m briefing skill --markdown writes (#321)
]

source_suffix = {".rst": "restructuredtext", ".md": "markdown"}
exclude_patterns = ["_build", "_ext", "skills", "agent-skills/worked-example"]
# skills/: example SKILL.md files, shown by literalinclude; agent-skills/worked-example/: one real run (#323)

# Autodoc: document what each page lists, in source order, with base classes.
autodoc_member_order = "bysource"
autodoc_default_options = {"members": True, "undoc-members": False, "show-inheritance": True}
autodoc_typehints = "description"
autodoc_typehints_description_target = "documented"

# Napoleon: the codebase uses Google-style docstrings only.
napoleon_google_docstring = True
napoleon_numpy_docstring = False

myst_enable_extensions = ["colon_fence"]

html_theme = "furo"
html_title = f"briefing {release}"
html_static_path = ["_static"]
