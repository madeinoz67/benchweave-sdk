# Cross-surface obligations, drift risks, and the CI map

The SDK has fewer surfaces than the gateway, but the ones it has are load-bearing and
mostly not checked automatically. This is where "you changed X but didn't update Y" bugs
live. A reviewer must walk this list for any PR that touches a synced surface — the review
rubric's G5 gate is the obligation; this file is the detail behind it.

## "If a PR touches X, it must also do Y"

1. **CLI-visible behavior** 🪝 (a command, flag, or output shape in `src/benchweave_sdk/cli.py`)
   → `user_guide/plugin-sdk.qmd`, the README's five-steps section, and the first-timer
   pages (`user_guide/getting-started.qmd`, `which-checkout.qmd`, `glossary.qmd`,
   `troubleshooting.qmd`). The getting-started page's `sh` blocks are EXECUTED by
   `tests/test_getting_started.py` and every `benchweave-sdk` mention across the four
   pages is registration-checked there — a CLI change that breaks the page's commands or
   names a subcommand the pages cite reddens the sdk lane, not just review.

2. **Scaffold output changes** 🪝 (a generated project that looks different) → the copier
   template at the repository root (`copier.yml` + `template/`, packaged into the wheel at
   `benchweave_sdk/scaffold_template/`), the committed R-2 fixture
   (`tests/fixtures/scaffold_expected/`), the scaffold's generated docs, and — for the
   managed agent assets (`template/AGENTS.md.jinja`, `template/.claude/skills/**`) — the
   R-5b drift check in `tests/test_agent_assets.py` (every cited code, subcommand and
   guide heading must still triangulate; the fixture's agent-asset set is pinned there
   too). Downstream
   plugin repositories diff generated output; treat the change as an interface change and
   say so in the PR. The generated tree's provenance file `.copier-answers.yml` is part of
   that interface (SRF-1). Since gateway issue #596 the same obligation covers the
   generated `.github/workflows/ci.yml` (two jobs, expression-free, byte-identical across
   arms) and the generated `pyproject.toml`'s `lint` extra plus the `test` extra (one
   plain `benchweave-sdk==<version>` pin for every arm since #597). Two consequences that are easy to miss: the AI-GUIDE layout text carried in
   `template/AI-GUIDE.md.jinja` (generated docs) moves in the same commit, and the gateway
   pins the rendered file set — `tests/sdk/test_scaffold_skills.py::PINNED_FILE_SET` must
   gain `.github/workflows/ci.yml` in the pointer PR, or the gateway's `sdk` lane reds at
   the bump (that red IS the pin working).

3. **Standards bundle/lock format changes** 🪝 → the compatibility notes in
   `standards-lock.json`; when the export format itself moves, the main repository's
   corpus export docs. Normative content never changes here first (invariants STD-5,
   TWO-1) — a content change arrives as a re-sync from main with a version increment.

4. **Packaging changes** 🪝 (`pyproject.toml`, `hatch_build.py`) → wheel/sdist contents and
   the README install steps (the SDK is not yet on an index; installs name the built wheel
   explicitly). Confirm `.claude/`, `.mcp.json`, `AGENTS.md`, `CLAUDE.md` still appear in
   neither artifact (invariants PKG-2).

5. **Vendored bytes** 🪝 → `standards-lock.json` sha256 records, stamps, and the main-side
   sync staying green (`make check-sdk-standards`). A hand-edit is wrong regardless of
   quality; the change belongs in the main repository's canonical corpus.
   Derivation contract (#215 fold row 3): `OTDP_VERSION` / `ADAPTER_API_VERSION`
   derive LAZILY (PEP 562 `__getattr__` in `__init__.py`) — `import benchweave_sdk`
   does no lock/tree I/O, so the check/repair CLI always imports; first attribute
   access reads the lock's active row and the pinned schema const and raises the
   typed refusal (`served_set_drift:` / `vendored_digest_mismatch:`) on tree/lock
   skew. Keep that posture fail-closed on any change to the load path — never
   trade the typed refusal for a fallback or a bare exception.

6. **SDK behavioral changes** → the behavioral test suite lives here (`tests/`:
   `test_standards_sync`, `test_cli_frameworks`, `test_presentation_cli`,
   `test_preview_shim`, `test_preview_fixtures`, `test_sdk`,
   `test_getting_started` (the docs-as-tests lane over `user_guide/getting-started.qmd`,
   issue #347 WS4), plus the regression modules beside them; the dataset
   admission lane (#589 PR-3) lives in `tests/server/test_dataset_admission.py`
   with its D6 arms in `tests/server/test_capture_lifecycle.py` and its
   pin flip in `tests/test_dataset_services.py`) and runs in this
   repository's CI. A behavior change with
   no coverage here is a required change; name the module that should carry the test.
   Since 0.7.0 (#308, R-10) the SRF-2 agreement arms live here too — the both-directions
   loader/check-ui arm in `tests/server/test_adapter_failure.py` and the projection
   arms in `test_preview_fixtures.py` — resolving `benchweave_sdk` from the synced
   environment. Modules that compare the SDK with the gateway stay main-side
   (`tests/sdk/` in the gateway checkout: `test_presentation_packaging`), because
   only the parent can see both sides; a change to such a property names its
   main-side module instead.

7. **The renderer — CLOSED at 0.7.0** (issue #308): the frozen renderer bundle was
   deleted from this repository; nothing builds into it and no `npm --prefix ui run
   build:preview` output lands here. Renderer freshness is now the
   `benchweave-ui-html` EXACT pin in the `[server]` extra, which moves only by a pin
   bump in this repository (the closed record is invariants PKG-3). The row stays
   numbered — closed, not deleted.

8. **The two-repo landing order** → this repository's commit is pushed BEFORE the main
   repository's pointer commit advances (invariants TWO-1). A PR here that expects a
   main-side counterpart (corpus change, renderer rebuild, pointer) must say which
   main-side change pairs with it. Gateway issue #596's pairing is named in obligation 2:
   `tests/sdk/test_scaffold_skills.py::PINNED_FILE_SET` gains
   `.github/workflows/ci.yml` in the same pointer PR.

9. **Agent-asset factual claims** (issue #347 WS3) → every refusal code, subcommand and
   guide heading cited by the managed agent assets (`template/AGENTS.md.jinja`,
   `template/.claude/skills/**`) must triangulate against the SDK source, the click group
   as imported and `user_guide/plugin-sdk.qmd` — `tests/test_agent_assets.py` (R-5b) IS
   the obligation's mechanism, and its planted-violation arms (R-5c) prove the check
   bites on every push. The check does not verify the STE100 register or gloss accuracy
   (design §3 residual) — those stay review's job; the prose-refusal surfaces are pinned
   code-free by `CODE_FREE_SKILLS` in the same module.

10. **Release-managed prose surfaces** (issue #412) → `website/**`, `README.md`,
   `index.qmd`, `user_guide/**/*.qmd`: every three-component version literal on these
   surfaces is counted by the twin's prose scan class
   (`scripts/count_version_literals.py`, the CI "Version-literal zero gate" step) against
   per-file site pins (`PROSE_REGISTER`), a pinned scanned-file census
   (`PROSE_FILE_CENSUS`) and the derived `website/index.html` expectation (from
   `great-docs.yml`'s versions map). Motion mechanisms: release-cut's
   occurrence-validated substitutions move the README stamp, the hero and the tagline;
   the badge row, the landing-page baseline claim and the guide's pedagogy examples move
   by editorial pass in the arc that changes their authority — the release-review
   matrix's walked row 5 remains the VALUE check, because the gate pins counts, not
   values (the value-drift class is deferral V1 in the #412 design record,
   `.claude/deep-review/2026-10-19-issue412-version-literal-gate-design.md`). The
   gateway's obligation-18 amendment and obligation-22 annotation land with the gateway
   docs PR after this repository's PR merges (the design's ordering, risk R5).

11. **The generality gate's pins move with the source** (issue #589 PR-1) →
   `tests/test_generality_gate.py` is the standing property that no device
   identity or plugin action name lives in `src/`. Its scan denominators
   (`files_scanned`, `literals_examined`) are pinned AS FLOORS — they
   redden only when the sweep NARROWS (a file or literal class leaving the
   tree), never when unrelated work grows the source; its exemption counts
   (`block_exemptions`, `allowlisted_entries`) are pinned EXACTLY, so a
   growing exemption is a red test, never a quieter one, and the correct
   motion is to move the pin IN THE SAME COMMIT, naming why (a new
   allowlist entry states its reason beside the table). What count pins
   cannot see, stated (fold G): RELOCATING a constant and COUNT-NEUTRAL
   substitution are both silent — the pins count literals, they do not
   track positions; the find-a-leak rules (denylist, substrings, action
   names) are the layer that cares about content, and the archetype
   matrix is the behavioural backstop. The lock exclusion
   is the deliberate exception: `lock_excluded_files` is asserted against
   the lock's own recorded count, never a hardcoded literal, so a corpus
   sync moves it without a gate edit (the sync, not this repository, owns
   that number). Adding a provider family means the family's vendor ids
   land INSIDE the `PROVIDER_EXECUTORS` registration block (the one
   sanctioned home) and `block_exemptions` moves with them.
12. **A new catalogue operation** (issue #589 PR-2) → five surfaces move together, and
   four of them are pinned by tests that redden on a missed one: the
   `catalogue.CATALOGUE` row itself, the seam's `_op_<name>` handler (the MCP
   `_tool_handlers` equality assertion enforces handler↔catalogue by construction, but
   the seam method is only pinned by construction-time use), the MCP handler dict, the
   `host_info` served-operations list (`tests/server/test_seam.py`), the
   `test_catalogue.py` closed-set pin, the `test_capture_catalogue.py` row-order pin,
   and the `events_get` catalogue description when the operation publishes a state
   event (`_STATE_EVENT_OPS` + `_event_data`). REST routes are automatic (web.py
   iterates the catalogue); the HTML surface stays unchanged unless the plugin-ui
   corpus gains a control for it.

13. **A new capture format** (issue #589 PR-4) → the format registry moves as ONE
   motion, and the exhaustion gate is the pin: a `FormatSpec` entry in
   `catalogue._FORMAT_SPECS` (the derived `_FORMATS` enum follows it — insertion
   order is load-bearing for the served schema bytes), the raw-axis arms of
   `tests/server/test_format_path.py` (the parametrized walk reads the derived
   enum, so the new format joins it by construction — a registry entry with no
   live path reddens at admission), and the guide's axis sentences
   (`user_guide/plugin-sdk.qmd`, the capture section's x-axis paragraph and the
   Analyse page's axis paragraph) together. The write-side manifest
   asymmetry stays the corpus's own: a new format's `captureManifest` branch
   arrives as a standards motion main-side, never an SDK-side manifest edit.

14. **A new preset home or lane rule** (issue #589 PR-6) → the preset homes move as
   one motion: the manifest walk (`presentation.manifest_preset_assets`), the
   collision checks (seam construction, reload pre-swap, the authoring
   `preset_put` — one prefix, `standalone_preset_home_conflict:`, three doors),
   the served schemas (`catalogue._PRESET_ROW`'s `home` and
   `_PRESET_APPLY_RESULT`'s `home`/`action_id`/`invoke_result` — additive-
   optional, one lane fills one shape), the event row (`_event_data`'s
   preset_apply block) and the events description's preset sentence, the
   operator-facing preset prose (`benchweave_sdk_server/templates/*.html` —
   the device page's apply hint names both lanes; PR-6's fold fixed it
   claiming a write/re-read that action-lane presets never do), and the
   arms of `tests/server/test_preset_homes.py`
   together. The lane selector is the vendored resolver
   (`resolve_preset_action`) — the SDK never re-implements it; a change to
   resolution semantics is a corpus motion main-side, never an SDK-side fork.

15. **PR template sections** (BP-0153) → `.github/PULL_REQUEST_TEMPLATE.md` and
   `scripts/check_pr_template.py` move together: the script's
   `REQUIRED_SECTIONS` is the author gate, and the template must ship every one
   of them. `tests/test_check_pr_template.py` pins the two surfaces in both
   directions (the template cannot ship an unrequired heading that gets
   silently dropped, and the checker cannot require a heading the template
   does not have) and pins the shipped template as REJECTED while unfilled. A
   new required section therefore lands as three edits in one commit:
   template, `REQUIRED_SECTIONS`, and a rule arm in the test.

16. **A change that adds, removes or reshapes a primitive** (BP-0152 rule 7) →
   `docs/internal/primitives-catalogue.yaml` moves in the same PR: the entry's
   identifier, group, name, summary, code roots, docs and decision records
   follow the primitive, and `scripts/check_primitives_catalogue.py` (the
   `primitives-catalogue` job) reddens when a listed path moves without the
   entry moving with it. The entry shape is pinned by
   `tests/test_check_primitives_catalogue.py` (six entries, eight fields each),
   and the entry set is held to CLAUDE.md's Architecture map (BP-0152 rule 8).
   The obligation is NOT for ordinary feature work: a change that merely
   composes an existing primitive leaves the catalogue alone.

## CI map

| Job | What it catches |
|---|---|
| `sdk` | ubuntu, macOS and Windows; deliberately NO submodules (the self-containment proof); `uv sync --locked --extra test --extra server --extra scaffold` (the copier template lane, WS2; the folded server host, #309); `ruff check .`; `uv run mypy` (bare, config-driven); `pytest -q` (the behavioral suite, marker-partitioned: `browser` runs in its own job, `timing` runs serially after the `-n auto` leg, the `loop` module — the standalone dev loop, #556 — runs serially on ubuntu only, design record §13, and `live_ftdi` — arms that open a real FTDI-class device, #589 — is deselected in CI and runs only on a live bench via `-m live_ftdi`; including the R-2 byte-parity arms, the R-4/R-5d update lane in `tests/test_scaffold_update.py` — full checkout history via fetch-depth 0, offline against a throwaway tagged template repo — and the R-5b/R-5c agent-asset drift module `tests/test_agent_assets.py`); `sync-standards --check` (lock ↔ tree ↔ stamps on the committed state); `benchweave-sdk --version` entry-point smoke; a scaffold-and-check run, which since #596 also runs the GENERATED workflow's lint path against the freshly scaffolded project (`uv sync --extra lint`, `uv run ruff check .` — find-links supplies this checkout's wheel, because uv locks every extra on any sync); the publish workflow's installed-wheel smoke (installs `[scaffold]`); and, ubuntu only, the generated-workflow step (§8's A0 + A7, A7 re-cut by #597): both of the generated workflow's job commands run against fresh base, ui and provider scaffolds (3 arms × 2 jobs, floors 9/10/8 passed); the provider test leg is the plain-pin control — its generated test extra must be exactly `benchweave-sdk==<version>`, its pin must resolve to the wheel under test, and pyftdi must not be importable in the environment the suite ran in. Exit 2 is the tooling class everywhere in that step and is never accepted as findings |
| `docs` | this repository's `docs.yml`: the docs site builds from this repository's content |
| `publish` | release integrity — tag, wheel, stamp verification. Since #596 it carries NO generated-tests smoke: that arm moved to `ci.yml`'s generated-workflow step at PR time (maintainer correction, 2026-11-07 — no release is scheduled, and a proof parked at a release gate is parked indefinitely) |
| `pr-template` | BP-0153 rule 8: `scripts/check_pr_template.py` reads the pull-request body and reds when a required section is missing, empty, or not filled in the template's shape (door choice, cleanup declaration, graded system recap, command + result, issue link, deferrals). `edited` is a trigger, so fixing the body re-runs the lane. Dependabot PRs are exempt — their bodies are generated, not authored |
| `primitives-catalogue` | BP-0152 rule 6: `scripts/check_primitives_catalogue.py` reads the YAML catalogue and reds, with one `primitives_catalogue:` line per problem and exit 1, when: the catalogue file cannot be read, because it is missing, because it resolves outside the repository root, or because the filesystem will not examine the `--root` it sits under; the catalogue is not valid YAML, gives one key twice in one mapping, holds a scalar whose standard tag its text cannot fill, is not UTF-8, or is nested past the loader's recursion limit; the document is not a mapping, `entries` is not a list or lists none, or an entry is not a mapping; a field is missing or empty, the catalogue's `owner`, `review` or `next_review` included; a compared field is not a string — an entry's `id`, `group`, `name` and `summary`, or the catalogue's `owner`, `review` and `next_review`, an unquoted date included; `roots`, `code`, `docs` or `adrs` is not a list of paths; two entries share an id; the entry set disagrees with CLAUDE.md's Architecture map (either direction), that map declares no rows, or `CLAUDE.md` is not UTF-8 or resolves outside the repository root; a listed path is absolute or climbs out with `..`, read under the rules of POSIX or of Windows — under Windows a drive, a UNC or device prefix, a leading backslash and a `..` written with backslashes each leave a root; a listed path resolves outside the repository root, which is how a symbolic link leaves it; or a path listed under `roots`, `code`, `docs` or `adrs` is missing from the tree, or a `roots` entry is not a directory — naming the path. A listed path the filesystem will not examine is refused as missing, and on Python 3.13 it is named with the filesystem's reason, which ends the run. Each problem is one line: a line break or a character that cannot print, in a catalogue value, is written as an escape, so no value can start a workflow command in the job's log. What it does not catch: the entry shape (six entries, eight fields each — pinned by `tests/test_check_primitives_catalogue.py`), whether an entry still describes the code it points at, and whether a listed decision record is still current — `.claude/deep-review/` carries no supersession marker, so only the record's PATH is proved |

What CI does **not** catch: every numbered obligation above that names a doc, the user
guide, the README, or a main-side suite run — those are the reviewer's, which is why G5
exists in the rubric.

The release preflight is **not a CI lane**. No workflow defines one. The rehearsal it
would perform — `release_cut.py --verify`, the phase-2 patch rehearsal, `uv build`, the
tags-versus-pyproject parity check — is an operator command run at cut time, and the
tag-time docs build is its backstop. This map previously listed it as a job; it is named
here so the reader knows the coverage is procedural, not mechanical (gateway #552).

## Testing conventions worth upholding

- **RED-sanity runs where the proving test lives** (here for SDK behavior, in the gateway
  checkout for a cross-repo property): revert
  only the fix, watch the test go red, restore, watch it go green, paste both. `no tests
  ran` is a FAILED RED check — pytest exits 5 when it collects nothing; look for the
  collected count, and read counts from `--junitxml` attributes or exit codes, never from
  an output-filter summary.
- **Claim discipline**: a set named in prose is regenerated by a test from a mechanism; a
  guard states what it does not catch; *cannot/never* means structurally unrepresentable
  and says why inline, otherwise *is refused unless* plus the residual.
- **Compare against the vendored text, not memory** (invariants SRF-3): the standard lives
  in `src/benchweave_sdk/standards/`; recall is not a source.
- **The ledger close-out**: every review, findings at every severity with dispositions,
  proposed to the memory ledger before finishing — `sdk` identity tag riding with at least
  one descriptive tag (`["sdk", "code-review"]`; the validator rejects `["sdk"]` alone, and
  the rejection is the rule working).
- **Release review gate** (issue #117): a version bump runs the release-review
  skill against `docs/internal/release-review-matrix.md` between the bump
  commit and the tag — every version-bearing surface checked against its
  machine source, contributor window acknowledged (an empty window is a
  recorded result), post-release verification reads PyPI directly. The matrix,
  not memory, is the checklist.
