@AGENTS.md

Building a plugin or new here? `README.md` has the five-step workflow; the rendered walkthrough is https://sdk.benchweave.dev/docs/user-guide/getting-started.html

<!-- Codanna section for CLAUDE.md — author: Stephen Eaton -->

## Code navigation: Codanna

This repo is indexed by Codanna (local symbol graph + semantic search).

If the location of a symbol or the shape of a module is not already known, find it with
Codanna before reading files or grepping. A file already named in the issue or the error
is not a search: read it. A hook nudges once per session when a search starts with `rg` or `grep`
before Codanna has been used, so the rule is not something to remember.

### Which interface
- **Main session:** use the `mcp__codanna__*` tools. The server runs `serve --watch` from the main checkout and stays current as files change.
- **Subagents:** use the `codanna` CLI through Bash (the `x-ray` skill wraps it). The CLI reads the index in its current directory, so it stays correct inside worktrees.
- **Whole-codebase shape** (module map, hubs, which modules talk to each other, history): use the `graph` skill.

### Workflow
1. **Rephrase first.** Search for what is meant, not the literal words.
2. **Locate:** semantic search with context, limit 5. Focus on results with score > 0.6. Use `find_symbol` for exact names and `search_symbols` for partial ones.
3. **Read narrowly:** read only the returned line range (`sed -n 'A,Bp' file` or Read with offset/limit).
4. **Expand:** follow 1–2 important relationships per result (`retrieve describe`, callers, calls). Run `analyze_impact` **before** changing any public symbol, signature, or shared function.
5. **Docs:** `search_documents` for project docs and markdown.
6. **Refine or fall back:** if the scores are weak, rephrase once. Use `rg` for exact strings, config keys, templates, and anything Codanna doesn't parse.

CLI equivalents:
- `codanna mcp semantic_search_with_context query:"..." limit:5 --json`
- `codanna mcp find_symbol <Name> --json`
- `codanna mcp find_callers <Name> --json`
- `codanna mcp analyze_impact <Name> --json`

### Calibration: the graph narrows scope, it does not replace reading the implementation

For the symbol you are about to change or depend on, read its full body — never act on a
one-line summary alone, and be deliberate with behavior-critical code (standards-sync
digests and refusal paths, scaffold output, packaging): read the real implementation.

### Rules
- Codanna results are navigation hints, not ground truth. Confirm against the file before editing.
- Before renaming or changing a signature, list every caller in your plan.
- If a Codanna command exits with code 7 (stale index), run `codanna index` in the current checkout and retry. Pass no path argument: a path rewrites the tracked `.codanna/settings.toml`.
- Generated files (`CHANGELOG_AUTO.md`, `.docs-assembly/`, `site/`, vendored standards trees) are never hand-edited — regenerated via their tool.
- Guessing `pytest -k` filters is the anti-pattern this section replaces — `analyze_impact` names the affected symbols.

### Orca worktrees and subagents
- In Orca, each agent is a full Claude Code session in its own worktree; `scripts.setup` builds that worktree's index and `serve` reads it, so `mcp__codanna__*` is correct there.
- Worktree setup indexes **code only**. Document collections are not built per worktree (they cost minutes on a large repo), so `search_documents` returns "no collections indexed" there. Use `rg` for prose, or run `codanna documents index --collection <name> --no-progress` once in the worktree when a doc search is genuinely needed. The primary checkout keeps its document index.
- Never share `.codanna/` between worktrees (symlink or `sharedDirectories`).
- A subagent in `.claude/worktrees/*` must **not** use `mcp__codanna__*` — those tools read the main checkout's index. Build the worktree's own index first (`codanna index` from the worktree root, no path argument), then use the CLI.
- Delegate read-only investigation to `codanna-explorer` and isolated edits to `codanna-implementer`.

---

## 1. What the plugin SDK is

The **BenchWeave plugin SDK** is the offline authoring and conformance tooling for OTDP
device plugins: scaffolding (`new`), conformance checks (`check`, `check-ui`,
`check-preset`), registry metadata help (`inventory`), the standards sync
(`sync-standards`), and the preview surfaces (`preview-ui`). Python 3.13, `uv`, hatchling,
strict mypy. Its one-line promise is load-bearing — every change is measured against it:

> **A plugin developer authors, checks and previews a conformant plugin on a machine that
> has never seen the gateway checkout — and what the SDK accepts is what the gateway
> accepts.**

The clauses map to real machinery:

- **authors, checks and previews** → `scaffold.py` (the generated project is the public
  face), `conformance.py`/`validation.py`/`fixtures.py` (the offline standards), the
  preview surface (`preview-ui` delegating to the standalone host; `presentation.py`
  the one offline validator both halves share).
- **never seen the gateway checkout** → self-containment: CI checks out with no submodules
  and never reads the parent repository; the wheel packages `src/benchweave_sdk` only.
- **what the SDK accepts is what the gateway accepts** → the vendored standards corpus,
  sha256-pinned by `standards-lock.json`, stamps and all three check lanes in agreement.

If a change makes the SDK behave less like this — a conformance rule that weakens
silently, a scaffold that generates what `check` rejects, a preview that disagrees with
`check-ui`, a path that reaches for the parent checkout — it is wrong even if the suite
passes.

### Architecture map

| Subsystem | Files | What it owns |
|---|---|---|
| CLI | `src/benchweave_sdk/cli.py` | The command surface (`new`, `check*`, `inventory`, `sync-standards`, `preview-ui`) |
| Scaffold | `src/benchweave_sdk/scaffold.py` | Generated plugin projects, AI-GUIDE text, the pinned SDK-version test extra |
| Conformance | `conformance.py`, `validation.py`, `fixtures.py`, `testing.py` | The offline encoding of the gateway's load-time standards |
| Standards sync | `standards_sync.py`, `standards-lock.json`, `src/benchweave_sdk/standards/` | Lock ↔ vendored tree ↔ stamps; refusal prefixes; the three check lanes |
| Preview | `preview_models.py`, `presentation.py`, `fixtures.py`; the `preview-ui` shim in `cli.py` | The offline presentation validator and projections behind `check-ui` and the standalone host's loader; `preview-ui` delegates to `benchweave_sdk_server` |
| Packaging | `pyproject.toml`, `hatch_build.py` | Wheel/sdist contents; vendored-tree verification before packaging |

Reference docs: `docs/internal/primitives-catalogue/` (the primitives catalogue — one
YAML entry per building block, with its code roots, docs and decision records; the
`catalogue.yaml` beside them carries the owner and the review cadence),
`docs/internal/invariants.md` (STD/PKG/SRF/TWO),
`docs/internal/review-rubric.md` (the gated review protocol),
`docs/internal/drift-and-obligations.md` (cross-surface obligations + the CI map).

## 2. Core principles (the lens for every change)

1. **Lock ↔ tree ↔ stamps (STD-1).** Every vendored file is lock-recorded by sha256 or
   stamped; anything else is drift. The lock is what makes "vendored" mean pinned rather
   than copied.
2. **Normative content never changes here first (STD-5, TWO-1).** Hand-editing vendored
   bytes is wrong regardless of quality; the change belongs in the main repository's
   canonical corpus, re-exported and re-synced with a version increment.
3. **The refusal prefixes are the contract (STD-4).** Every refusal path raises a
   `snake_case:`-prefixed `ValueError`; CI and scripts branch on them. Error text is an
   API.
4. **Self-containment is a proof, not a preference (PKG-1).** Nothing at test or runtime
   reaches for the parent gateway checkout — the submodule mount makes parent paths exist
   on a developer machine and not in CI, so the breakage hides exactly where it matters.
5. **Scaffold output is an interface (SRF-1).** Downstream plugin repositories diff
   generated projects; shape changes are interface changes. The generated runtime has no
   dependency on this SDK.
6. **Host-loader ↔ check-ui agreement (SRF-2, amended 0.7.0).** The standalone host
   loads presentations through the same validator `check-ui` runs; a host that serves
   what the conformance check rejects (or the reverse) trains plugin authors to ship
   what the gateway will refuse.
7. **Conformance weakens silently (SRF-3).** Compare every rule against the vendored
   standard text, never against memory of what it says.
8. **Pin the observable wire, not the source schema.** Serve-time layers normalize;
   the emitted form is the contract.
9. **The behavioral suite lives here (`tests/`); cross-repo properties are proven
   main-side.** "Couldn't run tests" stated plainly beats a green-looking review that
   never ran them; name the modules that cover the change.
10. **Minimal, reviewable increments referencing their design (the `increment` skill).**
    Design records are committed (`.claude/deep-review/`) so pre-committed acceptance
    rules are provably pre-committed.
11. **Honest negative results are first-class.** A killed idea on measured evidence is a
    real result.
12. **Claim discipline (`docs/internal/review-rubric.md` G4).** A set named in prose is
    regenerable from a mechanism; a guard states what it does not catch; every number
    carries its denominator and says whose measurement it is.

## 3. How we work

**Verify, don't assume.** For any non-trivial change:

1. **Confirm the commit you're on.** Diff against `main` before asserting what the code
   does; remember the second checkout (the submodule mount in the gateway repo) exists.
   Work happens on working branches — never commit to `main` directly.
2. **Run the real gates, not the diff**: from this repo's root, with
   `UV_PROJECT_ENVIRONMENT=venv` — `uv run ruff check .`, `uv run mypy` (strict;
   `files = ["src"]`; CI's `uv run mypy src` must agree), `uv run benchweave-sdk
   sync-standards --check`, and the `benchweave-sdk --version` smoke. Then the suite
   (`uv run pytest -q` here; `uv run pytest tests/sdk` from the gateway checkout when a
   property that compares the SDK with the gateway moved) for the touched modules —
   read counts from the raw run, never from an output-filter summary line.
3. **RED-sanity-check bug fixes.** Run it where the proving test lives (here, or
   main-side for a cross-repo property): revert only the fix,
   watch the test fail, restore, watch it pass. `no tests ran` is a FAILED check (pytest
   exits 5 when it collects nothing) — look for the collected count.
4. **Walk the obligations.** `docs/internal/drift-and-obligations.md` is the list; the
   path-shaped ones additionally warn via `.claude/hooks/drift-guard.mjs` (marked 🪝 in
   that doc) — a reminder, not a gate, and no substitute for walking the list.

## 4. This repository is public

Measure on real plugin projects, sync histories, and benches; **never name them**.

- Refer to a measurement corpus as **"a real plugin project"** or **"a real bench"**.
  Keep the numbers; drop the name.
- Use invented names in fixtures and examples — not a real author, client, repository URL,
  or package name that identifies its owner.
- No client, tenant, or employer identifiers; no pricing or commercial terms.
- If a design record can't make its point without those, it isn't publishable —
  `.claude/deep-review/README.md` has the triage rule and the `private/` convention.

Git history is forever and a scrub of the tip is not a scrub. Getting it right before the
commit is the only version of this that works.

## Documentation register (ASD-STE100)

Operator-, user- and developer-facing published documentation — docs-site user guides,
developer-facing published guides, README instruction
sections, generated guide text, warnings, cautions, and safety notices — is written in
ASD-STE100 Simplified Technical English. Dispatch the `document-writer` agent
(`.claude/agents/document-writer.md`) for any documentation leg that authors or rewrites
it; the agent carries the register rules and is self-sufficient on any clone. Internal
engineering records (design records, review rubrics, invariants, tracker text) keep the
engineering register and are out of scope — STE's controlled language is the wrong
instrument for them. Never change technical content to obey a register rule.

---

## The code-review agent

`.claude/agents/code-reviewer.md` is the repo's resident reviewer — correctness, the
hard invariants (`docs/internal/invariants.md`), and cross-surface drift, with its own
verify-build-test protocol. Use it (or the `/code-review` skill) when reviewing a change,
and proactively before opening a PR. It routes by what the diff touches and follows
`docs/internal/review-rubric.md` as the authority.

---

## Attribution

Do not add "Generated with Claude" / Anthropic attribution to any PR body, commit message,
issue, or code comment.
