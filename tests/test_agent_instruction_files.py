"""BP-0015 rule 11 — the agent instruction file's size cap is a control.

``AGENTS.md`` is read at the start of every session, so BP-0015 rule 6 makes its
size a project number and rule 11 makes the number a static check rather than a
reviewer noticing growth. This module is that check: the cap below is the
project number, and a change that grows the file past it fails here.

The cap applies to ``AGENTS.md`` — the tool-neutral instruction file. The
tool-specific files (``CLAUDE.md``) route to it and carry the tool's own
conventions, so they are not capped by this check.

What this does not catch, stated so the claim does not outrun it: rule 11's
"a pull request cannot raise or remove the limit for itself" arm. The constant
lives in this test, so a pull request that edits this module could raise it; the
protection there is the diff a reviewer sees, not a mechanism. A CODEOWNERS
rule on this file is what would close it, and no such rule exists today.
"""

from __future__ import annotations

from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

#: The project number for ``AGENTS.md`` (BP-0015 rule 6's brief shape).
AGENTS_MD_LINE_CAP = 200


def test_agents_md_is_within_its_line_cap() -> None:
    text = (REPO / "AGENTS.md").read_text(encoding="utf-8")
    lines = text.splitlines()
    assert len(lines) <= AGENTS_MD_LINE_CAP, (
        f"AGENTS.md has {len(lines)} lines; the cap is {AGENTS_MD_LINE_CAP} "
        "(BP-0015 rule 11). Move detail to the document the line points at."
    )
