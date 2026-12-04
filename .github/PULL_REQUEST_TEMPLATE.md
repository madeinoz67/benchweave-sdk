<!--
This template is the rubric this change is reviewed against, not a form.
Fill every section. An empty required section means the change is not ready for review.
-->

## Intent

<!-- Required. One or two sentences: what is this change for?
     Put the purpose before any description of what it does. -->

## Door

<!-- Required. Pick one. A change you propose on your own gets the same classification. -->

- [ ] **Two-way** — cheap to reverse: code, tests, docs, internal refactors.
- [ ] **One-way** — expensive or impossible to reverse. Name the irreversibility, the
      cost of reversing it, and what happens if it is wrong. Examples: a published
      contract or schema, a vendored standards sync, a PyPI release or version bump,
      a scaffold-output shape change (SRF-1), a wheel-contents change.

  - Cannot be undone:
  - Cost to reverse:
  - If this is wrong:

## What the change does

<!-- Required. The mechanism a reviewer needs after Intent, in a few sentences.
     Link the issue(s) this change serves. -->

## System recap

<!-- Required. Name each building block this change touches and grade it as
     composes, extends or adds. The blocks are listed in the primitives catalogue
     (docs/internal/primitives-catalogue.yaml), with the rules they answer to in
     docs/internal/invariants.md. -->

| Building block | Grade (composes / extends / adds) | Why |
|---|---|---|
|  |  |  |

## Cleanup

<!-- Required. Pick one. -->

- [ ] Nothing left over.
- [ ] Something to remove later — what, and the issue that tracks it:
- [ ] Removed in this change — what was deleted:

## Verification

<!-- Required. Record each command you ran and its actual result. Never write "tests pass".
     Delete any row you did not run; a row you keep records its result. -->

| Command | Result |
|---|---|
| `uv run pytest -q` |  |
| `uv run ruff check .` |  |
| `uv run mypy src` |  |
| `uv run benchweave-sdk sync-standards --check` |  |
| `uv run benchweave-sdk --version` |  |
| `uv lock --check` |  |
| `uv build` |  |

<!-- Bug fix: the proving test failed without the fix and passed with it. Record both runs.
     Cross-repo property: also run the main-repository gate that covers it.
     Version bump: walk docs/internal/release-review-matrix.md and record the result here. -->

## Issue link

<!-- Required. This PR references a tracker issue at open time. There is one issue
     stream: madeinoz67/benchweave. No SDK-side issue exists by design.
     Use `Fixes #N` or `Refs #N`. -->

## Deferrals

<!-- Every deferral names an open issue. An orphan deferral blocks merge (main #69). -->

- [ ] No deferrals.
- [ ] Deferrals, each with its issue:

## Reviewer check

<!-- For reviewers. Check the change against docs/internal/invariants.md, the
     principles in CLAUDE.md § 2, and docs/internal/review-rubric.md.
     When a principle is machine-checkable, add the lint or test in this change
     rather than leaving a review comment. -->
- [ ] The change matches its Intent and Door classification.
- [ ] Every principle it could break is covered by a check, or the gap is named.
