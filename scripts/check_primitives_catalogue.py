#!/usr/bin/env python3
"""Fail when a path the primitives catalogue lists is missing from the tree.

BP-0152 rule 6: the primitives catalogue is checked in CI. This script reads
``docs/internal/primitives-catalogue.md`` and asserts that every path listed in
an entry's code-roots and decision-records columns exists relative to the
repository root. A listed path that is absolute or climbs out with ``..`` is
refused, so the assertion stays relative to the root and never reaches the host
filesystem. It is deliberately stdlib-only so the workflow runs it without
a sync or an install.

Refusals print one ``primitives_catalogue:`` line per problem, naming the
missing path, and exit 1. A catalogue whose listed paths all exist prints one
summary line and exits 0.

What this does not catch, stated so the claim does not outrun it:

* the entry SHAPE — six blocks with identifier, summary, code roots and
  decision records — is pinned by ``tests/test_check_primitives_catalogue.py``,
  not by this job;
* whether an entry still describes the code it points at, and whether a listed
  decision record is still CURRENT: ``.claude/deep-review/`` carries no
  supersession marker, so this check proves each listed record's PATH exists
  and nothing more — BP-0152 rule 6's current-record arm is the named residual;
* whether an entry that needs a paragraph has been linked out to a document
  instead of growing in place — that is BP-0152 rule 9, held by review and the
  rule-10 review cadence.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path, PurePosixPath
from typing import NamedTuple

#: The catalogue's location relative to the repository root.
CATALOGUE_RELPATH = Path("docs/internal/primitives-catalogue.md")

#: One entry row's first cell: a backticked kebab identifier.
_ENTRY_CELL = re.compile(r"^`([a-z0-9]+(?:-[a-z0-9]+)*)`$")
_BACKTICK = re.compile(r"`([^`]+)`")


class Entry(NamedTuple):
    """One primitives-catalogue entry: the four fields the parse pins."""

    identifier: str
    summary: str
    code_roots: tuple[str, ...]
    decision_records: tuple[str, ...]


def _cells(line: str) -> list[str]:
    """A markdown table row's cells, or ``[]`` for a line that is not a row."""
    stripped = line.strip()
    if not stripped.startswith("|") or not stripped.endswith("|"):
        return []
    return [cell.strip() for cell in stripped[1:-1].split("|")]


def parse_catalogue(text: str) -> tuple[Entry, ...]:
    """The catalogue's entry rows, one ``Entry`` per row, in document order.

    An entry row is a table row with exactly four cells whose first cell is a
    backticked kebab identifier. Paths are read only from the code-roots and
    decision-records cells: a backticked token in the summary is prose, not a
    path.
    """
    entries: list[Entry] = []
    for line in text.splitlines():
        cells = _cells(line)
        if len(cells) != 4:
            continue
        match = _ENTRY_CELL.match(cells[0])
        if match is None:
            continue
        entries.append(
            Entry(
                identifier=match.group(1),
                summary=cells[1],
                code_roots=tuple(_BACKTICK.findall(cells[2])),
                decision_records=tuple(_BACKTICK.findall(cells[3])),
            )
        )
    return tuple(entries)


def _listed_paths(entries: tuple[Entry, ...]) -> dict[str, list[str]]:
    """Every listed path mapped to the entries that list it, in first-seen order."""
    listed: dict[str, list[str]] = {}
    for entry in entries:
        for path in (*entry.code_roots, *entry.decision_records):
            listed.setdefault(path, []).append(entry.identifier)
    return listed


def _escapes_root(path: str) -> bool:
    """True when a listed path is absolute or climbs out with ``..``.

    The check asserts existence RELATIVE to the repository root; a path that
    escapes would silently assert against the host filesystem instead.
    """
    posix = PurePosixPath(path)
    return posix.is_absolute() or ".." in posix.parts


def check(root: Path) -> tuple[list[str], int, int]:
    """``(problems, entry count, listed-path count)`` for the catalogue under root."""
    try:
        text = (root / CATALOGUE_RELPATH).read_text(encoding="utf-8")
    except OSError as exc:
        return ([f"cannot read {CATALOGUE_RELPATH}: {exc}"], 0, 0)
    entries = parse_catalogue(text)
    if not entries:
        return ([f"{CATALOGUE_RELPATH} lists no entries."], 0, 0)
    listed = _listed_paths(entries)
    problems: list[str] = []
    for path in listed:
        if _escapes_root(path):
            problems.append(f"path '{path}' escapes the repository root.")
        elif not (root / path).exists():
            problems.append(f"missing path '{path}' (listed by {_join(listed[path])}).")
    return (problems, len(entries), len(listed))


def _join(identifiers: list[str]) -> str:
    return ", ".join(f"`{identifier}`" for identifier in identifiers)


def problems(root: Path) -> list[str]:
    """Every problem with the primitives catalogue under ``root``, in path order."""
    found, _entries, _paths = check(root)
    return found


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Check that every path the primitives catalogue lists exists."
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=None,
        help="repository root to check against (default: this repository)",
    )
    args = parser.parse_args(argv)
    root = args.root if args.root is not None else Path(__file__).resolve().parents[1]
    found, entries, paths = check(root)
    for problem in found:
        print(f"primitives_catalogue: {problem}", file=sys.stderr)
    if found:
        return 1
    print(f"primitives_catalogue: {entries} entries, {paths} paths, all present.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
