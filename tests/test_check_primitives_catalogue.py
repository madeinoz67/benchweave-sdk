"""BP-0152 rule 6 — the primitives catalogue is checked, not trusted.

``scripts/check_primitives_catalogue.py`` is the mechanism: it reads
``docs/internal/primitives-catalogue.md`` and reports every path an entry lists
that is missing from the tree, naming the path. ``.github/workflows/ci.yml``
runs it as the ``primitives-catalogue`` job, so a rename or a delete of a listed
path reddens the pull request.

Arms:

* the parse of the shipped catalogue — six entries, four fields each, one entry
  per Architecture map block (AC-3);
* the parse mechanics — a path is read only from an entry's code-roots and
  decision-records columns, never from its summary;
* the shipped catalogue passes the check (AC-1);
* a renamed or deleted listed path is reported BY NAME and the run exits 1
  (AC-2);
* a listed path that escapes the repository root is refused, so the
  existence assertion stays relative to the root;
* the pull request template and both agent instruction files link the catalogue
  (AC-4, BP-0152 rule 5);
* the catalogue states its owner and review interval (AC-5).

What it does not catch, stated so the claim does not outrun it: whether an entry
still describes the code it points at, and whether a listed decision record is
still the current one — ``.claude/deep-review/`` carries no supersession marker,
so the check proves each listed record's path exists and nothing more. The
workflow file itself is not parsed here; a broken workflow shows as a missing
status on the pull request, not as a red test.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType

import pytest

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "scripts" / "check_primitives_catalogue.py"
CATALOGUE = REPO / "docs" / "internal" / "primitives-catalogue.md"

#: The blocks the Architecture map lists, in map order (CLAUDE.md § Architecture map).
BLOCKS = ("cli", "scaffold", "conformance", "standards-sync", "preview", "packaging")


def _load_checker() -> ModuleType:
    spec = importlib.util.spec_from_file_location("check_primitives_catalogue", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


checker = _load_checker()


def _mirror_catalogue_tree(root: Path) -> list[str]:
    """Mirror the shipped catalogue and every path it lists under ``root``.

    Returns the listed paths that are files in the real tree — the victims a
    test renames or deletes to prove the check names them. Directory paths are
    created as directories, so the mirror is the same shape the check walks.
    """
    relpath = CATALOGUE.relative_to(REPO)
    (root / relpath).parent.mkdir(parents=True, exist_ok=True)
    (root / relpath).write_text(CATALOGUE.read_text(encoding="utf-8"), encoding="utf-8")
    entries = checker.parse_catalogue(CATALOGUE.read_text(encoding="utf-8"))
    files: list[str] = []
    for entry in entries:
        for rel in (*entry.code_roots, *entry.decision_records):
            target = root / rel
            if (REPO / rel).is_dir():
                target.mkdir(parents=True, exist_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.touch()
                if rel not in files:
                    files.append(rel)
    return files


def test_the_shipped_catalogue_is_one_entry_per_block_with_four_fields() -> None:
    entries = checker.parse_catalogue(CATALOGUE.read_text(encoding="utf-8"))
    assert tuple(entry.identifier for entry in entries) == BLOCKS
    for entry in entries:
        assert entry.summary.strip(), entry.identifier
        assert entry.code_roots, entry.identifier
        assert entry.decision_records, entry.identifier


def test_paths_come_only_from_the_list_columns() -> None:
    text = (
        "| Identifier | Summary | Code roots | Decision records |\n"
        "|---|---|---|---|\n"
        "| `demo` | runs `check` and names `src/not_a_path.py` "
        "| `src/demo.py` | `docs/internal/invariants.md` |\n"
    )
    entries = checker.parse_catalogue(text)
    assert entries == (
        checker.Entry(
            identifier="demo",
            summary="runs `check` and names `src/not_a_path.py`",
            code_roots=("src/demo.py",),
            decision_records=("docs/internal/invariants.md",),
        ),
    )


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
    catalogue = tmp_path / "docs" / "internal" / "primitives-catalogue.md"
    catalogue.parent.mkdir(parents=True, exist_ok=True)
    catalogue.write_text("# The primitives catalogue\n\nno table here\n", encoding="utf-8")
    found = checker.problems(tmp_path)
    assert found and "no entries" in found[0]


def test_a_listed_path_that_escapes_the_root_is_refused(tmp_path: Path) -> None:
    catalogue = tmp_path / "docs" / "internal" / "primitives-catalogue.md"
    catalogue.parent.mkdir(parents=True, exist_ok=True)
    catalogue.write_text(
        "| Identifier | Summary | Code roots | Decision records |\n"
        "|---|---|---|---|\n"
        "| `demo` | one block | `/etc/passwd`, `../up.py` | `docs/internal/invariants.md` |\n",
        encoding="utf-8",
    )
    found = checker.problems(tmp_path)
    assert any("escapes" in problem and "/etc/passwd" in problem for problem in found)
    assert any("escapes" in problem and "../up.py" in problem for problem in found)


def test_the_catalogue_states_its_owner_and_review_interval() -> None:
    text = CATALOGUE.read_text(encoding="utf-8")
    assert "Owner: Stephen" in text
    assert "every six months" in text
    assert "2027-06-04" in text


def test_the_pull_request_template_links_the_catalogue() -> None:
    text = (REPO / ".github" / "PULL_REQUEST_TEMPLATE.md").read_text(encoding="utf-8")
    assert "docs/internal/primitives-catalogue.md" in text


def test_the_agent_instruction_files_link_the_catalogue() -> None:
    for name in ("CLAUDE.md", "AGENTS.md"):
        text = (REPO / name).read_text(encoding="utf-8")
        assert "docs/internal/primitives-catalogue.md" in text, name
