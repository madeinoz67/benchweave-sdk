"""BP-0153 rule 8 — the pull request template is enforced, not trusted.

``scripts/check_pr_template.py`` is the mechanism. It reads a pull-request
body and reports every required section that is missing, empty, or not filled
in the shape the template asks for. ``.github/workflows/pr-template.yml`` runs
it on each pull request, so a change cannot open with a body that says nothing.

Three arms sit here:

* the checker's own rules, one body per rule;
* the shipped template, which MUST be rejected while unfilled — a checker that
  accepts the template as it ships enforces nothing;
* a drift pin: every section heading the template ships is a heading the
  checker requires, so editing one without the other reddens here.

What it does not catch, stated so the claim does not outrun it: the quality of
what an author types (``fixed it`` passes Intent), and the reviewer check,
which is the reviewer's section and deliberately outside the author gate. The
workflow file itself is not parsed here; a broken workflow shows as a missing
status on the pull request, not as a red test.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "scripts" / "check_pr_template.py"
TEMPLATE = REPO / ".github" / "PULL_REQUEST_TEMPLATE.md"


def _load_checker() -> ModuleType:
    spec = importlib.util.spec_from_file_location("check_pr_template", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


checker = _load_checker()

VALID = """\
## Intent

Make the pull request template a rubric the change is graded against.

## Door

- [x] **Two-way** — cheap to reverse: code, tests, docs, internal refactors.
- [ ] **One-way** — expensive or impossible to reverse.

  - Cannot be undone:
  - Cost to reverse:
  - If this is wrong:

## What the change does

Rewrites the template and adds the CI check that reads it.

## System recap

| Building block | Grade (composes / extends / adds) | Why |
|---|---|---|
| CLI | extends | adds a flag to an existing command |

## Cleanup

- [x] Nothing left over.
- [ ] Something to remove later — what, and the issue that tracks it:
- [ ] Removed in this change — what was deleted:

## Verification

| Command | Result |
|---|---|
| `uv run pytest -q` | 1234 passed |

## Issue link

Fixes #700

## Deferrals

- [x] No deferrals.
- [ ] Deferrals, each with its issue:

## Reviewer check

- [x] The change matches its Intent and Door classification.
"""


def _problems(body: str) -> list[str]:
    return checker.problems(body)


def test_a_filled_body_passes() -> None:
    assert _problems(VALID) == []


def test_a_missing_section_is_named() -> None:
    body = VALID.replace("## Issue link", "## Link")
    assert any("Issue link" in problem for problem in _problems(body))


def test_an_empty_section_is_named() -> None:
    body = VALID.replace(
        "Make the pull request template a rubric the change is graded against.",
        "",
    )
    assert any("Intent" in problem for problem in _problems(body))


def test_a_comment_only_section_is_empty() -> None:
    body = VALID.replace(
        "Make the pull request template a rubric the change is graded against.",
        "<!-- guidance only -->",
    )
    assert any("Intent" in problem for problem in _problems(body))


def test_door_requires_exactly_one_choice() -> None:
    none_ticked = VALID.replace("- [x] **Two-way**", "- [ ] **Two-way**")
    assert any("Door" in problem for problem in _problems(none_ticked))

    both_ticked = VALID.replace("- [ ] **One-way**", "- [x] **One-way**")
    assert any("Door" in problem for problem in _problems(both_ticked))


def test_one_way_door_requires_the_three_consequences() -> None:
    body = (
        VALID.replace("- [x] **Two-way**", "- [ ] **Two-way**")
        .replace("- [ ] **One-way**", "- [x] **One-way**")
        .replace(
            "  - Cannot be undone:\n  - Cost to reverse:\n  - If this is wrong:\n",
            "  - Cannot be undone:\n"
            "  - Cost to reverse: a week of work\n"
            "  - If this is wrong: restore the backup\n",
        )
    )
    problems = _problems(body)
    assert any("Cannot be undone" in problem for problem in problems)
    assert not any("Cost to reverse" in problem for problem in problems)


def test_one_way_door_with_all_fields_passes() -> None:
    body = (
        VALID.replace("- [x] **Two-way**", "- [ ] **Two-way**")
        .replace("- [ ] **One-way**", "- [x] **One-way**")
        .replace("  - Cannot be undone:", "  - Cannot be undone: deletes the only copy")
        .replace("  - Cost to reverse:", "  - Cost to reverse: a day of restore work")
        .replace("  - If this is wrong:", "  - If this is wrong: restore the backup")
    )
    assert _problems(body) == []


def test_cleanup_requires_exactly_one_choice() -> None:
    body = VALID.replace("- [x] Nothing left over.", "")
    assert any("Cleanup" in problem for problem in _problems(body))

    body = VALID.replace(
        "- [x] Nothing left over.",
        "- [x] Nothing left over.\n- [x] Removed in this change — leftover.",
    )
    assert any("Cleanup" in problem for problem in _problems(body))


def test_remove_later_requires_a_tracking_issue() -> None:
    body = VALID.replace("- [x] Nothing left over.", "- [ ] Nothing left over.").replace(
        "- [ ] Something to remove later — what, and the issue that tracks it:",
        "- [x] Something to remove later — what, and the issue that tracks it: the old shim",
    )
    assert any("Cleanup" in problem for problem in _problems(body))


def test_system_recap_requires_a_graded_row() -> None:
    body = VALID.replace(
        "| CLI | extends | adds a flag to an existing command |",
        "|  |  |  |",
    )
    assert any("System recap" in problem for problem in _problems(body))

    body = VALID.replace(
        "| CLI | extends | adds a flag to an existing command |",
        "| CLI | touches | adds a flag |",
    )
    assert any("composes, extends or adds" in problem for problem in _problems(body))


def test_verification_requires_a_recorded_result() -> None:
    body = VALID.replace("| `uv run pytest -q` | 1234 passed |", "| `uv run pytest -q` |  |")
    assert any("Verification" in problem for problem in _problems(body))

    body = VALID.replace("| `uv run pytest -q` | 1234 passed |", "")
    assert any("Verification" in problem for problem in _problems(body))


def test_issue_link_requires_a_reference() -> None:
    body = VALID.replace("Fixes #700", "Fixes the thing")
    assert any("Issue link" in problem for problem in _problems(body))


def test_deferrals_require_exactly_one_choice() -> None:
    body = VALID.replace("- [x] No deferrals.", "- [ ] No deferrals.")
    assert any("Deferrals" in problem for problem in _problems(body))


def test_deferrals_that_remain_require_an_issue() -> None:
    body = VALID.replace("- [x] No deferrals.", "- [ ] No deferrals.").replace(
        "- [ ] Deferrals, each with its issue:",
        "- [x] Deferrals, each with its issue: the follow-up",
    )
    assert any("Deferrals" in problem for problem in _problems(body))


def test_the_shipped_template_is_rejected_while_unfilled() -> None:
    problems = _problems(TEMPLATE.read_text(encoding="utf-8"))
    assert problems, "the unfilled template must not pass its own gate"


def test_template_and_checker_agree_on_sections() -> None:
    template_body = checker.split_sections(TEMPLATE.read_text(encoding="utf-8"))
    missing = [name for name in checker.REQUIRED_SECTIONS if name not in template_body]
    assert missing == [], f"the checker requires sections the template does not ship: {missing}"
