# The primitives catalogue

Owner: Stephen · Review: every six months, next review 2027-06-04

One short map of this repository's building blocks, kept so an agent reuses what
exists instead of adding a second primitive that does the same job (BP-0152
rules 1 to 3). Open it before you add or change code, and grade the change as
composes, extends or adds against the entry it touches; the grade goes in the
pull request's System recap. An entry that needs more than one line links the
document that carries the detail (rule 9).

The entry shape is one table row with four cells — identifier, one-line summary,
code roots, decision records — and every path sits in backticks in one of the two
list columns. Paths are repo-relative and spelled as they exist in the tree.
`scripts/check_primitives_catalogue.py` walks those paths in CI as the
`primitives-catalogue` job (rule 6).

| Identifier | Summary | Code roots | Decision records |
|---|---|---|---|
| `cli` | The command surface (`new`, `check*`, `inventory`, `sync-standards`, `preview-ui`); every refusal is a `snake_case:` prefix (STD-4). | `src/benchweave_sdk/cli.py` | `docs/internal/invariants.md`, `.claude/deep-review/2026-10-17-issue463-row7-checkpreset-usage-design.md`, `.claude/deep-review/2026-10-17-issue463-row8-fixture-command-design.md` |
| `scaffold` | Generated plugin projects and the upgrade/adopt path; the generated shape is an interface, so a shape change is an interface change (SRF-1). | `src/benchweave_sdk/scaffold.py`, `src/benchweave_sdk/scaffold_update.py`, `template/`, `copier.yml` | `docs/internal/invariants.md`, `.claude/deep-review/2026-10-03-issue347-ws2-copier-scaffold-design.md`, `.claude/deep-review/2026-11-07-596-scaffold-ci-workflow-design.md` |
| `conformance` | The offline encoding of the gateway's load-time standards, compared against the vendored text and never memory (SRF-3). | `src/benchweave_sdk/conformance.py`, `src/benchweave_sdk/validation.py`, `src/benchweave_sdk/fixtures.py`, `src/benchweave_sdk/testing.py` | `docs/internal/invariants.md`, `.claude/deep-review/2026-09-22-issue147-transport-provider-contracts.md` |
| `standards-sync` | Lock ↔ vendored tree ↔ stamps across the three check lanes; normative content never changes here first (STD-1 to STD-5, TWO-1). | `src/benchweave_sdk/standards_sync.py`, `standards-lock.json`, `src/benchweave_sdk/standards/` | `docs/internal/invariants.md`, `.claude/deep-review/2026-09-24-issue170-compat-notes-preservation-design.md` |
| `preview` | The offline presentation validator and projections behind `check-ui` and the host loader; the two halves must agree (SRF-2). | `src/benchweave_sdk/preview_models.py`, `src/benchweave_sdk/presentation.py`, `src/benchweave_sdk/fixtures.py`, `src/benchweave_sdk/cli.py` | `docs/internal/invariants.md`, `.claude/deep-review/2026-10-04-issue308-sdk-shim-design.md`, `.claude/deep-review/2026-10-17-issue460-ui-contract-migration-design.md` |
| `packaging` | Wheel and sdist contents, and the vendored-tree verification that runs before packaging (PKG-1 to PKG-3). | `pyproject.toml`, `hatch_build.py` | `docs/internal/invariants.md`, `.claude/deep-review/2026-10-22-issue535-publish-lane-locked.md` |

What the CI check does not catch, named so the claim does not outrun it: whether
an entry still describes the code it points at, and whether a listed decision
record is still the current one — `.claude/deep-review/` carries no supersession
marker, so the check proves each listed record's path exists and nothing more.
The six-month review above is what catches that drift (rule 10). The entry shape
itself is pinned by `tests/test_check_primitives_catalogue.py`, not by the CI
job.

This artefact is **the primitives catalogue**. The server's operations catalogue
(`catalogue.CATALOGUE`) is a different thing; the two names must not blur.
