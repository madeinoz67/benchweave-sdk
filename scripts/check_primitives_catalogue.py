#!/usr/bin/env python3
"""Fail when the primitives catalogue is stale or names a path that is gone.

BP-0152 rule 6: the primitives catalogue is checked in CI. The catalogue is a
directory of YAML files, ``docs/internal/primitives-catalogue/``: one entry per
file, each in the shape BP-0152's example gives, plus ``catalogue.yaml`` for the
owner, the review cadence, the cited practices and the known limitations.

This script asserts that:

* ``catalogue.yaml`` exists and states an owner, a review cadence and a next
  review date;
* every entry has the eight fields (``id``, ``group``, ``name``, ``summary``,
  ``roots``, ``code``, ``docs``, ``adrs``), all non-empty, and no two entries
  share an id;
* every ``roots`` path is an existing DIRECTORY, and every ``code``, ``docs``
  or ``adrs`` path exists relative to the repository root. A listed path that is
  absolute or climbs out with ``..`` is refused, so the assertion stays relative
  to the root and never reaches the host filesystem;
* the entry set equals the subsystems ``CLAUDE.md``'s Architecture map declares.
  That is the code-host-derived arm of BP-0152 rule 8: the repository's own map
  is the source of truth for the block inventory, so a subsystem added to the
  map without an entry, or an entry with no map row, reddens.

Refusals print one ``primitives_catalogue:`` line per problem and exit 1. A
catalogue whose entries are well formed and whose listed paths all exist prints
one summary line and exits 0.

The loader is PyYAML, pinned at the version the ``primitives-catalogue`` CI job
installs. It replaced a stdlib-only Markdown-table reader when the catalogue
moved to YAML only, because the entry shape (groups, roots, docs and adrs per
primitive) does not fit a four-column table.

What this does not catch, stated so the claim does not outrun it:

* whether an entry still describes the code it points at, and whether a listed
  decision record is still CURRENT: ``.claude/deep-review/`` carries no
  supersession marker, so this check proves each listed record's PATH exists
  and nothing more — BP-0152 rule 6's current-record arm is the named residual;
* whether an entry that needs a paragraph has been linked out to a document
  instead of growing in place — BP-0152 rule 9, held by review and the rule-10
  review cadence;
* the entry summaries, docs and decision records are authored, not generated.
  Rule 8's generation arm covers the block inventory only (below); a module
  added to a primitive's root is not discovered into an entry automatically.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path, PurePosixPath
from typing import Any, NamedTuple

import yaml

#: The catalogue directory, relative to the repository root.
CATALOGUE_DIR_RELPATH = Path("docs/internal/primitives-catalogue")

#: The metadata file that is not an entry.
METADATA_FILENAME = "catalogue.yaml"

#: The repository map the block inventory is derived from (BP-0152 rule 8).
MAP_RELPATH = Path("CLAUDE.md")
MAP_HEADING = "### Architecture map"

#: Every field an entry must state.
REQUIRED_FIELDS = ("id", "group", "name", "summary", "roots", "code", "docs", "adrs")

#: The fields whose values are paths checked against the tree.
LIBRARY_FIELDS = ("roots", "code", "docs", "adrs")

#: The metadata fields the catalogue must state (BP-0152 rule 10).
REQUIRED_METADATA = ("owner", "review", "next_review")


class Entry(NamedTuple):
    """One primitives-catalogue entry: the eight fields the parse pins."""

    identifier: str
    group: str
    name: str
    summary: str
    roots: tuple[str, ...]
    code_roots: tuple[str, ...]
    docs: tuple[str, ...]
    decision_records: tuple[str, ...]

    def paths(self) -> tuple[str, ...]:
        """Every path this entry lists, in field order."""
        return self.roots + self.code_roots + self.docs + self.decision_records


def _load_yaml(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def _missing(value: Any) -> bool:
    """True when a required field holds nothing."""
    if value is None:
        return True
    if isinstance(value, str):
        return not value.strip()
    if isinstance(value, (list, tuple)):
        return not value
    return False


def _parse_entry(filename: str, record: Any) -> tuple[Entry | None, list[str]]:
    """``(entry, problems)`` for one YAML record read from ``filename``."""
    if not isinstance(record, dict):
        return None, [f"{filename}: an entry is not a mapping."]
    problems: list[str] = []
    for field in REQUIRED_FIELDS:
        if _missing(record.get(field)):
            problems.append(f"{filename}: missing or empty '{field}'.")
    for field in LIBRARY_FIELDS:
        value = record.get(field)
        if value is not None and not (
            isinstance(value, list) and all(isinstance(item, str) for item in value)
        ):
            problems.append(f"{filename}: '{field}' must be a list of paths.")
    if problems:
        return None, problems
    return (
        Entry(
            identifier=str(record["id"]).strip(),
            group=str(record["group"]).strip(),
            name=str(record["name"]).strip(),
            summary=str(record["summary"]).strip(),
            roots=tuple(record["roots"]),
            code_roots=tuple(record["code"]),
            docs=tuple(record["docs"]),
            decision_records=tuple(record["adrs"]),
        ),
        [],
    )


def load_entries(directory: Path) -> tuple[tuple[Entry, ...], list[str]]:
    """Every entry in ``directory``, in filename order, with the parse problems.

    An entry file holds one mapping. A list of mappings is accepted too, so a
    file may group entries without changing the entry shape.
    """
    entries: list[Entry] = []
    problems: list[str] = []
    for path in sorted(directory.glob("*.yaml")):
        if path.name == METADATA_FILENAME:
            continue
        try:
            document = _load_yaml(path)
        except yaml.YAMLError as exc:
            problems.append(f"{path.name}: not valid YAML: {exc}")
            continue
        records = document if isinstance(document, list) else [document]
        for record in records:
            entry, entry_problems = _parse_entry(path.name, record)
            problems.extend(entry_problems)
            if entry is not None:
                entries.append(entry)
    return tuple(entries), problems


def _metadata_problems(directory: Path) -> list[str]:
    """Every problem with ``catalogue.yaml`` under ``directory``."""
    path = directory / METADATA_FILENAME
    if not path.is_file():
        return [f"{METADATA_FILENAME}: missing from {CATALOGUE_DIR_RELPATH}."]
    try:
        document = _load_yaml(path)
    except yaml.YAMLError as exc:
        return [f"{METADATA_FILENAME}: not valid YAML: {exc}"]
    if not isinstance(document, dict):
        return [f"{METADATA_FILENAME}: not a mapping."]
    return [
        f"{METADATA_FILENAME}: missing or empty '{field}'."
        for field in REQUIRED_METADATA
        if _missing(document.get(field))
    ]


def _slugify(label: str) -> str:
    """A subsystem label's identifier: lower case, runs of non-alnum as one dash."""
    return re.sub(r"[^a-z0-9]+", "-", label.strip().lower()).strip("-")


def _expected_blocks(root: Path) -> tuple[str, ...] | None:
    """The subsystems ``CLAUDE.md``'s Architecture map declares, or ``None``.

    ``None`` means the file or the heading is absent, so the inventory arm has no
    source to compare against and abstains. A heading that is present but
    declares no rows is a problem the caller reports.
    """
    try:
        text = (root / MAP_RELPATH).read_text(encoding="utf-8")
    except OSError:
        return None
    lines = text.splitlines()
    if MAP_HEADING not in lines:
        return None
    blocks: list[str] = []
    started = False
    for line in lines[lines.index(MAP_HEADING) + 1 :]:
        stripped = line.strip()
        if not stripped or not stripped.startswith("|"):
            if started:
                break
            continue
        started = True
        cells = [cell.strip() for cell in stripped.strip("|").split("|")]
        if len(cells) < 3 or not cells[0]:
            continue
        if set(cells[0]) <= {"-", ":"} or cells[0] == "Subsystem":
            continue
        blocks.append(_slugify(cells[0]))
    return tuple(blocks)


def _inventory_problems(root: Path, identifiers: list[str]) -> list[str]:
    """Problems where the catalogue's entry set and the Architecture map differ."""
    expected = _expected_blocks(root)
    if expected is None:
        return []
    if not expected:
        return [f"{MAP_RELPATH}: '{MAP_HEADING}' declares no subsystems."]
    problems = [
        f"CLAUDE.md names subsystem '{block}' with no catalogue entry."
        for block in expected
        if block not in identifiers
    ]
    problems.extend(
        f"catalogue entry '{identifier}' has no CLAUDE.md Architecture map row."
        for identifier in identifiers
        if identifier not in expected
    )
    return problems


def _listed_paths(entries: tuple[Entry, ...]) -> dict[str, list[str]]:
    """Every listed path mapped to the entries that list it, in first-seen order."""
    listed: dict[str, list[str]] = {}
    for entry in entries:
        for path in entry.paths():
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
    directory = root / CATALOGUE_DIR_RELPATH
    if not directory.is_dir():
        return ([f"cannot read {CATALOGUE_DIR_RELPATH}: directory missing"], 0, 0)
    entries, problems = load_entries(directory)
    problems.extend(_metadata_problems(directory))
    if not entries:
        problems.append(f"{CATALOGUE_DIR_RELPATH} lists no entries.")
    identifiers = [entry.identifier for entry in entries]
    for duplicate in sorted({name for name in identifiers if identifiers.count(name) > 1}):
        problems.append(f"duplicate entry id '{duplicate}'.")
    problems.extend(_inventory_problems(root, identifiers))
    listed = _listed_paths(entries)
    for path in listed:
        if _escapes_root(path):
            problems.append(f"path '{path}' escapes the repository root.")
        elif not (root / path).exists():
            problems.append(f"missing path '{path}' (listed by {_join(listed[path])}).")
    for entry in entries:
        for path in entry.roots:
            if not (root / path).is_dir():
                problems.append(
                    f"root '{path}' is not a directory (listed by `{entry.identifier}`)."
                )
    return (problems, len(entries), len(listed))


def _join(identifiers: list[str]) -> str:
    return ", ".join(f"`{identifier}`" for identifier in identifiers)


def problems(root: Path) -> list[str]:
    """Every problem with the primitives catalogue under ``root``, in discovery order."""
    found, _entries, _paths = check(root)
    return found


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Check that the primitives catalogue is well formed and every path"
            " it lists exists."
        )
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
