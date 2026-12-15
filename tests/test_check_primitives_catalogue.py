"""BP-0152 rule 6 — the primitives catalogue is checked, not trusted.

``scripts/check_primitives_catalogue.py`` is the mechanism: it reads the YAML
catalogue at ``docs/internal/primitives-catalogue.yaml`` and reports every
problem — a missing field, a duplicate id, an absent metadata key, a root that
is not a directory, an entry set that disagrees with CLAUDE.md's Architecture
map, or a listed path that is missing from the tree, naming the path.
``.github/workflows/ci.yml`` runs it as the ``primitives-catalogue`` job, so a
rename or a delete of a listed path reddens the pull request.

Arms:

* the parse of the shipped catalogue — six entries, eight fields each, one entry
  per Architecture map block (AC-3);
* the parse mechanics — a path is read only from ``roots``, ``code``, ``docs``
  and ``adrs``, never from ``summary``;
* the shipped catalogue passes the check (AC-1);
* a renamed or deleted listed path is reported BY NAME and the run exits 1
  (AC-2);
* a listed path that escapes the repository root is refused, so the existence
  assertion stays relative to the root;
* an entry missing a required field, and two entries sharing an id, are refused;
* an ``entries`` key that is not a list is refused;
* a root that is not a directory is refused (BP-0152 rule 2);
* the entry set is held to CLAUDE.md's Architecture map in both directions
  (BP-0152 rule 8's code-host-derived inventory);
* the catalogue states its owner and review cadence;
* the pull request template and both agent instruction files link the catalogue
  (AC-4, BP-0152 rule 5);
* the drift-and-obligations record links the catalogue too — the one of the four
  link surfaces the single-file collapse repointed that had no pin (issue #732,
  BP-0152 rule 5);
* the typing gate still covers the checker, pinned as the whole expected list of
  ``[tool.mypy] files`` — so a value that narrows to a string or drops a path
  reddens this test instead of quietly shrinking the gate's reach;
* a compared or formatted scalar that YAML did not parse as a string — an
  entry's ``id``, ``group``, ``name`` or ``summary``, or the catalogue's
  ``owner``, ``review`` or ``next_review``, an unquoted date included — is
  refused by field name (AC-1 of tracker benchweave#733);
* a catalogue the loader cannot read (not UTF-8, or nested past the
  interpreter's recursion limit) is named at both load sites — the run
  ``main`` makes and ``load_entries`` — instead of ending as a traceback, and
  so are a ``CLAUDE.md`` that is not UTF-8 and a listed path the filesystem
  will not examine (AC-2 of #733);
* the advisory ``primitives-catalogue`` job still installs PyYAML by version
  pin, and the comment beside it carries that pin's explicit accept and names
  the hash route for when a ruleset requires the job (AC-3 of #733);
* a root the filesystem will not examine — one whose own path is too long, or
  one under a directory the process may not search — is named at the probe for
  the catalogue file, which ran ahead of every handler (AC-1 of tracker
  benchweave#736);
* every problem line is one printable line. A catalogue value holding a line
  break — in an entry id, a listed path or the identifier list beside one —
  cannot start a log line or a workflow command, an unprintable character is
  written as an escape, and a refusal whose own text from the loader spans
  lines prints as one (AC-3 of tracker benchweave#736);
* a key one mapping gives twice is refused at the load, at both load sites, with
  one line that names the key and the line of each occurrence — in an entry, in
  the metadata, in the list key, in a mapping the checker never reads, in a
  flow-style mapping, in a mapping that exists only as a merge value, for the
  value key, and for two spellings the loader builds as one key, a trailing
  space, ``~`` and ``null``, ``yes`` and ``true``, ``1`` and ``1.0``. A key that
  holds a line break is named on one printable line (AC-1 to AC-3 of tracker
  benchweave#739);
* pins for what is not a repeat, so the refusal stays the loader's own meaning: a
  key belongs to one mapping and not to the document; a merged pair is not one of
  the mapping's own; the scan runs once per mapping; ``<<`` is not a key of the
  mapping; ``id`` and ``ID`` are two keys; ``=`` is one; a block scalar and a
  comment are not keys; and a key the loader cannot hash keeps the loader's own
  refusal. Each pin passes on the checker before #739 too (AC-4 of #739);
* a scalar whose standard tag its text cannot fill — ``!!int``, ``!!float``,
  ``!!bool`` and ``!!timestamp``, as a value and as a key, and once with no tag
  written — is refused at the load, at both load sites. One line names the tag as
  the loader resolved it, the scalar's text and where the node starts, instead of a
  traceback. The check sits around each tag's own constructor, and a text that holds
  a line break is one printable line (AC-1 and AC-2 of tracker benchweave#741);
* pins for what that check leaves alone, so it stays the loader's own meaning: each
  valid text of the four tags and of every other standard tag; a typed field under a
  tag that fills, refused byte for byte as #733 refuses it; a valid tagged key; the
  plain loader's constructor table, which the check does not touch; a refusal the
  loader already makes; and a repeated key, named before a badly tagged key on a
  later line. Each pin passes on the checker before #741 too (AC-3 and AC-4 of #741);
* a listed path that resolves outside the repository root is refused, where the text
  of the path shows nothing: a link to a file outside the root, with an absolute
  target and with a relative one that climbs with ``..``; a ``roots`` path that is a
  link to a directory outside the root; a listed path under a directory that is such
  a link; and a link to an outside target that does not exist, which is named as
  escaping and not as missing (AC-1 of tracker benchweave#747);
* a path the checker refuses is never probed against the filesystem: not by
  ``exists()``, and under ``roots`` not by ``is_dir()``, which at base examined a
  path it had already refused by its text. The new line holds to the one-line rule
  (AC-4 of #747);
* each listed path is probed under the resolved root. A root given as a link to the
  tree was probed through that link at base, for every listed path;
* the pins of AC-1, each of which passes on the checker before #747 too. A link whose
  target is inside the root still passes, as a file, as a directory, as a path under
  a linked directory, and as a root that is reached through a link. A link that points
  inside the root at a target that does not exist is missing and not escaping. A
  symlink loop, a listed path holding a NUL and a root holding a NUL are refused by
  named lines and never as a traceback, and the listed path by the same lines as
  before #747, under ``code`` and under ``roots``. The two NUL pins hold the resolution
  to that: ``Path.resolve()`` raises ``ValueError`` for a NUL, where ``exists()``
  answered False;
* a listed path that leaves a root on Windows is refused as escaping on every
  platform. Each way a drive path can be written is there, with the drive-relative
  ``C:x``, a UNC path, a device path, a path rooted with one backslash, and a ``..``
  written with backslashes, at the start and after a directory. Then the drive path and
  the UNC path where a file of that literal name stands in the tree, which a POSIX host
  allows and Windows does not (AC-2 and the Windows-absolute form of AC-3 of #747).
  Two pins hold the rule to the paths that leave, and each passes on the checker
  before #747 too: a UNC path written with forward slashes was already absolute under
  the POSIX rule, and a relative path written with backslashes is not refused by its
  text;
* the catalogue file is refused unread when it resolves outside the repository root:
  as a link to an outside file, and under a parent directory that is such a link. A
  catalogue that is a link to a file inside the root is still read (the
  symbolic-link catalogue of AC-3 of #747);
* the checker opens no file for content, on a tree where that would have no end. A
  FIFO with no writer blocks a process that opens it for reading. One stands at the
  target of a listed link that leaves the root, at the target of the catalogue, at
  the target of the map, and on a listed path of its own, and the real command
  returns from each under a time limit. The first three are red arms for their
  lines, and the fourth is a pin;
* each file the checker reads, the catalogue and the Architecture map, is opened
  under the resolved root. A root given as a link to the tree had both read through
  that link at base;
* the Architecture map is refused unread when it resolves outside the repository
  root, as a link to an outside file. A map that is a link to a file inside the
  root is still read. This is the scope extension of the pull request for #747.
  The issue does not name the map. It was measured at base that a map which is a
  link to an outside file is read, and that the subsystems of that file reach the
  inventory lines.

What it does not catch, stated so the claim does not outrun it: whether an entry
still describes the code it points at, and whether a listed decision record is
still the current one — ``.claude/deep-review/`` carries no supersession marker,
so the check proves each listed record's path exists and nothing more. The
workflow file's commands are not run here — one arm reads the advisory job's
install line and its comment, nothing more — so a broken workflow shows as a
missing status on the pull request, not as a red test. The typing-gate pin holds the
gate's reach fixed rather than extending it: a file legitimately joining
``[tool.mypy] files`` must move the pin in the same change, which is the pin's
purpose and not a gap it leaves open. Both #736 root arms are pins on Python 3.14
and later, where the probe answers False and the run already ended in a line, and
the unsearchable-root arm skips where POSIX mode bits do not hold: run as root, and
on Windows. The #741 check is registered by tag, so it refuses a plain scalar the
resolver types the same way. One arm holds that for a date. A plain number past the
interpreter's limit on the digits in a string is refused by the same line, and no
arm holds it: the limit is the interpreter's setting and not the loader's. The #747
arms that plant a link skip where Windows withheld the privilege to make one. Three of
them are POSIX-only by their input: a file name with a colon and backslashes, a link name
with a line break, and a FIFO.
"""

from __future__ import annotations

import importlib.util
import os
import re
import subprocess
import sys
import tomllib
from collections.abc import Callable
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
import yaml

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "scripts" / "check_primitives_catalogue.py"
CATALOGUE = REPO / "docs" / "internal" / "primitives-catalogue.yaml"

#: The blocks the Architecture map lists (CLAUDE.md § Architecture map).
BLOCKS = ("cli", "scaffold", "conformance", "standards-sync", "preview", "packaging")

#: The paths the typing gate must reach — ``pyproject.toml`` ``[tool.mypy] files``.
#: Pinned as the whole expected list, not as membership: a bare ``in`` also passes
#: when the value narrows to a string (the test degrades to a substring test) or
#: when a path is dropped, and both leave type errors in the dropped surface
#: uncaught by CI. A path joining the gate moves this pin with it.
MYPY_GATE_FILES = [
    "src",
    "scripts/claim_lane.py",
    "scripts/check_pr_template.py",
    "scripts/check_primitives_catalogue.py",
]


def _load_checker() -> ModuleType:
    spec = importlib.util.spec_from_file_location("check_primitives_catalogue", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


checker = _load_checker()


def _entry(**overrides: Any) -> dict[str, Any]:
    record: dict[str, Any] = {
        "id": "demo",
        "group": "demo",
        "name": "Demo",
        "summary": "One block.",
        "roots": ["src/demo/"],
        "code": ["src/demo/demo.py"],
        "docs": ["docs/internal/invariants.md"],
        "adrs": ["docs/adr/0001-demo.md"],
    }
    record.update(overrides)
    return record


def _metadata() -> dict[str, Any]:
    return {"owner": "Stephen", "review": "every six months", "next_review": "2027-06-04"}


def _write_map(root: Path, labels: list[str]) -> None:
    """Write the CLAUDE.md Architecture map the inventory arm reads."""
    rows = "\n".join(f"| {label} | `x` | owns it |" for label in labels)
    text = (
        "### Architecture map\n\n"
        "| Subsystem | Files | What it owns |\n"
        "|---|---|---|\n"
        f"{rows}\n"
    )
    (root / "CLAUDE.md").write_text(text, encoding="utf-8")


def _write_catalogue(
    root: Path,
    entries: dict[str, Any],
    metadata: dict[str, Any] | None = None,
    map_labels: list[str] | None = None,
) -> Path:
    """Write a single-file catalogue and its CLAUDE.md map under ``root``."""
    path = root / "docs" / "internal" / "primitives-catalogue.yaml"
    path.parent.mkdir(parents=True, exist_ok=True)
    document: dict[str, Any] = dict(metadata if metadata is not None else _metadata())
    document["entries"] = list(entries.values())
    path.write_text(yaml.safe_dump(document), encoding="utf-8")
    labels = map_labels if map_labels is not None else [r["name"] for r in entries.values()]
    _write_map(root, labels)
    return path


def _touch(root: Path, *paths: str) -> None:
    for rel in paths:
        target = root / rel
        if rel.endswith("/"):
            target.mkdir(parents=True, exist_ok=True)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.touch()


def _mirror_catalogue_tree(root: Path) -> list[str]:
    """Mirror the shipped catalogue, its map and every listed path under ``root``.

    Returns the listed paths that are files in the real tree — the victims a
    test renames or deletes to prove the check names them.
    """
    path = root / "docs" / "internal" / "primitives-catalogue.yaml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(CATALOGUE.read_text(encoding="utf-8"), encoding="utf-8")
    (root / "CLAUDE.md").write_text(
        (REPO / "CLAUDE.md").read_text(encoding="utf-8"), encoding="utf-8"
    )
    entries, problems = checker.load_entries(CATALOGUE)
    assert not problems, problems
    files: list[str] = []
    for entry in entries:
        for rel in entry.paths():
            target = root / rel
            if (REPO / rel).is_dir():
                target.mkdir(parents=True, exist_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.touch()
                if rel not in files:
                    files.append(rel)
    return files


def test_the_shipped_catalogue_is_one_entry_per_block_with_eight_fields() -> None:
    entries, problems = checker.load_entries(CATALOGUE)
    assert not problems
    assert sorted(entry.identifier for entry in entries) == sorted(BLOCKS)
    for entry in entries:
        assert entry.group.strip(), entry.identifier
        assert entry.name.strip(), entry.identifier
        assert entry.summary.strip(), entry.identifier
        assert entry.roots, entry.identifier
        assert entry.code_roots, entry.identifier
        assert entry.docs, entry.identifier
        assert entry.decision_records, entry.identifier


def test_paths_come_only_from_the_path_fields(tmp_path: Path) -> None:
    _touch(
        tmp_path,
        "src/demo/",
        "src/demo/demo.py",
        "docs/internal/invariants.md",
        "docs/adr/0001-demo.md",
    )
    _write_catalogue(
        tmp_path,
        {"demo": _entry(summary="Runs `check` and names `src/not_a_path.py`.")},
    )
    assert checker.problems(tmp_path) == []


def test_the_shipped_catalogue_passes() -> None:
    assert checker.problems(REPO) == []
    assert checker.main([]) == 0


def test_a_renamed_listed_path_is_reported_by_name(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    victim = _mirror_catalogue_tree(tmp_path)[0]
    (tmp_path / victim).rename(tmp_path / f"{victim}.moved")
    assert any(victim in problem for problem in checker.problems(tmp_path))
    assert checker.main(["--root", str(tmp_path)]) == 1
    assert victim in capsys.readouterr().err


def test_a_deleted_listed_path_is_reported_by_name(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    victim = _mirror_catalogue_tree(tmp_path)[0]
    (tmp_path / victim).unlink()
    assert any(victim in problem for problem in checker.problems(tmp_path))
    assert checker.main(["--root", str(tmp_path)]) == 1
    assert victim in capsys.readouterr().err


def test_a_catalogue_with_no_entries_is_refused(tmp_path: Path) -> None:
    _write_catalogue(tmp_path, {})
    found = checker.problems(tmp_path)
    assert any("no entries" in problem for problem in found)


def test_a_catalogue_whose_entries_key_is_not_a_list_is_refused(
    tmp_path: Path,
) -> None:
    path = tmp_path / "docs" / "internal" / "primitives-catalogue.yaml"
    path.parent.mkdir(parents=True)
    document: dict[str, Any] = dict(_metadata())
    document["entries"] = {"demo": _entry()}
    path.write_text(yaml.safe_dump(document), encoding="utf-8")
    _write_map(tmp_path, ["Demo"])
    found = checker.problems(tmp_path)
    assert any("'entries' must be a list" in problem for problem in found)


def test_a_listed_path_that_escapes_the_root_is_refused(tmp_path: Path) -> None:
    _write_catalogue(tmp_path, {"demo": _entry(code=["/etc/passwd", "../up.py"])})
    found = checker.problems(tmp_path)
    assert any("escapes" in problem and "/etc/passwd" in problem for problem in found)
    assert any("escapes" in problem and "../up.py" in problem for problem in found)


def test_an_entry_missing_a_required_field_is_refused(tmp_path: Path) -> None:
    record = _entry()
    del record["adrs"]
    _write_catalogue(tmp_path, {"demo": record})
    found = checker.problems(tmp_path)
    assert any("'adrs'" in problem for problem in found)


def test_two_entries_sharing_an_id_are_refused(tmp_path: Path) -> None:
    _touch(
        tmp_path,
        "src/demo/",
        "src/demo/demo.py",
        "docs/internal/invariants.md",
        "docs/adr/0001-demo.md",
    )
    _write_catalogue(
        tmp_path,
        {"one": _entry(), "two": _entry(name="Demo again")},
        map_labels=["Demo", "Demo again"],
    )
    found = checker.problems(tmp_path)
    assert any("duplicate entry id 'demo'" in problem for problem in found)


def test_a_root_that_is_not_a_directory_is_refused(tmp_path: Path) -> None:
    _write_catalogue(tmp_path, {"demo": _entry(roots=["src/demo.py"])})
    _touch(tmp_path, "src/demo.py", "docs/internal/invariants.md", "docs/adr/0001-demo.md")
    found = checker.problems(tmp_path)
    assert any("root 'src/demo.py' is not a directory" in problem for problem in found)


def test_an_entry_with_no_map_row_is_refused(tmp_path: Path) -> None:
    _write_catalogue(tmp_path, {"demo": _entry()}, map_labels=["Other"])
    found = checker.problems(tmp_path)
    assert any("'demo' has no CLAUDE.md Architecture map row" in problem for problem in found)
    assert any("subsystem 'other' with no catalogue entry" in problem for problem in found)


def test_a_map_row_with_no_entry_is_refused(tmp_path: Path) -> None:
    _write_catalogue(tmp_path, {"demo": _entry()}, map_labels=["Demo", "Extra"])
    found = checker.problems(tmp_path)
    assert any("subsystem 'extra' with no catalogue entry" in problem for problem in found)


def test_the_catalogue_states_its_owner_and_review_interval() -> None:
    document = yaml.safe_load(CATALOGUE.read_text(encoding="utf-8"))
    assert document["owner"] == "Stephen"
    assert document["review"] == "every six months"
    assert str(document["next_review"]) == "2027-06-04"


def test_the_pull_request_template_links_the_catalogue() -> None:
    text = (REPO / ".github" / "PULL_REQUEST_TEMPLATE.md").read_text(encoding="utf-8")
    assert "docs/internal/primitives-catalogue.yaml" in text


def test_the_agent_instruction_files_link_the_catalogue() -> None:
    for name in ("CLAUDE.md", "AGENTS.md"):
        text = (REPO / name).read_text(encoding="utf-8")
        assert "docs/internal/primitives-catalogue.yaml" in text, name


def test_the_drift_and_obligations_file_links_the_catalogue() -> None:
    text = (REPO / "docs" / "internal" / "drift-and-obligations.md").read_text(encoding="utf-8")
    assert "docs/internal/primitives-catalogue.yaml" in text, (
        "docs/internal/drift-and-obligations.md must link the catalogue"
    )


def test_the_mypy_gate_covers_the_checker() -> None:
    config = tomllib.loads((REPO / "pyproject.toml").read_text(encoding="utf-8"))
    assert config["tool"]["mypy"]["files"] == MYPY_GATE_FILES, (
        "the typing gate's reach changed: [tool.mypy] files must stay exactly "
        f"{MYPY_GATE_FILES!r}, or this pin must move with it in the same change."
    )


# --- Tracker benchweave#733: the hardening arms. They append after the
# typing-gate pin, so a change that edits a test higher in this module merges
# cleanly with them.

#: A value of every kind YAML produces that is not a string, each with the name
#: the refusal gives it.
NON_STRINGS = [
    (123, "int"),
    (1.5, "float"),
    (True, "bool"),
    ({"a": "b"}, "a mapping"),
    (["x"], "a list"),
]
NON_STRING_IDS = ["int", "float", "bool", "mapping", "list"]


def _touch_demo_tree(root: Path) -> None:
    """Every path the demo entry lists, so the one problem a test plants is the only one."""
    _touch(
        root,
        "src/demo/",
        "src/demo/demo.py",
        "docs/internal/invariants.md",
        "docs/adr/0001-demo.md",
    )


@pytest.mark.parametrize(("value", "kind"), NON_STRINGS, ids=NON_STRING_IDS)
@pytest.mark.parametrize("field", ["id", "group", "name", "summary"])
def test_a_non_string_entry_scalar_is_refused_by_field_name(
    tmp_path: Path, field: str, value: Any, kind: str
) -> None:
    _touch_demo_tree(tmp_path)
    _write_catalogue(tmp_path, {"demo": _entry(**{field: value})}, map_labels=["Demo"])
    found = checker.problems(tmp_path)
    assert found[:1] == [f"entries[0]: '{field}' must be a string, not {kind}."]


@pytest.mark.parametrize(("value", "kind"), NON_STRINGS, ids=NON_STRING_IDS)
@pytest.mark.parametrize("field", ["owner", "review", "next_review"])
def test_a_non_string_catalogue_metadata_scalar_is_refused_by_field_name(
    tmp_path: Path, field: str, value: Any, kind: str
) -> None:
    _touch_demo_tree(tmp_path)
    _write_catalogue(tmp_path, {"demo": _entry()}, metadata={**_metadata(), field: value})
    found = checker.problems(tmp_path)
    assert found[:1] == [f"{checker.CATALOGUE_RELPATH}: '{field}' must be a string, not {kind}."]


def test_an_unquoted_next_review_date_is_refused_as_a_non_string(tmp_path: Path) -> None:
    _touch_demo_tree(tmp_path)
    _write_catalogue(tmp_path, {"demo": _entry()})
    path = tmp_path / "docs" / "internal" / "primitives-catalogue.yaml"
    quoted = path.read_text(encoding="utf-8")
    # PyYAML resolves an unquoted ISO date to a datetime.date, not a string.
    unquoted, replacements = re.subn(
        r"next_review: (['\"]?)2027-06-04\1", "next_review: 2027-06-04", quoted
    )
    assert replacements == 1, quoted
    path.write_text(unquoted, encoding="utf-8")
    found = checker.problems(tmp_path)
    assert found[:1] == [
        f"{checker.CATALOGUE_RELPATH}: 'next_review' must be a string, not date."
    ]


@pytest.mark.parametrize(
    ("field", "where", "location"),
    [("summary", "entry", "entries[0]"), ("owner", "metadata", str(checker.CATALOGUE_RELPATH))],
    ids=["entry", "metadata"],
)
def test_a_blank_string_is_still_missing_or_empty_not_mistyped(
    tmp_path: Path, field: str, where: str, location: str
) -> None:
    """A pin, not a red arm: it passes on the checker before #733 too. It holds
    the typed refusal to the kind of the value, so tightening cannot turn a
    blank string into a type problem."""
    _touch_demo_tree(tmp_path)
    if where == "entry":
        _write_catalogue(tmp_path, {"demo": _entry(**{field: "  \n"})}, map_labels=["Demo"])
    else:
        _write_catalogue(tmp_path, {"demo": _entry()}, metadata={**_metadata(), field: "  \n"})
    found = checker.problems(tmp_path)
    assert found[:1] == [f"{location}: missing or empty '{field}'."]


#: Past the nesting depth at which PyYAML's loader raises RecursionError on
#: Python 3.13 at the default recursion limit of 1000: measured from 495 in a
#: bare run and from 480 under pytest. Depth 100 loads.
TOO_DEEP = 2000

#: The prefix ``main`` puts on every problem line it prints.
PREFIX = "primitives_catalogue: "


def _mirror(root: Path) -> Path:
    """A clean mirror of the shipped catalogue tree; the catalogue's path."""
    _mirror_catalogue_tree(root)
    return root / "docs" / "internal" / "primitives-catalogue.yaml"


def _append_a_non_utf8_byte(path: Path) -> None:
    path.write_bytes(path.read_bytes() + b"\n# caf\xe9\n")


def _nest(path: Path, depth: int) -> None:
    """Append a key whose value is ``depth`` sequences deep."""
    padding = f"padding: {'[' * depth}{']' * depth}\n"
    path.write_text(path.read_text(encoding="utf-8") + padding, encoding="utf-8")


def _nest_past_the_recursion_limit(path: Path) -> None:
    _nest(path, TOO_DEEP)


def _named_by_main(root: Path, capsys: pytest.CaptureFixture[str]) -> list[str]:
    """The problem lines ``main`` prints for the tree at ``root``, prefix removed."""
    code = checker.main(["--root", str(root)])
    captured = capsys.readouterr()
    assert (code, captured.out) == (1, ""), captured.err
    return [line.removeprefix(PREFIX) for line in captured.err.splitlines()]


def _named_by_load_entries(
    root: Path, _capsys: pytest.CaptureFixture[str]
) -> list[str]:
    """The problems ``load_entries`` returns for the catalogue under ``root``."""
    catalogue = root / "docs" / "internal" / "primitives-catalogue.yaml"
    entries, found = checker.load_entries(catalogue)
    assert entries == ()
    return found


@pytest.mark.parametrize(
    "load", [_named_by_main, _named_by_load_entries], ids=["main", "load_entries"]
)
@pytest.mark.parametrize(
    ("corrupt", "named"),
    [
        (_append_a_non_utf8_byte, "not UTF-8 text"),
        (_nest_past_the_recursion_limit, "nested too deeply to load"),
    ],
    ids=["not-utf8", "nested-too-deeply"],
)
def test_a_catalogue_the_loader_cannot_read_is_named_at_both_load_sites(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    corrupt: Callable[[Path], None],
    named: str,
    load: Callable[[Path, pytest.CaptureFixture[str]], list[str]],
) -> None:
    corrupt(_mirror(tmp_path))
    found = load(tmp_path, capsys)
    assert len(found) == 1, found
    assert found[0].startswith(f"{checker.CATALOGUE_RELPATH}: {named}: ")


@pytest.mark.parametrize("field", ["code", "roots"])
def test_a_listed_path_with_a_component_too_long_for_the_filesystem_is_named(
    tmp_path: Path, field: str
) -> None:
    """The arm pins that the run ends in a line naming the path. On macOS and
    Linux the probe raises ``ENAMETOOLONG`` on the unfixed checker, which is the
    red. A filesystem that answers the probe for a too-long name by reporting
    it not found gives the ordinary missing-path line, so the arm is a pin there."""
    _touch_demo_tree(tmp_path)
    too_long = f"src/{'a' * 300}"
    record = _entry()
    record[field] = [*record[field], f"{too_long}/" if field == "roots" else too_long]
    _write_catalogue(tmp_path, {"demo": record})
    found = checker.problems(tmp_path)
    assert found, "the long component was not reported"
    assert found[0].startswith(("cannot examine path ", "missing path ")), found[0]
    assert too_long in found[0] and "`demo`" in found[0], found[0]


def test_a_claude_md_that_is_not_utf8_is_named(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _mirror(tmp_path)
    _append_a_non_utf8_byte(tmp_path / "CLAUDE.md")
    found = _named_by_main(tmp_path, capsys)
    assert len(found) == 1, found
    assert found[0].startswith(f"{checker.MAP_RELPATH}: not UTF-8 text: ")


def test_a_catalogue_nested_within_the_loader_s_limit_still_passes(tmp_path: Path) -> None:
    """A pin, not a red arm: it passes on the checker before #733 too. It holds
    the nesting refusal to documents that overflow the loader."""
    _nest(_mirror(tmp_path), 100)
    assert checker.problems(tmp_path) == []


def test_an_absent_claude_md_still_lets_the_inventory_arm_abstain(tmp_path: Path) -> None:
    """A pin, not a red arm: it passes on the checker before #733 too. An absent
    map is the inventory arm's documented abstention, and naming a map that is
    not UTF-8 must leave it alone."""
    _mirror(tmp_path)
    (tmp_path / "CLAUDE.md").unlink()
    assert checker.problems(tmp_path) == []


def test_the_required_job_pins_its_install_and_names_the_hash_route() -> None:
    """The arm moved with the job, as the #733 note said it would: the default
    ruleset requires this check now (benchweave#748), so the install is the
    hash route from the committed requirements file, and the comment names the
    ruleset that requires it."""
    text = (REPO / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    steps = yaml.safe_load(text)["jobs"]["primitives-catalogue"]["steps"]
    assert [step["run"] for step in steps if "pip install" in step.get("run", "")] == [
        "python3 -m pip install --quiet --require-hashes -r requirements/ci-catalogue.txt"
    ]
    requirements = (REPO / "requirements" / "ci-catalogue.txt").read_text(encoding="utf-8")
    # Both values move with the requirements file, its header and the job's ci.yml comment.
    assert "pyyaml==6.0.4" in requirements
    assert requirements.count("--hash=sha256:") == 75
    comment = re.search(r"^  primitives-catalogue:\n((?:    #[^\n]*\n)+)", text, re.MULTILINE)
    assert comment is not None, "the job has no comment under its header"
    for expected in ("--require-hashes -r", "uv.lock", "23575539"):
        assert expected in comment[1], expected


# --- Tracker benchweave#736: the residuals of #733. They append after the #733
# arms, for the same reason those append after the typing-gate pin.

#: A path component longer than a filesystem accepts. APFS and ext4 take 255 bytes.
TOO_LONG_COMPONENT = "a" * 300


def test_a_root_with_a_component_too_long_for_the_filesystem_is_named(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """A red arm on Python 3.13, and a pin on Python 3.14 and later.

    On 3.13 ``Path.is_file()`` raises for an errno outside the four it ignores,
    and the probe for the catalogue file ran ahead of every handler, so ``check``
    ended as a traceback. On 3.14 the probe answers False, so the run already
    ended in the missing-file line. The arm asks ``_unreadable_line`` which of
    the two lines this interpreter and platform give, and holds ``check`` to
    that one exactly.
    """
    root = tmp_path / TOO_LONG_COMPONENT
    found = checker.problems(root)
    assert found == [_unreadable_line(root)], found
    assert _named_by_main(root, capsys) == found


def _unreadable_line(root: Path) -> str:
    """The one line ``check`` must give for a root it cannot examine.

    The probe for the catalogue file decides which line, so this asks that same
    probe what it does here. Where it raises, the line carries the filesystem's
    reason and none of the exception's own text, which names the catalogue's
    absolute path. Where it answers False, the file is missing.
    """
    try:
        (root / checker.CATALOGUE_RELPATH).is_file()
    except OSError as exc:
        return f"cannot read {checker.CATALOGUE_RELPATH}: {exc.strerror}"
    return f"cannot read {checker.CATALOGUE_RELPATH}: file missing"


def _may_still_search(directory: Path) -> bool:
    """True when a listing of ``directory`` opens, whatever its mode says."""
    try:
        with os.scandir(directory):
            return True
    except PermissionError:
        return False


def test_a_root_under_a_directory_the_process_may_not_search_is_named(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """The same probe reached through a second errno.

    ``PermissionError`` is one class inside ``OSError``, so the arm holds the
    handler to the class and not to one error. The input needs POSIX mode bits,
    which root bypasses and Windows does not keep: where this process can still
    search a mode-000 directory the arm cannot plant its input, and it skips.
    Where it can, it is a red arm on Python 3.13 and a pin on 3.14 and later,
    like the arm above.
    """
    locked = tmp_path / "locked"
    root = locked / "tree"
    _touch_demo_tree(root)
    _write_catalogue(root, {"demo": _entry()})
    locked.chmod(0o000)
    try:
        if _may_still_search(locked):
            pytest.skip("this process may search a mode-000 directory")
        found = checker.problems(root)
        assert found == [_unreadable_line(root)], found
        assert _named_by_main(root, capsys) == found
    finally:
        locked.chmod(0o700)


#: Text that, at the start of a log line, a GitHub Actions runner reads as a
#: workflow command: an error annotation, and a stop-commands token.
ANNOTATION = "::error::title=forged,::forged annotation"
STOP_COMMAND = "::stop-commands::ab12cd34"

#: One character per YAML escape that reaches a catalogue value as a character a
#: log line cannot hold. The id is the escape as a catalogue writes it.
UNPRINTABLES = [
    ("\\e", "\x1b"),
    ("\\x7f", "\x7f"),
    ("\\0", "\x00"),
    ("\\L", "\N{LINE SEPARATOR}"),
    ("\\P", "\N{PARAGRAPH SEPARATOR}"),
    ("\\N", "\x85"),
    ("\\u009b", "\N{CONTROL SEQUENCE INTRODUCER}"),
    ("\\v", "\x0b"),
    ("\\t", "\t"),
    ("\\u0001", "\x01"),
    ("\\u202e", "\N{RIGHT-TO-LEFT OVERRIDE}"),
    ("\\u200b", "\N{ZERO WIDTH SPACE}"),
]
UNPRINTABLE_IDS = [escape for escape, _ in UNPRINTABLES]


def _physical_lines(text: str) -> list[str]:
    """The lines a log reader ends on LF, CRLF or CR.

    ``str.splitlines()`` also ends a line on characters a reader does not, and a
    split on LF alone cannot see that a bare CR forges a line for a CR reader.
    """
    lines = re.split(r"\r\n|\r|\n", text)
    return lines[:-1] if lines[-1] == "" else lines


def _refusals(root: Path, capsys: pytest.CaptureFixture[str]) -> list[str]:
    """The problem lines ``main`` prints for the tree at ``root``, prefix removed.

    The output is held to the log contract first: nothing on stdout, no line of
    either stream starting a workflow command, and no character that cannot
    print in any line. Then one line for every problem the checker found.
    """
    code = checker.main(["--root", str(root)])
    captured = capsys.readouterr()
    assert (code, captured.out) == (1, ""), captured.err
    lines = _physical_lines(captured.out) + _physical_lines(captured.err)
    for line in lines:
        assert not line.startswith(("::", "##[")), line
        assert line.isprintable(), line
    found = [line.removeprefix(PREFIX) for line in _physical_lines(captured.err)]
    assert len(found) == len(checker.problems(root)), found
    return found


def _line_starting(found: list[str], prefix: str | tuple[str, ...]) -> str:
    """The one problem line in ``found`` that starts with ``prefix``."""
    matching = [line for line in found if line.startswith(prefix)]
    assert len(matching) == 1, found
    return matching[0]


def test_an_entry_id_holding_a_line_break_cannot_start_a_workflow_command(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Holds the line ``catalogue entry '{identifier}' has no CLAUDE.md
    Architecture map row.`` A red arm: at base its second line started with the
    stop-commands token."""
    _touch_demo_tree(tmp_path)
    _write_catalogue(
        tmp_path, {"demo": _entry(id="alpha\n" + STOP_COMMAND)}, map_labels=["Other"]
    )
    found = _refusals(tmp_path, capsys)
    line = _line_starting(found, "catalogue entry 'alpha")
    assert line.endswith(f"{STOP_COMMAND}' has no CLAUDE.md Architecture map row."), line


def test_a_duplicate_id_holding_a_line_break_cannot_start_a_workflow_command(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Holds the line ``duplicate entry id '{duplicate}'.`` A red arm."""
    _touch_demo_tree(tmp_path)
    ident = "demo\n" + STOP_COMMAND
    _write_catalogue(
        tmp_path,
        {"one": _entry(id=ident), "two": _entry(id=ident)},
        map_labels=["Demo", "Demo again"],
    )
    found = _refusals(tmp_path, capsys)
    line = _line_starting(found, "duplicate entry id 'demo")
    assert line.endswith(f"{STOP_COMMAND}'."), line


@pytest.mark.parametrize("listed", ["/etc\n" + ANNOTATION, "../up.py\n" + ANNOTATION], ids=[
    "absolute",
    "dotdot",
])
def test_an_escaping_path_holding_a_line_break_cannot_start_a_workflow_command(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], listed: str
) -> None:
    """Holds the line ``path '{listed_path}' escapes the repository root.`` A red
    arm, for an absolute path and for one that climbs out with ``..``."""
    _touch_demo_tree(tmp_path)
    _write_catalogue(
        tmp_path, {"demo": _entry(code=["src/demo/demo.py", listed])}, map_labels=["Demo"]
    )
    found = _refusals(tmp_path, capsys)
    line = _line_starting(found, "path '")
    assert line.endswith("' escapes the repository root."), line
    assert ANNOTATION in line, line


def test_a_path_the_filesystem_will_not_examine_cannot_start_a_workflow_command(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Holds the line ``cannot examine path '{listed_path}' (listed by ...): ...``.

    On Python 3.13 the long component makes the probe raise, so the line is that
    one. On 3.14 and later the probe answers False, so the line is the
    missing-path one. Both carry the planted value, and at base both were forged
    by it: a red arm on every interpreter.
    """
    _touch_demo_tree(tmp_path)
    listed = "src/" + "a" * 150 + "\n" + ANNOTATION + "a" * 150
    _write_catalogue(
        tmp_path, {"demo": _entry(code=["src/demo/demo.py", listed])}, map_labels=["Demo"]
    )
    found = _refusals(tmp_path, capsys)
    line = _line_starting(found, ("cannot examine path '", "missing path '"))
    assert ANNOTATION in line, line


@pytest.mark.parametrize("break_", ["\n", "\r\n", "\r"], ids=["lf", "crlf", "cr"])
def test_a_missing_path_holding_a_line_break_cannot_start_a_workflow_command(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], break_: str
) -> None:
    """Holds the line ``missing path '{listed_path}' (listed by ...).`` A red arm
    for each way a value can end a line. The bare CR is the one a test that
    splits on LF alone cannot see: it forges a line only for a reader that ends
    a line on CR, which a GitHub Actions runner is."""
    _touch_demo_tree(tmp_path)
    _write_catalogue(
        tmp_path,
        {"demo": _entry(code=["src/demo/demo.py", "gone" + break_ + ANNOTATION])},
        map_labels=["Demo"],
    )
    found = _refusals(tmp_path, capsys)
    line = _line_starting(found, "missing path 'gone")
    assert line.endswith("' (listed by `demo`)."), line
    assert ANNOTATION in line, line


def test_an_identifier_list_holding_a_line_break_cannot_start_a_workflow_command(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Holds the identifier list ``_join`` builds for the lines that name who
    lists a path. The path is plain; the break is in the ``id``. A red arm: the
    first forged line at base is the inventory line for the same ``id``, because
    a break in an ``id`` reaches both lines. The arm then holds this one too."""
    _touch_demo_tree(tmp_path)
    _write_catalogue(
        tmp_path,
        {"demo": _entry(id="demo\n" + ANNOTATION, code=["src/demo/demo.py", "gone"])},
        map_labels=["Demo"],
    )
    found = _refusals(tmp_path, capsys)
    line = _line_starting(found, "missing path 'gone' (listed by `demo")
    assert line.endswith("`)."), line
    assert ANNOTATION in line, line


def test_a_value_that_ends_in_a_line_break_is_still_one_line(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """A value with nothing after its line break forges no command, and still
    split one problem over two lines at base. The line is the missing-path one.
    A red arm."""
    _touch_demo_tree(tmp_path)
    _write_catalogue(
        tmp_path,
        {"demo": _entry(code=["src/demo/demo.py", "gone\n"])},
        map_labels=["Demo"],
    )
    found = _refusals(tmp_path, capsys)
    line = _line_starting(found, "missing path 'gone")
    assert line.endswith("' (listed by `demo`)."), line
    assert not line.startswith("missing path 'gone' (listed by"), line


def test_a_root_path_holding_a_line_break_cannot_start_a_workflow_command(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Holds the line ``root '{listed_path}' is not a directory (listed by
    `{entry.identifier}`).`` A red arm."""
    _touch_demo_tree(tmp_path)
    _write_catalogue(
        tmp_path, {"demo": _entry(roots=["src/demo.py\n" + ANNOTATION])}, map_labels=["Demo"]
    )
    _touch(tmp_path, "src/demo.py")
    found = _refusals(tmp_path, capsys)
    line = _line_starting(found, "root 'src/demo.py")
    assert line.endswith("' is not a directory (listed by `demo`)."), line
    assert ANNOTATION in line, line


#: A demo catalogue whose missing path holds ``@@ESCAPE@@`` where a catalogue
#: writes one YAML escape. The loader refuses a raw control byte, so an escape
#: is how such a character reaches a value.
CATALOGUE_WITH_AN_ESCAPE = """\
owner: Stephen
review: every six months
next_review: '2027-06-04'
entries:
  - id: demo
    group: demo
    name: Demo
    summary: One block.
    roots:
      - src/demo/
    code:
      - src/demo/demo.py
      - "gone@@ESCAPE@@end"
    docs:
      - docs/internal/invariants.md
    adrs:
      - docs/adr/0001-demo.md
"""


@pytest.mark.parametrize(("escape", "char"), UNPRINTABLES, ids=UNPRINTABLE_IDS)
def test_an_unprintable_character_in_a_value_cannot_reach_the_log_raw(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], escape: str, char: str
) -> None:
    """A red arm. At base the loader put every one of the twelve characters into
    the value and the missing-path line printed it raw. The arm reads the file
    back through the loader, so it proves its own input, and then holds the line
    to ``str.isprintable()``. That rejects the Unicode line separators and the
    format characters too, not only the C0 and C1 controls."""
    _touch_demo_tree(tmp_path)
    _write_map(tmp_path, ["Demo"])
    path = tmp_path / "docs" / "internal" / "primitives-catalogue.yaml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(CATALOGUE_WITH_AN_ESCAPE.replace("@@ESCAPE@@", escape), encoding="utf-8")
    entries, _ = checker.load_entries(path)
    assert entries[0].code_roots[1] == f"gone{char}end"
    found = _refusals(tmp_path, capsys)
    line = _line_starting(found, "missing path 'gone")
    assert line.endswith("end' (listed by `demo`)."), line
    assert not line.startswith("missing path 'goneend'"), line


#: Two malformed catalogues. Each is one refusal whose text from the loader is
#: itself more than one line: 2 and 3 physical lines at base.
MALFORMED = [
    (
        "mapping-values",
        "owner: Stephen\nreview: every six months\nnext_review: '2027-06-04'\n"
        "entries:\n  - id: demo: oops\n",
    ),
    ("tab", "owner: Stephen\nreview: every six months\nnext_review: '2027-06-04'\n"
     "entries:\n\t- id: demo\n"),
]


@pytest.mark.parametrize(("malformed", "text"), MALFORMED, ids=[name for name, _ in MALFORMED])
def test_a_refusal_whose_own_text_spans_lines_prints_as_one_line(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], malformed: str, text: str
) -> None:
    """PyYAML joins an error's parts with line breaks, and quotes the catalogue's
    absolute path in a mark on a line of its own. One refusal printed as 2 or 3
    physical lines at base. A red arm: one refusal is one line."""
    _write_catalogue(tmp_path, {"demo": _entry()})
    path = tmp_path / "docs" / "internal" / "primitives-catalogue.yaml"
    path.write_text(text, encoding="utf-8")
    found = _refusals(tmp_path, capsys)
    assert len(found) == 1, found
    assert found[0].startswith(f"{checker.CATALOGUE_RELPATH}: not readable YAML: "), found[0]


# --- Tracker benchweave#739: a key one mapping gives twice. They append after the
# #736 arms, for the same reason those append after the #733 arms.

#: The metadata and the demo entry as raw text. ``yaml.safe_dump`` cannot write a key
#: twice, so a catalogue that gives one is written as raw text.
RAW_METADATA = "owner: Stephen\nreview: every six months\nnext_review: '2027-06-04'\n"
RAW_ENTRY_PATHS = (
    "    roots:\n      - src/demo/\n"
    "    code:\n      - src/demo/demo.py\n"
    "    docs:\n      - docs/internal/invariants.md\n"
    "    adrs:\n      - docs/adr/0001-demo.md\n"
)


def _raw_entry(more: str = "") -> str:
    """``entries`` holding the demo entry, with ``more`` as lines after its ``summary``."""
    head = "entries:\n  - id: demo\n    group: demo\n    name: Demo\n    summary: One block.\n"
    return head + more + RAW_ENTRY_PATHS


def _write_raw_catalogue(root: Path, text: str, map_labels: list[str] | None = None) -> Path:
    """Write ``text`` as the catalogue under ``root``, and its map; the catalogue's path."""
    path = root / "docs" / "internal" / "primitives-catalogue.yaml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    _write_map(root, map_labels if map_labels is not None else ["Demo"])
    return path


#: A key holding a line break, then the text of a workflow command: read from the start
#: of a log line, a runner takes the second line for the command. The escape is the two
#: characters backslash and n, as a catalogue writes it.
BREAKING_KEY = '"x\\n::error::forged"'

#: The catalogue that gives that key twice: once before the metadata, once after the entry.
CATALOGUE_WITH_A_REPEATED_BREAKING_KEY = (
    BREAKING_KEY + ": 1\n" + RAW_METADATA + _raw_entry() + BREAKING_KEY + ": 2\n"
)

#: The entry is only a merge of an anchored mapping that gives ``id`` twice.
CATALOGUE_MERGING_A_REPEAT = """\
owner: Stephen
review: every six months
next_review: '2027-06-04'
entries:
  - <<: &b
      id: demo
      id: other
    group: demo
    name: Demo
    summary: One block.
    roots:
      - src/demo/
    code:
      - src/demo/demo.py
    docs:
      - docs/internal/invariants.md
    adrs:
      - docs/adr/0001-demo.md
"""

#: A catalogue that gives one key twice, on a tree whose only problem is that key.
#: Each row: a name; the catalogue; the key's ``repr``, as the refusal names it; every
#: spelling the catalogue gives the key in, from which the arm reads the line of each
#: occurrence; and the rows of the map, where ``Demo`` is not the surviving name.
DUPLICATES = [
    (
        "id-replaced",
        RAW_METADATA + _raw_entry("    id: other\n"),
        "'id'",
        ("id: demo", "id: other"),
        ["Other"],
    ),
    ("id-same-value", RAW_METADATA + _raw_entry("    id: demo\n"), "'id'", ("id: demo",), None),
    (
        "id-quoted",
        RAW_METADATA + _raw_entry('    "id": other\n'),
        "'id'",
        ("id: demo", '"id": other'),
        ["Other"],
    ),
    (
        "id-trailing-space",
        RAW_METADATA + _raw_entry("    id : other\n"),
        "'id'",
        ("id: demo", "id : other"),
        ["Other"],
    ),
    (
        "metadata-owner",
        "owner: Stephen\nreview: every six months\nowner: Stephen\n"
        "next_review: '2027-06-04'\n" + _raw_entry(),
        "'owner'",
        ("owner: Stephen",),
        None,
    ),
    (
        "entries-list",
        RAW_METADATA + "entries:\n  - id: replaced\n" + _raw_entry(),
        "'entries'",
        ("entries:",),
        None,
    ),
    (
        "mapping-never-read",
        RAW_METADATA + "practices:\n  - id: BP-0152\n    id: BP-0105\n" + _raw_entry(),
        "'id'",
        ("id: BP-0152", "id: BP-0105"),
        None,
    ),
    (
        "flow-style",
        RAW_METADATA + (
            "entries:\n"
            "  - {id: demo, group: demo, name: Demo, summary: One block., roots: [src/demo/],"
            " code: [src/demo/demo.py], docs: [docs/internal/invariants.md],"
            " adrs: [docs/adr/0001-demo.md], id: other}\n"
        ),
        "'id'",
        ("id: demo", "id: other"),
        ["Other"],
    ),
    ("merge-value-only", CATALOGUE_MERGING_A_REPEAT, "'id'", ("id: demo", "id: other"), ["Other"]),
    ("value-key", "= : a\n" + RAW_METADATA + _raw_entry() + "= : a\n", "'='", ("= : a",), None),
    (
        "null-spellings",
        RAW_METADATA + "~: a\nnull: b\n" + _raw_entry(),
        "None",
        ("~: a", "null: b"),
        None,
    ),
    (
        "bool-spellings",
        RAW_METADATA + "yes: a\ntrue: b\n" + _raw_entry(),
        "True",
        ("yes: a", "true: b"),
        None,
    ),
    (
        "int-and-float",
        RAW_METADATA + "1: a\n1.0: b\n" + _raw_entry(),
        "1.0",
        ("1: a", "1.0: b"),
        None,
    ),
    (
        "key-with-a-line-break",
        CATALOGUE_WITH_A_REPEATED_BREAKING_KEY,
        "'x\\n::error::forged'",
        (BREAKING_KEY,),
        None,
    ),
]

LOAD_SITES = [
    (_named_by_main, "not readable YAML"),
    (_named_by_load_entries, "not valid YAML"),
]


def _lines_giving(text: str, spellings: tuple[str, ...]) -> list[int]:
    """The numbers of the lines of ``text`` that give the key, in any of ``spellings``.

    The arm reads the line of each occurrence from the catalogue itself, so a line
    number in a refusal is held to the text and not to a second copy of it.
    """
    return sorted(
        number
        for spelling in spellings
        for number, line in enumerate(text.split("\n"), 1)
        if spelling in line
    )


def _repeated_key_line(
    root: Path,
    capsys: pytest.CaptureFixture[str],
    load: Callable[[Path, pytest.CaptureFixture[str]], list[str]],
    named: str,
    text: str,
    key: str,
    spellings: tuple[str, ...],
    map_labels: list[str] | None,
) -> None:
    """Hold ``load`` to the one problem line a catalogue that gives a key twice gets.

    The catalogue stands on a tree whose only problem is that key. The line is held to
    its prefix, to the key's ``repr`` beside the word ``duplicate``, and to the line of
    the first and of the repeated occurrence.
    """
    _touch_demo_tree(root)
    _write_raw_catalogue(root, text, map_labels)
    found = load(root, capsys)
    assert len(found) == 1, found
    given = _lines_giving(text, spellings)
    assert len(given) == 2, given
    line = found[0]
    assert line.startswith(f"{checker.CATALOGUE_RELPATH}: {named}: "), line
    assert f"duplicate key {key}" in line, line
    assert f"first given at line {given[0]}, column" in line, line
    assert line.rsplit(", line ", 1)[-1].startswith(f"{given[1]}, column"), line


@pytest.mark.parametrize(("load", "named"), LOAD_SITES, ids=["main", "load_entries"])
@pytest.mark.parametrize(
    ("name", "text", "key", "spellings", "map_labels"),
    DUPLICATES,
    ids=[row[0] for row in DUPLICATES],
)
def test_a_key_one_mapping_gives_twice_is_refused_at_both_load_sites(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    load: Callable[[Path, pytest.CaptureFixture[str]], list[str]],
    named: str,
    name: str,
    text: str,
    key: str,
    spellings: tuple[str, ...],
    map_labels: list[str] | None,
) -> None:
    """A red arm: at base the loader kept the later value and the run ended ``1 entries,
    4 paths, all present.`` The entry's identity could be replaced with no refusal.

    The keys are compared as the loader builds them, never as the file spells them:
    ``id`` and ``"id"`` are one key, and so are ``id`` and ``id `` with a trailing
    space, ``~`` and ``null``, ``yes`` and ``true``, ``1`` and ``1.0``. Every mapping
    counts, a mapping the checker never reads and one that exists only as a merge
    value included. The value key ``=`` counts as the key ``'='``."""
    _repeated_key_line(tmp_path, capsys, load, named, text, key, spellings, map_labels)


def test_a_repeated_key_holding_a_line_break_cannot_start_a_workflow_command(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Holds the new refusal to the one-line rule at the print site. A red arm: at base
    the run ended ``all present.`` The key's ``repr`` carries its line break as an
    escape, and the loader's mark carries a line break of its own. Both must reach the
    log as one printable line, and no line may start a workflow command."""
    _touch_demo_tree(tmp_path)
    _write_raw_catalogue(tmp_path, CATALOGUE_WITH_A_REPEATED_BREAKING_KEY)
    assert checker.main(["--root", str(tmp_path)]) == 1
    captured = capsys.readouterr()
    assert captured.out == "", captured.out
    lines = _physical_lines(captured.err)
    assert len(lines) == 1, lines
    [line] = lines
    assert line.startswith(
        PREFIX + f"{checker.CATALOGUE_RELPATH}: not readable YAML: found duplicate key "
    ), line
    assert "'x\\n::error::forged'" in line, line
    assert line.isprintable(), line
    assert not line.startswith(("::", "##[")), line


# --- The pins. Each passes on the checker before #739 too, and holds the refusal to
# the loader's own meaning: none is red evidence for the defect.

#: Two catalogues where ``id`` is one key of each of two mappings.
SAME_KEY_TWO_MAPPINGS = [
    (
        "two-entries",
        RAW_METADATA
        + _raw_entry()
        + "  - id: demo-again\n    group: demo\n    name: Demo again\n"
        "    summary: Another block.\n"
        + RAW_ENTRY_PATHS,
        ["Demo", "Demo again"],
    ),
    ("two-levels", RAW_METADATA + "practices:\n  - id: BP-0152\n" + _raw_entry(), None),
]


@pytest.mark.parametrize(
    ("name", "text", "map_labels"),
    SAME_KEY_TWO_MAPPINGS,
    ids=[row[0] for row in SAME_KEY_TWO_MAPPINGS],
)
def test_the_same_key_in_two_mappings_is_not_a_repeat(
    tmp_path: Path, name: str, text: str, map_labels: list[str] | None
) -> None:
    """A pin, not a red arm: it passes on the checker before #739 too. It holds that a
    key belongs to one mapping and not to the document: two entries each say ``id``,
    and ``id`` sits at two nesting levels. It kills a scan over every key the document
    holds."""
    _touch_demo_tree(tmp_path)
    _write_raw_catalogue(tmp_path, text, map_labels)
    assert checker.problems(tmp_path) == []


def test_a_key_a_merge_brings_in_that_the_mapping_rewrites_is_not_a_repeat(
    tmp_path: Path,
) -> None:
    """A pin, not a red arm: it passes on the checker before #739 too. It holds that a
    merged pair is not one of the mapping's own: the entry merges ``id: other`` and
    gives ``id: demo`` of its own, which is an override and not a repeat. It kills a
    scan placed after the merge, which reads both."""
    text = """\
owner: Stephen
review: every six months
next_review: '2027-06-04'
base: &b
  id: other
  group: demo
  name: Demo
  summary: One block.
  roots:
    - src/demo/
  code:
    - src/demo/demo.py
  docs:
    - docs/internal/invariants.md
  adrs:
    - docs/adr/0001-demo.md
entries:
  - <<: *b
    id: demo
"""
    _touch_demo_tree(tmp_path)
    _write_raw_catalogue(tmp_path, text)
    assert checker.problems(tmp_path) == []


def test_a_merge_source_nested_deeper_than_its_target_is_scanned_once(tmp_path: Path) -> None:
    """A pin, not a red arm: it passes on the checker before #739 too. It holds that the
    scan runs once per mapping, at its first visit. The source ``s`` merges ``k: 1`` and
    gives ``k: 2`` of its own. The entry that merges ``s`` sits above it in the document,
    so ``s`` is flattened for the entry before it is constructed on its own. It kills a
    scan that runs at every flatten, which reads ``s`` the second time with the merged
    pair in it."""
    text = """\
owner: Stephen
review: every six months
next_review: '2027-06-04'
t: &t {k: 1}
a:
  x:
    y:
      s: &s
        <<: *t
        k: 2
entries:
  - <<: *s
    id: demo
    group: demo
    name: Demo
    summary: One block.
    roots:
      - src/demo/
    code:
      - src/demo/demo.py
    docs:
      - docs/internal/invariants.md
    adrs:
      - docs/adr/0001-demo.md
"""
    _touch_demo_tree(tmp_path)
    _write_raw_catalogue(tmp_path, text)
    assert checker.problems(tmp_path) == []


def test_two_merge_keys_in_one_mapping_are_not_a_repeat(tmp_path: Path) -> None:
    """A pin, not a red arm: it passes on the checker before #739 too. It holds that
    ``<<`` is a merge key and not a key of the mapping: the entry merges two mappings,
    each by its own ``<<``. It kills a scan that builds every key node, under which the
    entry gives ``'<<'`` twice."""
    text = """\
owner: Stephen
review: every six months
next_review: '2027-06-04'
identity: &identity
  id: demo
  group: demo
text: &text
  name: Demo
  summary: One block.
entries:
  - <<: *identity
    <<: *text
    roots:
      - src/demo/
    code:
      - src/demo/demo.py
    docs:
      - docs/internal/invariants.md
    adrs:
      - docs/adr/0001-demo.md
"""
    _touch_demo_tree(tmp_path)
    _write_raw_catalogue(tmp_path, text)
    assert checker.problems(tmp_path) == []


def test_two_keys_that_differ_in_case_are_not_a_repeat(tmp_path: Path) -> None:
    """A pin, not a red arm: it passes on the checker before #739 too. It holds that
    ``id`` and ``ID`` are two keys. It kills a comparison that folds the case of a key
    or changes the key in any other way before it compares."""
    _touch_demo_tree(tmp_path)
    _write_raw_catalogue(tmp_path, RAW_METADATA + _raw_entry("    ID: other\n"))
    assert checker.problems(tmp_path) == []


def test_the_value_key_given_once_is_not_a_repeat(tmp_path: Path) -> None:
    """A pin, not a red arm: it passes on the checker before #739 too. It holds that
    ``=`` is a key the loader accepts and takes as the text ``'='``. The base class
    re-tags it as a string before the scan builds it. It kills a scan placed before
    that, where the key's own tag names no constructor and the loader refuses it."""
    text = "= : a\n" + RAW_METADATA + _raw_entry()
    assert yaml.safe_load(text)["="] == "a"
    _touch_demo_tree(tmp_path)
    _write_raw_catalogue(tmp_path, text)
    assert checker.problems(tmp_path) == []


#: A demo catalogue whose entry carries text that reads like a second ``id``, where
#: ``@@LOOK_ALIKE@@`` stands for that text.
CATALOGUE_WITH_A_LOOK_ALIKE = """\
owner: Stephen
review: every six months
next_review: '2027-06-04'
entries:
  - id: demo
    group: demo
    name: Demo
@@LOOK_ALIKE@@
    roots:
      - src/demo/
    code:
      - src/demo/demo.py
    docs:
      - docs/internal/invariants.md
    adrs:
      - docs/adr/0001-demo.md
"""

LOOK_ALIKES = [
    ("block-scalar", "    summary: |\n      id: other"),
    ("comment", "    summary: One block.\n    # id: other"),
]


@pytest.mark.parametrize(("name", "look_alike"), LOOK_ALIKES, ids=[row[0] for row in LOOK_ALIKES])
def test_text_that_reads_like_a_repeated_key_is_not_a_key(
    tmp_path: Path, name: str, look_alike: str
) -> None:
    """A pin, not a red arm: it passes on the checker before #739 too. It holds that
    only keys count: a block scalar's text, and a comment, each hold the line that says
    ``id: other``, inside the entry whose ``id`` is ``demo``. The arm proves its input
    by reading the entry back through the loader: eight keys, ``id`` once. It kills a
    pre-scan of the raw text."""
    text = CATALOGUE_WITH_A_LOOK_ALIKE.replace("@@LOOK_ALIKE@@", look_alike)
    assert list(yaml.safe_load(text)["entries"][0]) == [
        "id",
        "group",
        "name",
        "summary",
        "roots",
        "code",
        "docs",
        "adrs",
    ]
    _touch_demo_tree(tmp_path)
    _write_raw_catalogue(tmp_path, text)
    assert checker.problems(tmp_path) == []


def test_a_key_the_loader_cannot_hash_keeps_the_loader_s_own_refusal(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """A pin, not a red arm: it passes on the checker before #739 too. It holds that a
    sequence used as a key ends in the loader's own line, ``found unhashable key``, at
    both load sites, and not in a traceback. The scan looks each key up in a ``dict``,
    which raises for a key it cannot hash, so it leaves that key to the loader. It kills
    a scan that refuses on any error a key raises."""
    path = _write_raw_catalogue(tmp_path, "? [a, b]\n: c\n" + RAW_METADATA + _raw_entry())
    with path.open("r", encoding="utf-8") as handle, pytest.raises(yaml.YAMLError) as plain:
        yaml.safe_load(handle)
    _entries, found = checker.load_entries(path)
    assert found == [f"{checker.CATALOGUE_RELPATH}: not valid YAML: {plain.value}"], found
    lines = _refusals(tmp_path, capsys)
    assert len(lines) == 1, lines
    assert lines[0].startswith(
        f"{checker.CATALOGUE_RELPATH}: not readable YAML: while constructing a mapping"
    ), lines[0]
    assert "found unhashable key" in lines[0], lines[0]


# --- Tracker benchweave#741: a scalar whose standard tag its text cannot fill. They
# append after the #739 pins, for the same reason.

#: The four standard tags whose constructor raises for a text the tag cannot hold, each as
#: the loader resolved it. That spelling is the same however the scalar was typed: ``!!int``
#: and ``!<tag:yaml.org,2002:int>`` resolve alike, and so does a plain scalar the resolver
#: types the same way.
INT = "tag:yaml.org,2002:int"
FLOAT = "tag:yaml.org,2002:float"
BOOL = "tag:yaml.org,2002:bool"
TIMESTAMP = "tag:yaml.org,2002:timestamp"


def _rewritten(text: str, old: str, new: str) -> str:
    """``text`` with its one occurrence of ``old`` replaced by ``new``."""
    assert text.count(old) == 1, old
    return text.replace(old, new)


#: The entry is a merge of an anchored mapping whose one value its tag cannot fill.
CATALOGUE_MERGING_AN_UNFILLABLE_VALUE = """\
owner: Stephen
review: every six months
next_review: '2027-06-04'
t: &t
  x: !!int not-a-number
entries:
  - <<: *t
    id: demo
    group: demo
    name: Demo
    summary: One block.
    roots:
      - src/demo/
    code:
      - src/demo/demo.py
    docs:
      - docs/internal/invariants.md
    adrs:
      - docs/adr/0001-demo.md
"""

#: A catalogue with one scalar whose standard tag its text cannot fill, on a tree whose only
#: problem is that scalar. Each row: a name; the catalogue; the tag as the loader resolved
#: it; the scalar's text; and a spelling the catalogue gives where the node starts, from
#: which the arm reads that line: the tag's line where one is written, and the scalar's own
#: where none is.
UNFILLABLE_SCALARS = [
    (
        "int-text",
        RAW_METADATA + _raw_entry() + "x: !!int not-a-number\n",
        INT,
        "not-a-number",
        "!!int not-a-number",
    ),
    ("int-empty", RAW_METADATA + _raw_entry() + "x: !!int\n", INT, "", "x: !!int"),
    (
        "int-sign",
        RAW_METADATA + _raw_entry() + 'x: !!int "-"\n',
        INT,
        "-",
        "x: !!int",
    ),
    (
        "float-text",
        RAW_METADATA + _raw_entry() + "x: !!float not-a-number\n",
        FLOAT,
        "not-a-number",
        "!!float not-a-number",
    ),
    (
        "float-empty",
        RAW_METADATA + _raw_entry() + "x: !!float\n",
        FLOAT,
        "",
        "x: !!float",
    ),
    (
        "bool-text",
        RAW_METADATA + _raw_entry() + "x: !!bool maybe\n",
        BOOL,
        "maybe",
        "!!bool maybe",
    ),
    (
        "timestamp-text",
        RAW_METADATA + _raw_entry() + "x: !!timestamp not-a-date\n",
        TIMESTAMP,
        "not-a-date",
        "!!timestamp not-a-date",
    ),
    (
        "timestamp-range",
        RAW_METADATA + _raw_entry() + "x: !!timestamp 2026-13-01\n",
        TIMESTAMP,
        "2026-13-01",
        "!!timestamp 2026-13-01",
    ),
    (
        "plain-timestamp-range",
        RAW_METADATA + _raw_entry() + "x: 2026-13-01\n",
        TIMESTAMP,
        "2026-13-01",
        "x: 2026-13-01",
    ),
    (
        "key-int",
        RAW_METADATA + "!!int not-a-number: x\n" + _raw_entry(),
        INT,
        "not-a-number",
        "!!int not-a-number",
    ),
    ("key-int-empty", RAW_METADATA + "!!int : x\n" + _raw_entry(), INT, "", "!!int : x"),
    (
        "key-bool",
        RAW_METADATA + "!!bool maybe: x\n" + _raw_entry(),
        BOOL,
        "maybe",
        "!!bool maybe",
    ),
    (
        "key-timestamp",
        RAW_METADATA + "!!timestamp not-a-date: x\n" + _raw_entry(),
        TIMESTAMP,
        "not-a-date",
        "!!timestamp not-a-date",
    ),
    (
        "field",
        RAW_METADATA
        + _rewritten(_raw_entry(), "summary: One block.", "summary: !!int not-a-number"),
        INT,
        "not-a-number",
        "summary: !!int not-a-number",
    ),
    (
        "metadata",
        _rewritten(RAW_METADATA, "owner: Stephen", "owner: !!bool maybe") + _raw_entry(),
        BOOL,
        "maybe",
        "owner: !!bool maybe",
    ),
    (
        "list-item",
        RAW_METADATA + _raw_entry() + "x:\n  - 1\n  - !!int not-a-number\n",
        INT,
        "not-a-number",
        "!!int not-a-number",
    ),
    (
        "mapping-never-read",
        RAW_METADATA
        + "practices:\n  - id: BP-0152\n    why: !!int not-a-number\n"
        + _raw_entry(),
        INT,
        "not-a-number",
        "!!int not-a-number",
    ),
    (
        "merge-value-only",
        CATALOGUE_MERGING_AN_UNFILLABLE_VALUE,
        INT,
        "not-a-number",
        "!!int not-a-number",
    ),
    (
        "block-scalar",
        RAW_METADATA + _raw_entry() + "x: !!int |-\n      not-a-number\n",
        INT,
        "not-a-number",
        "x: !!int |-",
    ),
    (
        "verbatim-tag",
        RAW_METADATA + _raw_entry() + "x: !<tag:yaml.org,2002:int> not-a-number\n",
        INT,
        "not-a-number",
        "!<tag:yaml.org,2002:int>",
    ),
    (
        "key-after-value",
        RAW_METADATA + _raw_entry() + "x: !!int not-a-number\n!!bool maybe: y\n",
        BOOL,
        "maybe",
        "!!bool maybe: y",
    ),
    (
        "log-contract",
        RAW_METADATA + "!!bool " + BREAKING_KEY + ": 1\n" + _raw_entry(),
        BOOL,
        "x\n::error::forged",
        BREAKING_KEY,
    ),
]

#: A scalar whose text holds a character a log line cannot carry, written as the catalogue
#: writes it in a double-quoted scalar. The first row is ``log-contract`` again: the same
#: catalogue, held to the log contract on its own. The other two put the character in a
#: value under ``!!int``: a Unicode line separator, and a vertical tab.
BREAKING_SCALARS = [
    UNFILLABLE_SCALARS[-1],
    (
        "value-line-separator",
        RAW_METADATA + _raw_entry() + 'x: !!int "one\\u2028two"\n',
        INT,
        "one\u2028two",
        'x: !!int "one\\u2028two"',
    ),
    (
        "value-vertical-tab",
        RAW_METADATA + _raw_entry() + 'x: !!int "one\\vtwo"\n',
        INT,
        "one\x0btwo",
        'x: !!int "one\\vtwo"',
    ),
]


def _holds_an_unfillable_line(
    line: str, named: str, text: str, tag: str, scalar: str, spelling: str
) -> None:
    """Hold one problem line to what the refusal of a scalar its tag cannot fill names.

    The line is held to its prefix, to the tag as the loader resolved it, to the scalar's
    text as its ``repr``, and to the line where the node starts, which is read from the
    catalogue itself and not from a second copy of it.
    """
    assert line.startswith(f"{checker.CATALOGUE_RELPATH}: {named}: "), line
    assert tag in line, line
    assert repr(scalar) in line, line
    [given] = _lines_giving(text, (spelling,))
    assert line.rsplit(", line ", 1)[-1].startswith(f"{given}, column"), line


def _unfillable_line(
    root: Path,
    capsys: pytest.CaptureFixture[str],
    load: Callable[[Path, pytest.CaptureFixture[str]], list[str]],
    named: str,
    text: str,
    tag: str,
    scalar: str,
    spelling: str,
) -> None:
    """Hold ``load`` to the one problem line a scalar its tag cannot fill gets."""
    _touch_demo_tree(root)
    _write_raw_catalogue(root, text)
    found = load(root, capsys)
    assert len(found) == 1, found
    _holds_an_unfillable_line(found[0], named, text, tag, scalar, spelling)


@pytest.mark.parametrize(("load", "named"), LOAD_SITES, ids=["main", "load_entries"])
@pytest.mark.parametrize(
    ("name", "text", "tag", "scalar", "spelling"),
    UNFILLABLE_SCALARS,
    ids=[row[0] for row in UNFILLABLE_SCALARS],
)
def test_a_scalar_its_tag_cannot_fill_is_refused_at_both_load_sites(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    load: Callable[[Path, pytest.CaptureFixture[str]], list[str]],
    named: str,
    name: str,
    text: str,
    tag: str,
    scalar: str,
    spelling: str,
) -> None:
    """A red arm: at base the constructor's own exception left the checker and the run ended
    as a traceback. PyYAML's constructors for ``!!int``, ``!!float``, ``!!bool`` and
    ``!!timestamp`` raise a plain ``ValueError``, ``IndexError``, ``KeyError`` or
    ``AttributeError`` for a text the tag cannot hold. None is a ``yaml.YAMLError``, so
    neither load site named one.

    Each tag is refused in the shapes a catalogue can give it: an unread field, an empty
    text, a quoted sign, a key, a key with an empty text, a field the checker reads, the
    metadata, an item of a list, a mapping the checker never reads, a mapping that exists
    only as a merge value, a block scalar, and the tag written out in full.
    ``plain-timestamp-range`` holds that the check sits on the tag and not on its spelling:
    no tag is written, and the resolver's own choice of ``timestamp`` for ``2026-13-01`` is
    refused like the written one. ``key-after-value`` holds the loader's order: the scan
    builds each mapping's keys before their values, so a badly tagged key on a LATER line is
    named over a badly tagged value on an earlier one, and the line is the key's."""
    _unfillable_line(tmp_path, capsys, load, named, text, tag, scalar, spelling)


@pytest.mark.parametrize(
    ("name", "text", "tag", "scalar", "spelling"),
    BREAKING_SCALARS,
    ids=[row[0] for row in BREAKING_SCALARS],
)
def test_an_unfillable_scalar_holding_a_line_break_cannot_start_a_workflow_command(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    name: str,
    text: str,
    tag: str,
    scalar: str,
    spelling: str,
) -> None:
    """Holds the new refusal to the one-line rule at the print site. A red arm: at base the
    run ended as a traceback. The scalar's ``repr`` carries its line break as an escape, and
    the loader's mark carries a line break of its own. Both must reach the log as one
    printable line, and no line may start a workflow command."""
    _touch_demo_tree(tmp_path)
    _write_raw_catalogue(tmp_path, text)
    assert checker.main(["--root", str(tmp_path)]) == 1
    captured = capsys.readouterr()
    assert captured.out == "", captured.out
    lines = _physical_lines(captured.err)
    assert len(lines) == 1, lines
    [line] = lines
    _holds_an_unfillable_line(
        line.removeprefix(PREFIX), "not readable YAML", text, tag, scalar, spelling
    )
    assert line.startswith(PREFIX), line
    assert line.isprintable(), line
    assert not line.startswith(("::", "##[")), line


# --- The pins. Each passes on the checker before #741 too, and holds the check to the
# loader's own meaning: none is red evidence for the defect.

#: A text under each standard tag that the base constructor accepts, as the unread field
#: ``x:`` gives it. The four checked tags come first, each with a form a pattern of the
#: checker's own could refuse: the sexagesimal, the underscore, the text with spaces, the
#: overflow to infinity, and ``.nan``. Then the tags the check does not touch.
FILLING_TAGS = [
    "!!int 5",
    "!!int 0x1F",
    "!!int 1:2:3",
    "!!int -5",
    "!!int 1_000",
    '!!int " 12 "',
    "!!float 1.5",
    "!!float .inf",
    "!!float .nan",
    "!!float 1e999",
    "!!float 1:30.5",
    "!!bool TRUE",
    "!!bool off",
    "!!timestamp 2027-01-01",
    "!!timestamp 2001-12-14t21:59:43.10-05:00",
    "!!binary aGVsbG8=",
    "!!null anything",
    "!!str 5",
    "!!omap [a: 1, b: 2]",
    "!!pairs [a: 1, a: 2]",
    "!!set {a, b}",
    "!!seq [1, 2]",
    "!!map {a: 1}",
]


@pytest.mark.parametrize("tagged", FILLING_TAGS, ids=FILLING_TAGS)
def test_a_text_that_fills_its_explicit_tag_is_not_refused(
    tmp_path: Path, tagged: str
) -> None:
    """A pin, not a red arm: it passes on the checker before #741 too. It holds that the
    base constructor alone decides whether a text fills its tag: the check calls it and
    refuses only when it raises. It kills a check that judges the text by a pattern of its
    own, which would refuse the sexagesimal, ``.nan``, the overflow and the text with
    spaces."""
    _touch_demo_tree(tmp_path)
    _write_raw_catalogue(tmp_path, RAW_METADATA + _raw_entry() + f"x: {tagged}\n")
    assert checker.problems(tmp_path) == []


def _location(where: str) -> str:
    """The location a problem line names: an entry's field, or the catalogue's metadata."""
    return "entries[0]" if where == "entry" else str(checker.CATALOGUE_RELPATH)


def _catalogue_with(where: str, old: str, new: str) -> str:
    """The demo catalogue with ``new`` in place of ``old``, in the entry or in the metadata."""
    if where == "entry":
        return RAW_METADATA + _rewritten(_raw_entry(), old, new)
    return _rewritten(RAW_METADATA, old, new) + _raw_entry()


#: A field the checker reads, under a tag that fills it. Each row: a name; whether the field
#: is in the entry or in the metadata; the line the catalogue gives the field; the line with
#: the tag; and the kind the typed refusal names. A tag that builds a string gives no
#: problem, ``!!null`` gives the missing-or-empty line, and ``!!binary`` builds bytes.
TYPED_FIELDS = [
    ("summary-int", "entry", "summary: One block.", "summary: !!int 5", "int"),
    ("summary-float", "entry", "summary: One block.", "summary: !!float 1.5", "float"),
    ("summary-bool", "entry", "summary: One block.", "summary: !!bool yes", "bool"),
    (
        "summary-timestamp",
        "entry",
        "summary: One block.",
        "summary: !!timestamp 2027-01-01",
        "date",
    ),
    (
        "summary-binary",
        "entry",
        "summary: One block.",
        "summary: !!binary aGVsbG8=",
        "bytes",
    ),
    ("summary-str", "entry", "summary: One block.", "summary: !!str x", None),
    ("summary-null", "entry", "summary: One block.", "summary: !!null x", "empty"),
    ("id-int", "entry", "id: demo", "id: !!int 5", "int"),
    (
        "next_review-timestamp",
        "metadata",
        "next_review: '2027-06-04'",
        "next_review: !!timestamp 2027-01-01",
        "date",
    ),
    ("owner-binary", "metadata", "owner: Stephen", "owner: !!binary aGVsbG8=", "bytes"),
]


@pytest.mark.parametrize(
    ("name", "where", "old", "new", "kind"),
    TYPED_FIELDS,
    ids=[row[0] for row in TYPED_FIELDS],
)
def test_a_typed_field_under_a_tag_that_fills_keeps_the_typed_refusal(
    tmp_path: Path, name: str, where: str, old: str, new: str, kind: str | None
) -> None:
    """A pin, not a red arm: it passes on the checker before #741 too. It holds that the
    check returns what the base constructor returns and not a value of its own: a field the
    checker reads arrives as the int, the float, the bool, the date or the bytes the tag
    builds, and the typed refusal of #733 names it as it does without the tag. It kills a
    check that returns a value of its own for a tagged scalar: its text, or its value
    written as a string."""
    _touch_demo_tree(tmp_path)
    _write_raw_catalogue(tmp_path, _catalogue_with(where, old, new))
    found = checker.problems(tmp_path)
    field = old.split(":", 1)[0]
    location = _location(where)
    if kind is None:
        assert found == [], found
    elif kind == "empty":
        assert found[:1] == [f"{location}: missing or empty '{field}'."], found
    else:
        assert found[:1] == [f"{location}: '{field}' must be a string, not {kind}."], found


#: A key under each standard tag whose text the base constructor accepts, as an unread key
#: of the document gives it.
FILLING_KEYS = [
    "!!int 5",
    "!!float 1.5",
    "!!bool yes",
    "!!timestamp 2027-01-01",
    "!!binary aGVsbG8=",
    "!!str alpha",
    "!!null x",
]


@pytest.mark.parametrize("tagged", FILLING_KEYS, ids=FILLING_KEYS)
def test_a_key_whose_text_fills_its_explicit_tag_is_not_refused(
    tmp_path: Path, tagged: str
) -> None:
    """A pin, not a red arm: it passes on the checker before #741 too. It holds that a key is
    refused for its text and never for carrying a tag: the scan builds each key through the
    same constructor as a value. It kills a check that refuses a key for carrying a tag, or
    for building anything but a string."""
    _touch_demo_tree(tmp_path)
    _write_raw_catalogue(tmp_path, RAW_METADATA + f"{tagged}: x\n" + _raw_entry())
    assert checker.problems(tmp_path) == []


def test_the_check_leaves_the_plain_loader_s_constructor_table_alone() -> None:
    """A pin, not a red arm: it passes on the checker before #741 too. It holds that the
    check is this checker's loader's alone. This module loads the checker when it is
    imported, so the registration has run by the time the arm does.

    ``yaml.SafeLoader`` still holds ``SafeConstructor``'s own table, the four tags in it are
    still ``SafeConstructor``'s own functions, and ``yaml.safe_load`` still raises what it
    raised for a text that cannot fill a tag. It kills a registration on ``SafeConstructor``
    or on ``SafeLoader``, which changes every other YAML read in the process."""
    own = yaml.constructor.SafeConstructor.yaml_constructors
    assert yaml.SafeLoader.yaml_constructors is own
    for tag, name in ((INT, "int"), (FLOAT, "float"), (BOOL, "bool"), (TIMESTAMP, "timestamp")):
        built = getattr(yaml.constructor.SafeConstructor, f"construct_yaml_{name}")
        assert own[tag] is built, tag
    with pytest.raises(ValueError):
        yaml.safe_load("x: !!int not-a-number")
    with pytest.raises(KeyError):
        yaml.safe_load("x: !!bool maybe")
    with pytest.raises(AttributeError):
        yaml.safe_load("x: !!timestamp not-a-date")
    with pytest.raises(IndexError):
        yaml.safe_load("x: !!int")


#: A text the loader already refuses, each as the unread field ``x:`` gives it. ``!!binary``
#: refuses its own text; a tag the safe loader does not know is refused by name; and a
#: sequence or a mapping under one of the four tags is refused for its kind. The last two are
#: tags the loader meets as keys and names no constructor for.
LOADER_S_OWN = [
    '!!binary "not base64!"',
    '!!binary "caf\u00e9"',
    "!!binary aGVsbG8",
    "!foo bar",
    "!!int [1]",
    "!!int {a: 1}",
    "!!bool [1]",
    "!!timestamp {a: 1}",
    "!!omap foo",
    "!!set foo",
    "!!pairs foo",
    "!!seq foo",
    "!!map foo",
    "!!python/object:os.system",
    "!!merge foo",
    "!!value foo",
]


@pytest.mark.parametrize("tagged", LOADER_S_OWN, ids=LOADER_S_OWN)
def test_a_refusal_the_loader_already_makes_keeps_its_own_line(
    tmp_path: Path, tagged: str
) -> None:
    """A pin, not a red arm: it passes on the checker before #741 too. It holds that a refusal
    the loader already makes keeps its own text: what ``load_entries`` returns is the line the
    plain loader raises on the same file. It kills a check that catches ``yaml.YAMLError``
    too, which would rewrite each of these lines, and one placed ahead of the constructor's
    own check of the node's kind."""
    path = _write_raw_catalogue(tmp_path, RAW_METADATA + _raw_entry() + f"x: {tagged}\n")
    with path.open("r", encoding="utf-8") as handle, pytest.raises(yaml.YAMLError) as plain:
        yaml.safe_load(handle)
    _entries, found = checker.load_entries(path)
    assert found == [f"{checker.CATALOGUE_RELPATH}: not valid YAML: {plain.value}"], found


@pytest.mark.parametrize(("load", "named"), LOAD_SITES, ids=["main", "load_entries"])
def test_a_repeated_key_is_named_before_a_tag_that_cannot_fill(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    load: Callable[[Path, pytest.CaptureFixture[str]], list[str]],
    named: str,
) -> None:
    """A pin, not a red arm: it passes on the checker before #741 too. It holds that the scan
    for a repeated key runs before any value is built: ``y`` is given twice, and a key on the
    next line carries ``!!bool maybe``. The repeat is the one line, and it names the line of
    each occurrence. It kills a check that refuses while composing, ahead of the scan."""
    text = RAW_METADATA + "y: 1\ny: 2\n!!bool maybe: z\n" + _raw_entry()
    _repeated_key_line(tmp_path, capsys, load, named, text, "'y'", ("y: 1", "y: 2"), None)




# --- Tracker benchweave#747: a path that resolves outside the repository root. They
# append after the #741 pins, for the same reason.



def _repo_and_outside(tmp_path: Path) -> tuple[Path, Path]:
    """A clean demo tree, and an empty directory outside it.

    The tree stands at ``tmp_path/repo`` and the directory at ``tmp_path/outside``,
    beside the root and not under it. A link that leaves the repository points into
    that directory, so an arm plants its whole input inside the test's own temporary
    directory and needs nothing from the host.
    """
    root, outside = tmp_path / "repo", tmp_path / "outside"
    _touch_demo_tree(root)
    outside.mkdir()
    return root, outside

def _symlink(target: Path | str, name: Path, directory: bool = False) -> None:
    """A symbolic link at ``name`` that points at ``target``.

    Skips the arm only where Windows withheld the privilege to make one, its error
    1314: a user without the privilege, and a process outside Developer Mode. Any
    other failure is the arm's own and is left to fail.
    """
    try:
        os.symlink(target, name, target_is_directory=directory)
    except OSError as exc:
        if getattr(exc, "winerror", None) == 1314:
            pytest.skip(f"this process may not create a symbolic link: {exc}")
        raise

def _record_probes(
    monkeypatch: pytest.MonkeyPatch, names: tuple[str, ...] = ("exists", "is_dir", "is_file")
) -> list[tuple[str, str]]:
    """``(method, path)`` for each call the checker makes of the ``Path`` methods in
    ``names`` after this returns.

    By default the three probes: ``Path.exists``, ``Path.is_dir`` and ``Path.is_file``.
    ``Path.resolve`` is not among them and is never recorded. To resolve a path is the
    first thing the checker must do with a listed one, and the probes are what it must
    not do with a path it refuses.
    """
    probes: list[tuple[str, str]] = []

    def spied(name: str, original: Callable[..., object]) -> Callable[..., object]:
        def probe(self: Path, *args: object, **kwargs: object) -> object:
            probes.append((name, str(self)))
            return original(self, *args, **kwargs)

        return probe

    for name in names:
        monkeypatch.setattr(Path, name, spied(name, getattr(Path, name)))
    return probes

# --- AC-1 of tracker benchweave#747: a listed path that resolves outside the repository
# root. Each arm here is a red arm at base.

@pytest.mark.parametrize("target", ["absolute", "relative"])
def test_a_listed_path_that_is_a_link_to_an_outside_file_is_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], target: str
) -> None:
    """A red arm: at base ``exists()`` followed the link, the file was there, and the run
    ended ``all present.`` Nothing in the text of ``src/demo/alias.py`` shows where it
    goes, so the refusal can come only from where the path resolves.

    ``relative`` is the shape no reader of the catalogue sees: the link's target climbs
    with ``..``, and the listed path does not. The arm proves its input by resolving the
    link to the file outside the root before the run.
    """
    root, outside = _repo_and_outside(tmp_path)
    file = outside / "demo.py"
    file.touch()
    pointed = file if target == "absolute" else os.path.relpath(file, root / "src/demo")
    _symlink(pointed, root / "src/demo/alias.py")
    assert (root / "src/demo/alias.py").resolve() == file.resolve()
    assert not file.resolve().is_relative_to(root.resolve())
    _write_catalogue(
        root, {"demo": _entry(code=["src/demo/demo.py", "src/demo/alias.py"])}, map_labels=["Demo"]
    )
    found = _refusals(root, capsys)
    assert found == [
        "path 'src/demo/alias.py' escapes the repository root: it resolves outside it."
    ]

def test_a_root_that_is_a_link_to_an_outside_directory_is_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """A red arm: at base the link answered True to ``exists()`` and to ``is_dir()``, and
    the run ended ``all present.``

    The refusal is the only line. A root refused here is not examined as a directory
    afterwards, so no ``is not a directory`` line follows it.
    """
    root, outside = _repo_and_outside(tmp_path)
    (outside / "demo").mkdir()
    _symlink(outside / "demo", root / "src/linked-out", directory=True)
    assert (root / "src/linked-out").resolve() == (outside / "demo").resolve()
    _write_catalogue(
        root, {"demo": _entry(roots=["src/demo/", "src/linked-out/"])}, map_labels=["Demo"]
    )
    found = _refusals(root, capsys)
    assert found == [
        "path 'src/linked-out/' escapes the repository root: it resolves outside it."
    ]

def test_a_listed_path_under_a_directory_linked_outside_is_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """A red arm: at base neither listed path was a link. The directory on the way was,
    and the run ended ``all present.`` A check that asks only whether the listed path
    itself is a link passes both.

    Each listed path is named, in the order the entry lists them, and the root is not
    examined as a directory afterwards.
    """
    root, outside = _repo_and_outside(tmp_path)
    (outside / "demo").mkdir()
    (outside / "demo" / "demo.py").touch()
    (root / "src/demo/demo.py").unlink()
    (root / "src/demo").rmdir()
    _symlink(outside / "demo", root / "src/demo", directory=True)
    assert (root / "src/demo").is_symlink()
    assert (root / "src/demo/demo.py").resolve() == (outside / "demo" / "demo.py").resolve()
    _write_catalogue(root, {"demo": _entry()}, map_labels=["Demo"])
    found = _refusals(root, capsys)
    assert found == [
        "path 'src/demo/' escapes the repository root: it resolves outside it.",
        "path 'src/demo/demo.py' escapes the repository root: it resolves outside it.",
    ]

def test_a_link_to_an_outside_target_that_does_not_exist_is_refused_as_escaping(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """A red arm: at base the line was the missing-path one. A link whose target is
    missing points somewhere, and this one points out of the root. The line names that,
    and not only that nothing was there.
    """
    root, outside = _repo_and_outside(tmp_path)
    _symlink(outside / "not-there.py", root / "src/demo/dangling.py")
    assert not (outside / "not-there.py").exists()
    assert not (root / "src/demo/dangling.py").resolve().is_relative_to(root.resolve())
    _write_catalogue(
        root,
        {"demo": _entry(code=["src/demo/demo.py", "src/demo/dangling.py"])},
        map_labels=["Demo"],
    )
    found = _refusals(root, capsys)
    assert found == [
        "path 'src/demo/dangling.py' escapes the repository root: it resolves outside it."
    ]

@pytest.mark.skipif(
    sys.platform == "win32",
    reason="a link name with a line break and a colon does not exist on Windows",
)
def test_a_path_that_resolves_outside_and_holds_a_line_break_cannot_start_a_workflow_command(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Holds the line ``path '{listed_path}' escapes the repository root: it resolves
    outside it.`` to the one-line rule at the print site. The path is a link to a file
    outside the root, and its name holds a line break and then a workflow command. A red
    arm: at base the link existed, so no line was printed at all.
    """
    root, outside = _repo_and_outside(tmp_path)
    file = outside / "demo.py"
    file.touch()
    listed = f"src/demo/alias\n{ANNOTATION}.py"
    _symlink(file, root / listed)
    assert (root / listed).resolve() == file.resolve()
    _write_catalogue(
        root, {"demo": _entry(code=["src/demo/demo.py", listed])}, map_labels=["Demo"]
    )
    found = _refusals(root, capsys)
    assert found == [
        "path 'src/demo/alias\\n" + ANNOTATION + ".py' escapes the repository root: "
        "it resolves outside it."
    ]

@pytest.mark.parametrize("kind", ["link", "absolute", "dotdot"])
def test_a_path_the_checker_refuses_is_never_probed_against_the_filesystem(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, kind: str
) -> None:
    """A red arm, by what it asserts and not by a line. At base the checker refused
    ``absolute`` and ``dotdot`` by their text and then asked ``is_dir()`` about them
    anyway: the directory check read every ``roots`` path, refused or not. For ``link``
    it refused nothing, and asked ``exists()`` and ``is_dir()``.

    The arm records each probe while the checker runs. No probe may resolve outside the
    root, and the refused path may not be probed at all. The paths that pass are probed,
    which shows that the record holds the checker's own calls.
    """
    root, outside = _repo_and_outside(tmp_path)
    (outside / "demo").mkdir()
    if kind == "link":
        _symlink(outside / "demo", root / "src/linked-out", directory=True)
        listed = "src/linked-out/"
        line = f"path '{listed}' escapes the repository root: it resolves outside it."
    else:
        if kind == "absolute":
            listed = str(outside / "demo")
        else:
            listed = os.path.relpath(outside / "demo", root)
            assert listed.startswith("..")
        line = f"path '{listed}' escapes the repository root."
    _write_catalogue(root, {"demo": _entry(roots=["src/demo/", listed])}, map_labels=["Demo"])
    resolved_root, refused = root.resolve(), (root / listed).resolve()
    assert not refused.is_relative_to(resolved_root)
    probes = _record_probes(monkeypatch)
    found = checker.problems(root)
    made = {(name, Path(path).resolve()) for name, path in probes}
    for name, path in made:
        if path.is_relative_to(tmp_path.resolve()):
            assert path.is_relative_to(resolved_root), f"{name}() was asked about {path}"
    assert not [probe for probe in made if probe[1] == refused], made
    assert ("exists", (root / "src/demo/demo.py").resolve()) in made, made
    assert found == [line]

def test_each_listed_path_is_probed_under_the_resolved_root_and_not_through_a_link_to_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A red arm: at base the probe was made on the path as listed, under the root as it
    was given. The root here is a link to the tree, so every probe went through the link.

    After the resolution each listed path is probed under the resolved root. The link
    that was resolved is not on the way to the probe, so a link replaced after its
    resolution is not what the probe reads. It kills a probe of the path as listed,
    which follows a link a second time.
    """
    root, _outside = _repo_and_outside(tmp_path)
    _write_catalogue(root, {"demo": _entry()}, map_labels=["Demo"])
    alias = tmp_path / "alias-to-the-root"
    _symlink(root, alias, directory=True)
    assert alias.is_symlink() and alias.resolve() == root.resolve()
    probes = _record_probes(monkeypatch)
    assert checker.problems(alias) == []
    listed = [path for name, path in probes if name in ("exists", "is_dir")]
    assert len(listed) == 5, probes
    assert not [path for path in listed if path.startswith(str(alias))], listed
    assert all(Path(path).is_relative_to(root.resolve()) for path in listed), listed



# --- The pins. Each passes on the checker before #747 too, and holds the resolution to
# the paths that leave the root: none is red evidence for the defect.

def test_a_link_whose_target_is_inside_the_repository_still_passes(tmp_path: Path) -> None:
    """A pin, not a red arm: it passes on the checker before #747 too. It holds that a
    path is judged by where it resolves and not by whether a link is on the way: a file
    through a relative link, a path under a linked directory, and that directory as a
    root. The link's target climbs with ``..`` and stays inside. It kills a check that
    refuses every symbolic link, and one that reads ``..`` in a link's target as an
    escape.
    """
    root, _outside = _repo_and_outside(tmp_path)
    _symlink("../adr/0001-demo.md", root / "docs/internal/alias.md")
    _symlink("demo", root / "src/linked", directory=True)
    assert (root / "docs/internal/alias.md").resolve() == (
        root / "docs/adr/0001-demo.md"
    ).resolve()
    _write_catalogue(
        root,
        {
            "demo": _entry(
                roots=["src/demo/", "src/linked/"],
                code=["src/demo/demo.py", "src/linked/demo.py"],
                docs=["docs/internal/invariants.md", "docs/internal/alias.md"],
            )
        },
        map_labels=["Demo"],
    )
    assert checker.problems(root) == []
    assert checker.main(["--root", str(root)]) == 0

def test_a_dangling_link_whose_target_is_inside_the_repository_is_missing_not_escaping(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """A pin, not a red arm: it passes on the checker before #747 too. It holds that the
    line for a link is decided by where the link points. This one points inside the
    root, at a file that is not there, and it is named as missing. It kills a check that
    names every dangling link as escaping.
    """
    root, _outside = _repo_and_outside(tmp_path)
    _symlink("not-there.md", root / "docs/internal/alias.md")
    assert (root / "docs/internal/alias.md").resolve() == (
        root / "docs/internal/not-there.md"
    ).resolve()
    _write_catalogue(
        root,
        {"demo": _entry(docs=["docs/internal/invariants.md", "docs/internal/alias.md"])},
        map_labels=["Demo"],
    )
    found = _refusals(root, capsys)
    assert found == ["missing path 'docs/internal/alias.md' (listed by `demo`)."]

def test_a_root_reached_through_a_link_is_still_its_own_root(tmp_path: Path) -> None:
    """A pin, not a red arm: it passes on the checker before #747 too. The root is given
    as a link to the tree, so the root as given and the root as resolved are two
    spellings of one directory. Every listed path resolves to the second. It kills a
    comparison of a resolved path against the root as it was given, which on such a root
    refuses every listed path.
    """
    root, _outside = _repo_and_outside(tmp_path)
    _write_catalogue(root, {"demo": _entry()}, map_labels=["Demo"])
    alias = tmp_path / "alias-to-the-root"
    _symlink(root, alias, directory=True)
    assert alias.is_symlink() and alias.resolve() == root.resolve()
    assert checker.problems(alias) == []
    assert checker.main(["--root", str(alias)]) == 0

@pytest.mark.parametrize(
    ("field", "lines"),
    [
        ("code", ["missing path 'a\\x00b' (listed by `demo`)."]),
        (
            "roots",
            [
                "missing path 'a\\x00b' (listed by `demo`).",
                "root 'a\\x00b' is not a directory (listed by `demo`).",
            ],
        ),
    ],
)
def test_a_listed_path_holding_a_nul_is_still_reported_as_missing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], field: str, lines: list[str]
) -> None:
    """A pin, not a red arm: it passes on the checker before #747 too, and it holds the
    lines to what they were. ``exists()`` answers False for the path and ``is_dir()``
    answers False too, so under ``roots`` two lines name it.

    ``Path.resolve()`` raises ``ValueError`` for the same path, which is not an
    ``OSError``. The arm is red against a resolution that lets the exception leave the
    checker, and against one that reports the path by another line.
    """
    root, _outside = _repo_and_outside(tmp_path)
    record = _entry()
    record[field] = [*record[field], "a\x00b"]
    _write_catalogue(root, {"demo": record}, map_labels=["Demo"])
    found = _refusals(root, capsys)
    assert found == lines

def test_a_symlink_loop_is_refused_by_name(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """A pin, not a red arm: it passes on the checker before #747 too. A link that points
    at itself is refused by one named line, and the run does not end as a traceback
    before it or after it. The line is not held to one of the two: resolution and the
    probe answer for a loop as each answers.
    """
    root, _outside = _repo_and_outside(tmp_path)
    _symlink("loop.py", root / "src/demo/loop.py")
    _write_catalogue(
        root, {"demo": _entry(code=["src/demo/demo.py", "src/demo/loop.py"])}, map_labels=["Demo"]
    )
    found = _refusals(root, capsys)
    assert len(found) == 1, found
    assert found[0].startswith(
        ("missing path 'src/demo/loop.py'", "cannot examine path 'src/demo/loop.py'")
    ), found[0]

def test_a_root_holding_a_nul_is_refused_by_name() -> None:
    """A pin, not a red arm: it passes on the checker before #747 too. Such a root
    reaches ``check`` from a caller and not from the command line. At base the probe for
    the catalogue file answered False and the line said the file was missing.
    ``Path.resolve()`` raises ``ValueError`` for the root, so the arm holds the run to
    one named line and is red against a resolution that lets the exception leave.
    """
    found = checker.problems(Path("a\x00b"))
    assert len(found) == 1, found
    assert found[0].startswith(f"cannot read {checker.CATALOGUE_RELPATH}: "), found[0]

# --- AC-2 of #747: a path that leaves a root on Windows. The arms follow the constants
# they read; the two pins close the group.

#: A listed path that leaves a root on Windows. Before it: nothing, on any host. Each way
#: a drive path can be written; the drive-relative ``C:x``, which has no separator after
#: the colon and is relative to the current directory of that drive; a UNC path; a
#: device path; a path rooted with one backslash and no drive; and a ``..`` written with
#: backslashes, at the start and after a directory.
LEAVES_ROOT_ON_WINDOWS = [
    "C:\\Windows\\win.ini",
    "C:/Windows/win.ini",
    "c:/Windows/win.ini",
    "C:Windows\\win.ini",
    "\\\\server\\share\\file",
    "\\\\?\\C:\\Windows\\win.ini",
    "\\Windows\\win.ini",
    "..\\Windows\\win.ini",
    "src\\..\\..\\Windows\\win.ini",
]

LEAVES_ROOT_ON_WINDOWS_IDS = [
    "drive-backslash",
    "drive-forward-slash",
    "drive-lower-case",
    "drive-relative",
    "unc",
    "device",
    "rooted-backslash",
    "dotdot-backslash",
    "dotdot-backslash-after-a-directory",
]

@pytest.mark.parametrize("listed", LEAVES_ROOT_ON_WINDOWS, ids=LEAVES_ROOT_ON_WINDOWS_IDS)
def test_a_path_that_leaves_a_root_on_windows_is_refused_as_escaping_on_every_platform(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], listed: str
) -> None:
    """A red arm. At base the guard read the path as POSIX, under which none of these
    leaves a root. On a POSIX host the checker then looked for a file of that name under
    the root and reported the path as missing. On Windows ``root / listed`` is outside
    the root, and the checker examined it on the host. On both, no line said that the
    path leaves the root.

    The arm plants nothing, so it asks the same on every host: the line is the
    escaping one, and it is the only one. The guard reads a path under the rules of
    both platforms, and ``dotdot-backslash`` holds the rule to that: ``os.path.relpath``
    writes ``..`` between backslashes on Windows, and a rule that reads ``..`` only as a
    POSIX component lets that path reach the filesystem.
    """
    root, _outside = _repo_and_outside(tmp_path)
    _write_catalogue(root, {"demo": _entry(code=["src/demo/demo.py", listed])}, map_labels=["Demo"])
    found = _refusals(root, capsys)
    assert found == [f"path '{listed}' escapes the repository root."]

@pytest.mark.skipif(
    sys.platform == "win32",
    reason="a file name with a colon and backslashes does not exist on Windows",
)
@pytest.mark.parametrize("listed", ["C:\\Windows\\win.ini", "\\\\server\\share\\file"], ids=[
    "drive",
    "unc",
])
def test_a_windows_absolute_path_is_refused_where_it_names_a_file_in_the_tree(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], listed: str
) -> None:
    """A red arm, and the one that shows the defect on a POSIX host. The name is an
    ordinary file name there, so the tree can hold a file of that name. At base the
    checker found it and the run ended ``all present.``: a catalogue could carry a path
    that leaves the root on Windows, and the job that reads the catalogue runs on POSIX.

    The same path means a file outside the root on Windows, where the name cannot be a
    file. There the arm above this one holds it.
    """
    root, _outside = _repo_and_outside(tmp_path)
    _touch(root, listed)
    assert (root / listed).is_file()
    _write_catalogue(root, {"demo": _entry(code=["src/demo/demo.py", listed])}, map_labels=["Demo"])
    found = _refusals(root, capsys)
    assert found == [f"path '{listed}' escapes the repository root."]

def test_a_relative_path_written_with_backslashes_is_not_refused_by_its_text(
    tmp_path: Path,
) -> None:
    """A pin, not a red arm: it passes on the checker before #747 too. The rule reads a
    path under the rules of both platforms, and a backslash between two names leaves no
    root under either. So the path is not refused as escaping.

    What it is then depends on the host. On Windows it is ``src/demo.py``, which the tree
    holds. On POSIX it is a file name of one piece, which the tree does not hold. It kills
    a rule that refuses a path for holding a backslash.
    """
    root, _outside = _repo_and_outside(tmp_path)
    _write_catalogue(
        root, {"demo": _entry(code=["src/demo/demo.py", "src\\demo.py"])}, map_labels=["Demo"]
    )
    found = checker.problems(root)
    assert found in ([], ["missing path 'src\\demo.py' (listed by `demo`)."]), found

def test_a_unc_path_written_with_forward_slashes_was_already_absolute(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """A pin, not a red arm: it passes on the checker before #747 too. A UNC path written
    with forward slashes starts with a slash, so the rule for a POSIX-absolute path
    already refused it, with the same line. So the arms for the Windows rules are in
    backslashes: those are the spellings that reached the filesystem at base.
    """
    root, _outside = _repo_and_outside(tmp_path)
    _write_catalogue(
        root,
        {"demo": _entry(code=["src/demo/demo.py", "//server/share/file"])},
        map_labels=["Demo"],
    )
    found = _refusals(root, capsys)
    assert found == ["path '//server/share/file' escapes the repository root."]

# --- AC-3 of #747: the catalogue file. The issue's third case is the symbolic-link
# catalogue; the last arm holds the fix to the two sentences the issue states.

#: A catalogue that loads, and whose one entry lacks every field but its id. Read, it
#: gives a problem line for each field it lacks. So a run that prints one of them
#: read the file it sits in.
AN_OUTSIDE_CATALOGUE = "entries:\n  - id: demo\n"

@pytest.mark.parametrize("linked", ["file", "parent-directory"])
def test_a_catalogue_that_resolves_outside_the_repository_is_refused_unread(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], linked: str
) -> None:
    """A red arm: at base ``is_file()`` followed the link, the loader opened the target,
    and the run printed the target's own problems. The catalogue put outside the root
    loads and lacks its fields, so every line but the refusal shows that the target was
    read.

    ``parent-directory`` is the shape where the catalogue file itself is no link: the
    directory above it is. The arm writes the catalogue through the link, which is what
    a contribution that adds the link does.
    """
    root, outside = _repo_and_outside(tmp_path)
    path = root / "docs" / "internal" / "primitives-catalogue.yaml"
    if linked == "file":
        target = outside / "catalogue.yaml"
        _write_raw_catalogue(root, AN_OUTSIDE_CATALOGUE, ["Demo"]).rename(target)
        _symlink(target, path)
    else:
        (root / "docs" / "internal").rename(outside / "internal")
        _symlink(outside / "internal", root / "docs" / "internal", directory=True)
        target = _write_raw_catalogue(root, AN_OUTSIDE_CATALOGUE, ["Demo"])
    assert path.resolve() == target.resolve()
    assert not target.resolve().is_relative_to(root.resolve())
    assert target.read_text(encoding="utf-8") == AN_OUTSIDE_CATALOGUE
    assert yaml.safe_load(AN_OUTSIDE_CATALOGUE) == {"entries": [{"id": "demo"}]}
    found = _refusals(root, capsys)
    assert found == [
        f"cannot read {checker.CATALOGUE_RELPATH}: it resolves outside the repository root."
    ]

def test_a_catalogue_that_is_a_link_to_a_file_inside_the_repository_is_still_read(
    tmp_path: Path,
) -> None:
    """A pin, not a red arm: it passes on the checker before #747 too. It holds the
    catalogue to the same rule as a listed path, which is where the file resolves. It
    kills a check that refuses the catalogue file for being a link.
    """
    root, _outside = _repo_and_outside(tmp_path)
    path = _write_catalogue(root, {"demo": _entry()}, map_labels=["Demo"])
    moved = path.parent.parent / "primitives.yaml"
    path.rename(moved)
    _symlink("../primitives.yaml", path)
    assert path.is_symlink() and path.resolve() == moved.resolve()
    assert checker.problems(root) == []
    assert checker.main(["--root", str(root)]) == 0

@pytest.mark.skipif(sys.platform == "win32", reason="os.mkfifo does not exist on Windows")
@pytest.mark.parametrize(
    "where",
    [
        "listed-link-outside",
        "catalogue-link-outside",
        "map-link-outside",
        "listed-inside",
    ],
)
def test_the_checker_opens_no_file_for_content_even_where_a_link_resolves(
    tmp_path: Path, where: str
) -> None:
    """Holds two sentences the issue of #747 states, which the fix has to leave true: the
    checker reads no listed file, and it prints no content. After #747 no catalogue
    target is read either, and no target of the Architecture map.

    A FIFO with no writer blocks a process that opens it for reading, and never lets it
    go. One is put everywhere the checker could read from: at the target of a listed link
    that leaves the root, at the target of the catalogue, at the target of the map, and on
    a listed path of its own. The real command runs in a process of its own and under a
    time limit, so a checker that opened one fails the arm instead of hanging the suite.
    It kills a check that reads a listed file, and one that reads the catalogue or the
    map before it resolves that file's path.

    ``listed-inside`` is a pin: the command passes it at base and here. The other three
    are red arms for their lines. The command returns from the first two at base too.
    From ``map-link-outside`` it does not: at base the map is read.
    """
    root, outside = _repo_and_outside(tmp_path)
    fifo = outside / "pipe"
    os.mkfifo(fifo)
    if where == "listed-link-outside":
        _symlink(fifo, root / "src/demo/pipe-link")
        _write_catalogue(
            root,
            {"demo": _entry(code=["src/demo/demo.py", "src/demo/pipe-link"])},
            map_labels=["Demo"],
        )
        code = 1
        lines = ["path 'src/demo/pipe-link' escapes the repository root: it resolves outside it."]
    elif where == "catalogue-link-outside":
        path = _write_catalogue(root, {"demo": _entry()}, map_labels=["Demo"])
        path.unlink()
        _symlink(fifo, path)
        code = 1
        lines = [
            f"cannot read {checker.CATALOGUE_RELPATH}: it resolves outside the repository root."
        ]
    elif where == "map-link-outside":
        _write_catalogue(root, {"demo": _entry()}, map_labels=["Demo"])
        (root / "CLAUDE.md").unlink()
        _symlink(fifo, root / "CLAUDE.md")
        code = 1
        lines = ["cannot read CLAUDE.md: it resolves outside the repository root."]
    else:
        os.mkfifo(root / "src/demo/inside-pipe")
        _write_catalogue(
            root,
            {"demo": _entry(code=["src/demo/demo.py", "src/demo/inside-pipe"])},
            map_labels=["Demo"],
        )
        code = 0
        lines = []
    run = subprocess.run(
        [sys.executable, str(SCRIPT), "--root", str(root)],
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert run.returncode == code, run.stderr
    assert [line.removeprefix(PREFIX) for line in run.stderr.splitlines()] == lines
    if code == 1:
        assert run.stdout == "", run.stdout
    else:
        assert run.stdout.endswith(" paths, all present.\n"), run.stdout



# --- The scope extension of #747: the Architecture map. The issue does not name it.
# Its two cases are the fifth and sixth of AC-3 in the pull request, and they are
# labelled there as the extension.

def test_each_file_the_checker_reads_is_opened_under_the_resolved_root_and_not_through_a_link_to_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A red arm: at base the catalogue was opened, and the Architecture map read, through
    the root as it was given. The root here is a link to the tree, so both reads went
    through the link.

    The checker reads two files, the catalogue and the map, and no more. After the
    resolution each is read under the resolved root. The link that was resolved is not
    on the way to the read, so a link replaced after its resolution is not what the
    checker reads. It kills a read of either file through the path as given.
    """
    root, _outside = _repo_and_outside(tmp_path)
    _write_catalogue(root, {"demo": _entry()}, map_labels=["Demo"])
    alias = tmp_path / "alias-to-the-root"
    _symlink(root, alias, directory=True)
    assert alias.is_symlink() and alias.resolve() == root.resolve()
    reads = _record_probes(monkeypatch, ("open", "read_text"))
    assert checker.problems(alias) == []
    opened = {path for _name, path in reads}
    assert opened == {
        str(root.resolve() / checker.CATALOGUE_RELPATH),
        str(root.resolve() / checker.MAP_RELPATH),
    }, reads
    assert not [path for path in opened if path.startswith(str(alias))], opened

def test_a_map_that_is_a_link_to_an_outside_file_is_refused_unread(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """A red arm, and one beyond the cases the issue names. The map was read through the
    path as it was given, so at base the subsystems of a file outside the repository
    reached the inventory lines. The catalogue is a trust surface because an entry can
    point an agent outside the checkout, and the map has the same property.

    The map put outside the root names one subsystem the catalogue has no entry for, so
    each line but the refusal shows that the file was read.
    """
    root, outside = _repo_and_outside(tmp_path)
    _write_catalogue(root, {"demo": _entry()}, map_labels=["Demo"])
    (root / "CLAUDE.md").unlink()
    _write_map(outside, ["FromOutsideMap"])
    _symlink(outside / "CLAUDE.md", root / "CLAUDE.md")
    assert (root / "CLAUDE.md").resolve() == (outside / "CLAUDE.md").resolve()
    assert not (outside / "CLAUDE.md").resolve().is_relative_to(root.resolve())
    found = _refusals(root, capsys)
    assert found == ["cannot read CLAUDE.md: it resolves outside the repository root."]

def test_a_map_that_is_a_link_to_a_file_inside_the_repository_is_still_read(
    tmp_path: Path,
) -> None:
    """A pin, not a red arm: it passes on the checker before #747 too. It holds the map to
    the same rule as a listed path, which is where the file resolves. The map the link
    points at names a subsystem the catalogue has no entry for, so the inventory lines
    show that the file was read. It kills a check that refuses the map for being a link.
    """
    root, _outside = _repo_and_outside(tmp_path)
    _write_catalogue(root, {"demo": _entry()}, map_labels=["Other"])
    (root / "CLAUDE.md").rename(root / "map.md")
    _symlink("map.md", root / "CLAUDE.md")
    assert (root / "CLAUDE.md").is_symlink()
    assert (root / "CLAUDE.md").resolve() == (root / "map.md").resolve()
    found = checker.problems(root)
    assert found == [
        "CLAUDE.md names subsystem 'other' with no catalogue entry.",
        "catalogue entry 'demo' has no CLAUDE.md Architecture map row.",
    ]

