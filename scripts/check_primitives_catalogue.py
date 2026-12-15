#!/usr/bin/env python3
"""Fail when the primitives catalogue is stale or names a path that is gone.

BP-0152 rule 6: the primitives catalogue is checked in CI. The catalogue is one
YAML file, ``docs/internal/primitives-catalogue.yaml``: a mapping with the
owner, the review cadence, the cited practices and the known limitations, plus
an ``entries`` list holding one record per building block, each in the shape
BP-0152's example gives.

This script asserts that:

* the catalogue file exists and states an owner, a review cadence and a next
  review date;
* every entry has the eight fields (``id``, ``group``, ``name``, ``summary``,
  ``roots``, ``code``, ``docs``, ``adrs``), all non-empty, and no two entries
  share an id;
* every value the checker compares or formats is a string: an entry's ``id``,
  ``group``, ``name`` and ``summary``, and the catalogue's ``owner``, ``review``
  and ``next_review``. A value YAML parsed as anything else — a number, a bool,
  an unquoted date, a mapping or a list — is refused by field name;
* no mapping gives a key twice. An entry that says ``id`` again, in any spelling
  the loader builds as one key, is refused at the load, and the line names the
  key and the line of each occurrence;
* no scalar carries a standard tag its text cannot fill, one the catalogue writes
  (``!!int not-a-number``, ``!!bool maybe``) or one the resolver picks for a plain
  scalar (``2026-13-01``). It is refused at the load, as a value and as a key, and
  the line names the tag, the text and where it sits;
* every ``roots`` path is an existing DIRECTORY, and every ``code``, ``docs``
  or ``adrs`` path exists, each of them a path that resolves inside the
  repository root. A listed path is refused before the filesystem is asked
  whether it exists: by its text, when under the rules of POSIX or of Windows
  it is absolute, is rooted, names a drive, or climbs out with ``..``; and by
  where it resolves, when a symbolic link takes it outside the root. The
  existence and directory assertions are made on a resolved path that is inside
  the root, so neither follows a link out of it;
* the entry set equals the subsystems ``CLAUDE.md``'s Architecture map declares.
  That is the code-host-derived arm of BP-0152 rule 8: the repository's own map
  is the source of truth for the block inventory, so a subsystem added to the
  map without an entry, or an entry with no map row, reddens. The map is held to
  the rule every listed path is under (below).

Refusals print one ``primitives_catalogue:`` line per problem and exit 1, and
each is one physical line. A catalogue value can hold a line break or a
character that cannot print. Both are written as an escape at the one place a
line is printed, so no value can start a log line, and on a GitHub Actions
runner none can start a workflow command.

A path resolves outside the root when the path itself is a symbolic link to
somewhere outside it, or when a directory on the way to it is. The catalogue
file, the Architecture map and each listed path that passes the text rule are
resolved with ``Path.resolve()``, and the root is resolved the same way, so the
paths are compared as one kind of path. A repository reached through a link is
still its own root, and a link whose target is inside the repository passes. A
path that resolves outside the root is refused before it is opened or probed:
the catalogue and the map are refused unread, and a listed path is not probed
for existence and, under ``roots``, not probed as a directory. Every probe and
every read that follows a resolution is made on the resolved path, so the link
that was resolved is not followed a second time. Resolution follows a link to
learn where it ends, and reads no content. Nothing in the checker opens a
listed path, and the existence and directory probes ask only for a file's kind.
On POSIX resolution asks the filesystem for the kind of each component on the
way and reads each link's own target text. What it asks for on another platform
is that platform's own. A line names a path as the catalogue lists it, or by
its place in the repository, and never where it went: a host path outside the
checkout does not reach the log. A listed path that holds a NUL cannot be
resolved, because ``Path.resolve()`` raises ``ValueError`` for it. That path is
probed as it is listed, which answers that it is missing.

An input the checker cannot examine is refused the same way instead of ending
the run as a traceback: a root the filesystem will not answer for, such as one
whose own path is too long or one under a directory the process may not
search; a catalogue that is not valid YAML, gives one key twice in one mapping,
holds a scalar whose standard tag its text cannot fill, is not UTF-8,
or is nested past the loader's recursion limit; a ``CLAUDE.md`` that is not
UTF-8; and a listed path the filesystem will not answer for, such as a
component longer than it accepts. The run stops at the first such listed path.
A catalogue whose entries are well formed and whose listed paths all exist
prints one summary line and exits 0.

The loader is PyYAML, pinned at the version the ``primitives-catalogue`` CI job
installs. It replaced a stdlib-only Markdown-table reader when the catalogue
moved to YAML only, because the entry shape (groups, roots, docs and adrs per
primitive) does not fit a four-column table. Its default keeps the later value
of a key one mapping gives twice and drops the earlier one without a word, so an
entry could say ``id`` again and its identity would be replaced with no refusal.
``_UniqueKeyLoader`` refuses the key instead, in every mapping of the document
and as the loader builds it: ``id`` and ``"id"`` are one key, and so are ``id``
and ``id `` with a trailing space.

The same loader refuses a scalar whose standard tag its text cannot fill,
whether the catalogue writes the tag (``!!int not-a-number``) or the resolver
picks it for a plain scalar (``2026-13-01``). PyYAML's constructors for ``!!int``,
``!!float``, ``!!bool`` and ``!!timestamp`` raise a plain ``ValueError``,
``IndexError``, ``KeyError`` or ``AttributeError`` for such a text. None is a
``yaml.YAMLError``, so no handler around the load named it and the run ended as a
traceback. ``_refuse_unfillable`` wraps each of the four constructors for this
loader alone, and the refusal is a ``ConstructorError`` that names the tag as the
loader resolved it, the scalar's text and the node's mark.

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
* why a root or a listed path the filesystem will not answer for was refused,
  on Python 3.14 and later. There a ``Path`` probe answers False instead of
  raising, so the root is named as a missing catalogue file and the path as a
  missing path, one line for each path under such a directory, and the run does
  not stop at it. Python 3.13 prints the filesystem's reason. The CI job passes
  no ``--root``.
* a key that repeats across an ``!!omap`` or ``!!pairs`` value. The loader builds
  each as a sequence of one-pair mappings, so no one mapping gives the key twice;
* a key a merge brings in, which the mapping gives again or which a second
  source gives too. The mapping takes its own. Of the sources, a list merge
  keeps the earlier anchor's value and two merge keys in one mapping keep
  the later key's: the merge's own rules, and not a repeat of one mapping's
  pairs;
* a scalar under a tag whose constructor does not raise for its text. The check is
  the constructor's own refusal: ``!!null anything`` builds ``None`` and ``!!str``
  builds its text, and neither is refused at the load. Where the checker reads the
  field, the typed refusal names the value the tag built, ``None`` as missing or
  empty; where it does not read the field, nothing does;
* a tree that changes while the check runs. Each probe and each read is made on
  the resolved path, so the link that was resolved is not followed a second
  time. A directory on a resolved path that is replaced by a link between its
  resolution and the call that follows is followed by that call, which asks
  whether a path exists, whether it is a directory, or reads the catalogue or
  the map. The check holds no lock on the tree;
* a link whose target spells the root in another case, on a filesystem that
  ignores case. The resolved path and the resolved root are compared as text, so
  the link is refused as outside. Measured on macOS, where the volume ignores
  case: the link and its target were one file, and the link was refused.
"""

from __future__ import annotations

import argparse
import re
import sys
from collections.abc import Callable
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Any, NamedTuple

import yaml

#: The catalogue file, relative to the repository root.
CATALOGUE_RELPATH = Path("docs/internal/primitives-catalogue.yaml")

#: The key that holds the entries.
ENTRIES_KEY = "entries"

#: The repository map the block inventory is derived from (BP-0152 rule 8).
MAP_RELPATH = Path("CLAUDE.md")
MAP_HEADING = "### Architecture map"

#: The entry fields that hold one string each.
SCALAR_FIELDS = ("id", "group", "name", "summary")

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


class _UniqueKeyLoader(yaml.SafeLoader):
    """A ``SafeLoader`` that refuses a key one mapping gives twice.

    PyYAML builds each mapping as a ``dict``, so a key the mapping gives twice keeps
    the later value and the earlier one is lost without a word. An entry could say
    ``id`` again, and a reader would see one id where the checker approved another.

    The keys are compared as the loader builds them, which is the comparison the
    ``dict`` itself makes: ``id`` and ``"id"`` are one key, and so are ``id`` and
    ``id `` with a trailing space. Every mapping the loader builds is scanned, one
    the checker never reads and one that exists only as a merge value included:
    ``flatten_mapping`` runs for each of them, and it is the only method that
    reaches the second, which the loader flattens and never constructs.

    The scan reads the pairs the mapping held before the base class put another
    mapping's pairs in front of them. A merged pair that the mapping gives again is
    an override and not a repeat. It runs once per mapping, at the mapping's first
    visit: a merge source is flattened for the mapping that merges it before it is
    constructed on its own, and by then its pairs hold the pairs it merged. ``<<``
    is skipped, because it is the merge key and not a key of the mapping. The value
    key ``=`` needs no case: the base class re-tags it as a string before the scan
    builds it. A key the loader cannot hash raises from the lookup, and is left to
    the loader's own refusal, ``found unhashable key``.

    The loader also refuses a scalar whose standard tag its text cannot fill, as a
    value and as a key, whether the catalogue writes the tag or the resolver picks it.
    ``_refuse_unfillable`` states what that check catches and what it leaves to the
    loader's own refusals; it is registered on this class, so ``yaml.SafeLoader`` and the
    other loaders keep their own constructors.
    """

    def __init__(self, stream: Any) -> None:
        super().__init__(stream)
        self._scanned: set[yaml.MappingNode] = set()

    def flatten_mapping(self, node: yaml.MappingNode) -> None:
        first_visit = node not in self._scanned
        own = list(node.value) if first_visit else []
        super().flatten_mapping(node)
        if not first_visit:
            return
        self._scanned.add(node)
        first_at: dict[Any, Any] = {}
        for key_node, _value_node in own:
            if key_node.tag == "tag:yaml.org,2002:merge":
                continue
            key = self.construct_object(key_node)
            try:
                repeated = key in first_at
            except TypeError:
                continue
            if repeated:
                raise yaml.constructor.ConstructorError(
                    None,
                    None,
                    f"found duplicate key {key!r} in a mapping (first given at line "
                    f"{first_at[key].line + 1}, column {first_at[key].column + 1})",
                    key_node.start_mark,
                )
            first_at[key] = key_node.start_mark


#: The classes each standard tag's constructor raises when a scalar's text cannot fill the
#: tag. Measured through the plain loader in PyYAML 6.0.4, on Python 3.13, 3.14 and 3.15:
#: these classes and no other. The ``primitives-catalogue`` CI job runs the checker on the
#: PyYAML that ``requirements/ci-catalogue.txt`` pins, so measure the table again when that
#: pin moves. One row per tag, and only the classes that tag raises. An empty text raises
#: ``IndexError`` under ``int`` and ``float``; a text that is no number raises ``ValueError``
#: under both; a text that is no bool raises ``KeyError``; and a text that is no timestamp
#: raises ``AttributeError``, or ``ValueError`` when a part is out of range. No class is
#: caught under a tag that does not raise it.
_UNFILLABLE: dict[str, tuple[type[Exception], ...]] = {
    "tag:yaml.org,2002:int": (ValueError, IndexError),
    "tag:yaml.org,2002:float": (ValueError, IndexError),
    "tag:yaml.org,2002:bool": (KeyError,),
    "tag:yaml.org,2002:timestamp": (AttributeError, ValueError),
}


def _refuse_unfillable(tag: str) -> Callable[[Any, yaml.Node], Any]:
    """A constructor for ``tag`` that refuses a text the tag cannot hold.

    It calls the base constructor and lets its value through untouched, so a text that fills
    the tag builds what it always built. Only when the base constructor raises one of the
    tag's own classes in ``_UNFILLABLE`` does it raise a ``ConstructorError`` instead, which
    is a ``yaml.YAMLError``: each load site's handler already names it, and no handler widens.
    The line carries the tag as the loader resolved it, the scalar's text and the node's mark.
    The raw exception carries none of the three, so it is the cause and not the text.

    The check sits on the tag, so it meets the scalar however it was typed: with the tag
    written in the catalogue, and plain, where the resolver picks the same tag for a text
    such as ``2026-13-01``.

    What it does not catch: a refusal the base constructor makes itself, such as a sequence
    or a mapping under the tag, which is a ``ConstructorError`` already; any class outside the
    tag's row; and a tag that is not in ``_UNFILLABLE``, whose constructor does not raise.
    """
    build = yaml.constructor.SafeConstructor.yaml_constructors[tag]

    def construct(loader: Any, node: yaml.Node) -> Any:
        try:
            return build(loader, node)
        except _UNFILLABLE[tag] as exc:
            raise yaml.constructor.ConstructorError(
                None,
                None,
                f"found a scalar {node.value!r} that cannot fill its tag {tag}",
                node.start_mark,
            ) from exc

    return construct


for _tag in _UNFILLABLE:
    _UniqueKeyLoader.add_constructor(_tag, _refuse_unfillable(_tag))


def _load_yaml(path: Path) -> Any:
    """The parsed YAML at ``path``.

    Raises what the loader raises, and the callers name each: ``OSError``;
    ``yaml.YAMLError`` for a document the loader cannot build, a mapping that gives a key
    twice included (``_UniqueKeyLoader``) and a scalar whose standard tag its text cannot
    fill included (``_refuse_unfillable``); ``RecursionError`` for a document nested
    past the interpreter's limit; and ``UnicodeDecodeError`` for a file that is not UTF-8.
    PyYAML wraps a decode error in a ``yaml.ReaderError`` only on its bytes path; the loader
    is handed a UTF-8 text handle, so a decode error surfaces bare.

    The loader is driven as ``yaml.load`` drives one, through ``get_single_data``
    and ``dispose``, and not through ``yaml.load`` itself. The gateway's copy of
    this checker runs under a lint that reports a ``yaml.load`` whose loader is
    neither ``SafeLoader`` nor ``CSafeLoader``; one form serves both copies.
    """
    with path.open("r", encoding="utf-8") as handle:
        loader = _UniqueKeyLoader(handle)
        try:
            return loader.get_single_data()
        finally:
            loader.dispose()


def _missing(value: Any) -> bool:
    """True when a required field holds nothing."""
    if value is None:
        return True
    if isinstance(value, str):
        return not value.strip()
    if isinstance(value, (list, tuple)):
        return not value
    return False


def _yaml_kind(value: Any) -> str:
    """The kind a problem line names for a value that is not a string."""
    if isinstance(value, dict):
        return "a mapping"
    if isinstance(value, list):
        return "a list"
    return type(value).__name__


def _strings(
    location: str, record: dict[str, Any], fields: tuple[str, ...]
) -> tuple[dict[str, str], list[str]]:
    """``(texts, problems)``: the string each of ``fields`` holds, by field name.

    A field that holds nothing, or something YAML did not parse as a string,
    becomes one problem line naming the field, so a value the checker compares
    or formats is a string because it was checked, not because it was cast.
    """
    texts: dict[str, str] = {}
    problems: list[str] = []
    for field in fields:
        value = record.get(field)
        if _missing(value):
            problems.append(f"{location}: missing or empty '{field}'.")
        elif isinstance(value, str):
            texts[field] = value
        else:
            found = _yaml_kind(value)
            problems.append(f"{location}: '{field}' must be a string, not {found}.")
    return texts, problems


def _parse_entry(location: str, record: Any) -> tuple[Entry | None, list[str]]:
    """``(entry, problems)`` for one YAML record read from ``location``."""
    if not isinstance(record, dict):
        return None, [f"{location}: an entry is not a mapping."]
    texts, problems = _strings(location, record, SCALAR_FIELDS)
    for field in LIBRARY_FIELDS:
        if _missing(record.get(field)):
            problems.append(f"{location}: missing or empty '{field}'.")
    for field in LIBRARY_FIELDS:
        value = record.get(field)
        if value is not None and not (
            isinstance(value, list) and all(isinstance(item, str) for item in value)
        ):
            problems.append(f"{location}: '{field}' must be a list of paths.")
    if problems:
        return None, problems
    return (
        Entry(
            identifier=texts["id"].strip(),
            group=texts["group"].strip(),
            name=texts["name"].strip(),
            summary=texts["summary"].strip(),
            roots=tuple(record["roots"]),
            code_roots=tuple(record["code"]),
            docs=tuple(record["docs"]),
            decision_records=tuple(record["adrs"]),
        ),
        [],
    )


def _entries_from_document(document: Any) -> tuple[tuple[Entry, ...], list[str]]:
    """Every entry under ``entries`` in ``document``, with the parse problems."""
    if not isinstance(document, dict):
        return (), [f"{CATALOGUE_RELPATH}: not a mapping."]
    records = document.get(ENTRIES_KEY)
    if not isinstance(records, list):
        return (), [f"{CATALOGUE_RELPATH}: '{ENTRIES_KEY}' must be a list of entries."]
    if not records:
        return (), [f"{CATALOGUE_RELPATH} lists no entries."]
    entries: list[Entry] = []
    problems: list[str] = []
    for index, record in enumerate(records):
        entry, entry_problems = _parse_entry(f"{ENTRIES_KEY}[{index}]", record)
        problems.extend(entry_problems)
        if entry is not None:
            entries.append(entry)
    return tuple(entries), problems


def load_entries(path: Path) -> tuple[tuple[Entry, ...], list[str]]:
    """Every entry in the catalogue file at ``path``, with the parse problems."""
    try:
        document = _load_yaml(path)
    except OSError as exc:
        return (), [f"{CATALOGUE_RELPATH}: cannot read: {exc}"]
    except yaml.YAMLError as exc:
        return (), [f"{CATALOGUE_RELPATH}: not valid YAML: {exc}"]
    except UnicodeDecodeError as exc:
        return (), [f"{CATALOGUE_RELPATH}: not UTF-8 text: {exc}"]
    except RecursionError as exc:
        return (), [f"{CATALOGUE_RELPATH}: nested too deeply to load: {exc}"]
    return _entries_from_document(document)


def _metadata_problems(document: Any) -> list[str]:
    """Every problem with the catalogue metadata in ``document``."""
    if not isinstance(document, dict):
        return [f"{CATALOGUE_RELPATH}: not a mapping."]
    return _strings(str(CATALOGUE_RELPATH), document, REQUIRED_METADATA)[1]


def _slugify(label: str) -> str:
    """A subsystem label's identifier: lower case, runs of non-alnum as one dash."""
    return re.sub(r"[^a-z0-9]+", "-", label.strip().lower()).strip("-")


def _expected_blocks(map_path: Path) -> tuple[str, ...] | None:
    """The subsystems the Architecture map in the file at ``map_path`` declares, or ``None``.

    ``None`` means the file or the heading is absent, so the inventory arm has no
    source to compare against and abstains. A heading that is present but
    declares no rows is a problem the caller reports. A file that is not UTF-8
    is a problem too: it raises ``UnicodeDecodeError``, which the caller names.
    """
    try:
        text = map_path.read_text(encoding="utf-8")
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
    """Problems where the catalogue's entry set and the Architecture map differ.

    The map is held to the rule every listed path is under. It is resolved with the
    root, and one that resolves outside the root is refused unread. One that
    resolves inside is read at the path it resolved to.
    """
    try:
        resolved_map = (root / MAP_RELPATH).resolve()
        inside = resolved_map.is_relative_to(root.resolve())
    except (OSError, ValueError) as exc:
        return [f"cannot read {MAP_RELPATH}: {_reason(exc)}"]
    if not inside:
        return [f"cannot read {MAP_RELPATH}: it resolves outside the repository root."]
    try:
        expected = _expected_blocks(resolved_map)
    except UnicodeDecodeError as exc:
        return [f"{MAP_RELPATH}: not UTF-8 text: {exc}"]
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
    """True when the text of a listed path leaves any repository root.

    The check asserts existence RELATIVE to the repository root; a path that
    escapes would silently assert against the host filesystem instead. The text
    alone decides here, so such a path is refused before the filesystem is asked
    about it. The path is read under the rules of both platforms. Under POSIX it
    leaves a root when it is absolute or has a ``..`` component. Under Windows it
    leaves a root when it names a drive, which a drive letter and a colon give
    and so do the two leading backslashes of a UNC or device path; when it is
    rooted, with a leading backslash; and when it has a ``..`` component, which
    backslashes write. Each of those is an ordinary file name on POSIX. One rule
    on every platform keeps a catalogue from carrying a path that means one
    thing on the host that checks it and another on the host that opens it.

    What it does not catch: a path that leaves the root through a symbolic link,
    which its text does not show. ``check`` resolves each path that passes here
    and refuses one that resolves outside the root.
    """
    posix, windows = PurePosixPath(path), PureWindowsPath(path)
    return (
        posix.is_absolute()
        or ".." in posix.parts
        or bool(windows.drive)
        or bool(windows.root)
        or ".." in windows.parts
    )


def _reason(exc: OSError | ValueError) -> str:
    """The text a problem line carries for an exception a path probe raises.

    An ``OSError`` names the file's absolute path in its own text, so the line takes
    the filesystem's reason and not that. A ``ValueError``, which ``Path.resolve()``
    raises for a path holding a NUL, has no reason of the filesystem's and names no
    path: its own text is the line's.
    """
    if isinstance(exc, OSError):
        return exc.strerror or str(exc)
    return str(exc)


def check(root: Path) -> tuple[list[str], int, int]:
    """``(problems, entry count, listed-path count)`` for the catalogue under root."""
    catalogue = root / CATALOGUE_RELPATH
    try:
        resolved_root = root.resolve()
        resolved_catalogue = catalogue.resolve()
    except (OSError, ValueError) as exc:
        return ([f"cannot read {CATALOGUE_RELPATH}: {_reason(exc)}"], 0, 0)
    if not resolved_catalogue.is_relative_to(resolved_root):
        return (
            [f"cannot read {CATALOGUE_RELPATH}: it resolves outside the repository root."],
            0,
            0,
        )
    try:
        is_file = resolved_catalogue.is_file()
    except OSError as exc:
        return ([f"cannot read {CATALOGUE_RELPATH}: {_reason(exc)}"], 0, 0)
    if not is_file:
        return ([f"cannot read {CATALOGUE_RELPATH}: file missing"], 0, 0)
    try:
        document = _load_yaml(resolved_catalogue)
    except (OSError, yaml.YAMLError) as exc:
        return ([f"{CATALOGUE_RELPATH}: not readable YAML: {exc}"], 0, 0)
    except UnicodeDecodeError as exc:
        return ([f"{CATALOGUE_RELPATH}: not UTF-8 text: {exc}"], 0, 0)
    except RecursionError as exc:
        return ([f"{CATALOGUE_RELPATH}: nested too deeply to load: {exc}"], 0, 0)
    if not isinstance(document, dict):
        return ([f"{CATALOGUE_RELPATH}: not a mapping."], 0, 0)
    entries, problems = _entries_from_document(document)
    problems.extend(_metadata_problems(document))
    identifiers = [entry.identifier for entry in entries]
    for duplicate in sorted({name for name in identifiers if identifiers.count(name) > 1}):
        problems.append(f"duplicate entry id '{duplicate}'.")
    problems.extend(_inventory_problems(root, identifiers))
    listed = _listed_paths(entries)
    resolved_inside: dict[str, Path] = {}
    for listed_path in listed:
        if _escapes_root(listed_path):
            problems.append(f"path '{listed_path}' escapes the repository root.")
            continue
        candidate = root / listed_path
        try:
            resolved = candidate.resolve()
            inside = resolved.is_relative_to(resolved_root)
            present = resolved.exists() if inside else False
        except ValueError:
            # The path holds a NUL. ``resolve()`` raises for it, where ``exists()`` and
            # ``is_dir()`` answer False, and no link can stand in it. The path as listed
            # is probed, and reported as missing.
            resolved, inside, present = candidate, True, candidate.exists()
        except OSError as exc:
            problems.append(
                f"cannot examine path '{listed_path}'"
                f" (listed by {_join(listed[listed_path])}): {_reason(exc)}."
            )
            return (problems, len(entries), len(listed))
        if not inside:
            problems.append(
                f"path '{listed_path}' escapes the repository root: it resolves outside it."
            )
            continue
        resolved_inside[listed_path] = resolved
        if not present:
            problems.append(
                f"missing path '{listed_path}' (listed by {_join(listed[listed_path])})."
            )
    for entry in entries:
        for listed_path in entry.roots:
            if listed_path not in resolved_inside:
                continue
            if not resolved_inside[listed_path].is_dir():
                problems.append(
                    f"root '{listed_path}' is not a directory (listed by `{entry.identifier}`)."
                )
    return (problems, len(entries), len(listed))


def _join(identifiers: list[str]) -> str:
    return ", ".join(f"`{identifier}`" for identifier in identifiers)


def problems(root: Path) -> list[str]:
    """Every problem with the primitives catalogue under ``root``, in discovery order."""
    found, _entries, _paths = check(root)
    return found


def _one_line(text: str) -> str:
    """``text`` with every character that cannot sit in a log line written as an escape.

    A problem line interpolates catalogue values, and a value can hold a line
    break or a control character. Printed raw, the value could start a log line,
    and on a GitHub Actions runner a line that starts with ``::`` is a workflow
    command. ``str.isprintable()`` decides what cannot sit in a line: it rejects
    the controls, the Unicode line separators and the format characters.
    """
    return "".join(
        char if char.isprintable() else char.encode("unicode_escape").decode("ascii")
        for char in text
    )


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
        print(f"primitives_catalogue: {_one_line(problem)}", file=sys.stderr)
    if found:
        return 1
    print(f"primitives_catalogue: {entries} entries, {paths} paths, all present.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
