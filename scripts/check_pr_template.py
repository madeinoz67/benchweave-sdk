#!/usr/bin/env python3
"""Fail a pull request whose required template sections are empty.

BP-0153 rule 8: the pull request template is enforced, not trusted. This
script reads a pull-request body and checks it against
``.github/PULL_REQUEST_TEMPLATE.md``. It is deliberately stdlib-only so the
workflow runs it without a sync or an install.

The author owns every section checked here. ``Reviewer check`` is excluded on
purpose: it is the reviewer's field, and gating an author on it would make the
reviewer's tick a rubber stamp.

Refusals print one ``pr_template:`` line per problem and exit 1. A body that
satisfies the template prints one line and exits 0.

What this does not catch, stated so the claim does not outrun it: whether the
prose is true or useful. ``fixed it`` passes Intent; a reviewer still has to
read the change.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

#: Sections an author must fill. Keep in step with the template's headings;
#: ``tests/test_check_pr_template.py`` pins the two surfaces together.
REQUIRED_SECTIONS = (
    "Intent",
    "Door",
    "What the change does",
    "System recap",
    "Cleanup",
    "Verification",
    "Issue link",
    "Deferrals",
)

_GRADES = frozenset({"composes", "extends", "adds"})
_COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)
_HEADING = re.compile(r"^##[ \t]+(.+?)[ \t]*$", re.MULTILINE)
_BOX = re.compile(r"^[ \t]*[-*][ \t]+\[([ xX])\][ \t]*(.*)$", re.MULTILINE)
_SEPARATOR = re.compile(r"^:?-{3,}:?$")
_ISSUE_REF = re.compile(
    r"#\d+\b|https://github\.com/[\w.-]+/[\w.-]+/issues/\d+"
)
_DOOR_CHOICE = re.compile(r"\b(?:Two-way|One-way)\b", re.IGNORECASE)
_CLEANUP_CHOICE = re.compile(
    r"Nothing left over|Something to remove later|Removed in this change"
)
_DEFERRAL_CHOICE = re.compile(r"No deferrals|Deferrals, each with its issue")


def split_sections(body: str) -> dict[str, str]:
    """The body's level-two sections, keyed by heading. HTML comments are
    removed first so guidance text can never make an empty section look
    filled."""
    text = _COMMENT.sub(" ", body)
    matches = list(_HEADING.finditer(text))
    sections: dict[str, str] = {}
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        sections[match.group(1)] = text[match.end() : end]
    return sections


def _boxes(section: str) -> list[tuple[bool, str]]:
    """The section's checkboxes as ``(is_checked, label)``."""
    return [
        (match.group(1) in "xX", match.group(2).strip())
        for match in _BOX.finditer(section)
    ]


def _table_rows(section: str, first_header: str) -> list[list[str]]:
    """Data rows of every pipe table in the section: the header row and the
    separator row are dropped."""
    rows: list[list[str]] = []
    for line in section.splitlines():
        stripped = line.strip()
        if not stripped.startswith("|"):
            continue
        cells = [cell.strip() for cell in stripped.strip("|").split("|")]
        if cells and all(_SEPARATOR.match(cell) for cell in cells if cell):
            continue
        if cells and cells[0].lower() == first_header.lower():
            continue
        rows.append(cells)
    return rows


def _check_text(name: str, section: str) -> list[str]:
    if not section.strip():
        return [f"{name}: the section is empty."]
    return []


def _check_door(section: str) -> list[str]:
    chosen = [
        label
        for checked, label in _boxes(section)
        if checked and _DOOR_CHOICE.search(label)
    ]
    problems: list[str] = []
    if len(chosen) != 1:
        return ["Door: tick exactly one of Two-way or One-way."]
    if not re.search(r"One-way", chosen[0], re.IGNORECASE):
        return problems
    for label, guidance in (
        ("Cannot be undone", "name what cannot be undone"),
        ("Cost to reverse", "state the cost of reversing it"),
        ("If this is wrong", "state what happens if it is wrong"),
    ):
        match = re.search(
            rf"{re.escape(label)}:[ \t]*(.*)$", section, re.MULTILINE
        )
        if match is None or not match.group(1).strip():
            problems.append(f"Door: one-way needs '{label}:' filled — {guidance}.")
    return problems


def _check_system_recap(section: str) -> list[str]:
    problems: list[str] = []
    graded = 0
    for cells in _table_rows(section, "Building block"):
        if all(not cell for cell in cells):
            continue  # the template's placeholder row
        if len(cells) < 3 or not all(cells[:3]):
            problems.append(
                "System recap: every row needs a building block, a grade and a why."
            )
            continue
        grade = cells[1].lower()
        if grade not in _GRADES:
            problems.append(
                f"System recap: grade '{cells[1]}' must be composes, extends or adds."
            )
            continue
        graded += 1
    if graded == 0 and not problems:
        problems.append("System recap: add at least one building block row.")
    return problems


def _check_cleanup(section: str) -> list[str]:
    chosen = [
        label
        for checked, label in _boxes(section)
        if checked and _CLEANUP_CHOICE.search(label)
    ]
    if len(chosen) != 1:
        return ["Cleanup: tick exactly one of the three declarations."]
    if "Something to remove later" in chosen[0] and not _ISSUE_REF.search(section):
        return [
            "Cleanup: name the issue that tracks what is left to remove, as #N."
        ]
    return []


def _check_verification(section: str) -> list[str]:
    problems: list[str] = []
    recorded = 0
    for cells in _table_rows(section, "Command"):
        if all(not cell for cell in cells):
            continue
        if len(cells) < 2 or not all(cells[:2]):
            problems.append(
                "Verification: every row records a command and its actual result."
            )
            continue
        recorded += 1
    if recorded == 0 and not problems:
        problems.append("Verification: record at least one command and its result.")
    return problems


def _check_issue_link(section: str) -> list[str]:
    if not _ISSUE_REF.search(section):
        return ["Issue link: reference the tracker issue as #N (or its URL)."]
    return []


def _check_deferrals(section: str) -> list[str]:
    chosen = [
        label
        for checked, label in _boxes(section)
        if checked and _DEFERRAL_CHOICE.search(label)
    ]
    if len(chosen) != 1:
        return ["Deferrals: tick exactly one of 'No deferrals' or the deferral line."]
    if "Deferrals" in chosen[0] and not _ISSUE_REF.search(section):
        return ["Deferrals: each deferral names its open issue as #N."]
    return []


_TEXT_SECTIONS = ("Intent", "What the change does")


def problems(body: str) -> list[str]:
    """Every problem with the body against the template, in section order."""
    sections = split_sections(body)
    found = [
        f"missing section '## {name}'."
        for name in REQUIRED_SECTIONS
        if name not in sections
    ]
    for name in REQUIRED_SECTIONS:
        section = sections.get(name)
        if section is None:
            continue
        if name in _TEXT_SECTIONS:
            found.extend(_check_text(name, section))
        elif name == "Door":
            found.extend(_check_door(section))
        elif name == "System recap":
            found.extend(_check_system_recap(section))
        elif name == "Cleanup":
            found.extend(_check_cleanup(section))
        elif name == "Verification":
            found.extend(_check_verification(section))
        elif name == "Issue link":
            found.extend(_check_issue_link(section))
        elif name == "Deferrals":
            found.extend(_check_deferrals(section))
    return found


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Check a pull-request body against the template."
    )
    parser.add_argument(
        "--body-file",
        required=True,
        type=Path,
        help="file holding the pull-request body",
    )
    args = parser.parse_args(argv)
    try:
        body = args.body_file.read_text(encoding="utf-8")
    except OSError as exc:
        print(f"pr_template: cannot read {args.body_file}: {exc}", file=sys.stderr)
        return 1
    found = problems(body)
    for problem in found:
        print(f"pr_template: {problem}", file=sys.stderr)
    if found:
        return 1
    print("pr_template: all required sections are filled.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
