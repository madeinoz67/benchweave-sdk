# 0637. Reuse byte-identical scaffold renders in Tier-3 test families

- **Status:** Accepted
- **Date:** 2026-11-29
- **Issue:** [BenchWeave #637](https://github.com/madeinoz67/benchweave/issues/637)
- **Deciders:** Architect (design), Stephen Eaton (pilot approval, rollout approval, and gate-1 ruling)

## Context

The Tier-3 suite-cost work targets repeated, byte-identical Copier renders in test families without weakening the contracts those tests prove. The pilot in `tests/test_classref_render_arms.py` established the implementation seam: `tests/helpers_classref.py:build_classref_project` defaults to the real `create_project`, while the adopting family supplies a copier backed by its own module-scoped immutable stage. The stage still uses the real `create_project` once per render key and xdist worker, and every test receives a writable `shutil.copytree` copy (`tests/test_classref_render_arms.py:_shared_render`, `_scaffold_from_stage`).

The owner approved the bounded pilot on 2026-11-29 in Orchestrator item 45 event `e410`, approved rollout to `test_reload.py`, `test_adapter_failure.py`, and `test_binding_flow.py` in item 45 event `e936`, and ruled that the item-45 decision stands as human gate 1 for #637 in item 98 event `e983`. The accepted pilot merged as [SDK PR #293](https://github.com/madeinoz67/benchweave-sdk/pull/293), squash `1b91e393`.

**Requirements covered:** n/a (no PRD). The accepted exit criteria are node, outcome, skip, and assertion parity; unchanged negative-arm detection; paired JUnit cost evidence under comparable recorded load; recorded Windows p50/p90; and preservation of PR #264's 25-minute ceiling.

## Decision

For a test family whose render key produces provably identical bytes, render that key once into a module-scoped immutable stage and give each test a writable copy. Keep a real Copier render in the stage path, keep real subprocesses wherever the process boundary is the contract, and keep real Copier update tests. Add no timing gate and preserve the existing 25-minute CI ceiling.

Apply the pattern to the measured pilot and the three owner-approved rollout families: `tests/test_classref_render_arms.py`, `tests/server/test_reload.py`, `tests/server/test_adapter_failure.py`, and `tests/server/test_binding_flow.py`. A render key used only once gets no stage because copying it saves nothing; the `probe_*` packages in `test_adapter_failure.py` therefore remain on the real `create_project` path.

## Options considered

| Option | Decision | Consequence |
| --- | --- | --- |
| Immutable stage plus per-test writable copies | Accepted | Removes repeated identical renders while preserving independent mutable test trees. |
| Replace real process-boundary execution with in-process calls | Rejected for boundary contracts | Would change what exit-code, signal, isolation, and lifecycle tests prove. |
| Replace real Copier update work with staged copies | Rejected | Would stop the update lane from proving Copier update behaviour. |
| Add a timing threshold | Rejected | Load-sensitive timing would add a flaky gate rather than preserve semantics. |

## Contracts

- A stage key includes every input that can affect rendered bytes, including package name, `with_ui`, and provider transport. Sharing is allowed only after two fresh renders of that key compare identical over the complete tree.
- The stage is module-scoped and local to an xdist worker. It is written only during construction. Each test mutates only its own copied tree.
- The stage constructor calls the real `benchweave_sdk.scaffold.create_project`; descriptor validation, LF enforcement, answer-file generation, and Copier's own git work remain exercised.
- The default construction path remains a fresh `create_project` call. Families opt in explicitly to their local stage copier; single-use keys remain unstaged.
- Tests whose contract is a real process boundary keep their real subprocesses. `tests/test_scaffold_update.py` keeps real Copier updates, and `tests/test_scaffold_copier.py` keeps fresh-render byte-parity coverage.
- No public API, schema, configuration key, dependency, error contract, or migration changes.

## Evidence and rollout acceptance

The [#637 pilot report](https://github.com/madeinoz67/benchweave/issues/637#issuecomment-7248238606) measured the accepted design on `tests/test_classref_render_arms.py`:

- **Node, outcome, and assertion parity:** at pilot base `1b91e393`, 3272 baseline nodes equalled 3272 pilot nodes, with identical node IDs, outcomes, and six skipped nodes. Assert statements changed from 34 to 35 only because the stage machinery added its guard; no test-function assertion changed, and `pytest.raises` remained 8 to 8.
- **Negative-arm detection:** both arms produced the same five-node sabotage red set, with five failures, no errors, and a green restoration check.
- **Paired JUnit cost:** under interleaved comparable-load legs, the family median fell from 24.07 seconds to 10.49 seconds, a 13.58-second (56%) reduction.
- **Windows evidence:** baseline p50 was 663 seconds and interpolated p90 was 815 seconds across seven successful main runs; the pilot Windows job completed in 826 seconds.
- **Ceiling:** the existing `timeout-minutes: 25` remained unchanged, and the pilot Windows job completed 674 seconds below it.

The rollout must prove node parity between its rollout arm and its base arm measured on the same commit; a historical literal count is not the acceptance threshold. The rollout base is `a1e236da`, where the pilot selection collects 3273 of 3305 nodes. PR #294 replaced one `tests/server/test_ftdi.py` node with two, so the historical pilot base `1b91e393` collected 3272 of 3304 nodes. The rollout must preserve identical node IDs, outcomes, skips, and assertion semantics between its same-commit arms.

PR #294 did not change the three rollout families, the pilot files, or the scaffold. Those families contain the same 100 nodes at `1b91e393` and `a1e236da`, so their byte probe and red-set baselines remain valid. The recorded sabotage baselines are 12 of 25 nodes for `reload`, 6 of 43 for `adapter_failure`, and 31 of 32 for `binding_flow`; the rollout arm must preserve each family's exact failing node identities. Paired JUnit costs remain valid only under comparable recorded load, Windows p50/p90 must be recorded, and the 25-minute ceiling remains unchanged. The stage machinery's isolation guard is proved by mutation: a write to one test copy must not affect the stage or another copy. Dedicated per-family isolation pin tests are deferred to a follow-up PR so the rollout can preserve strict node-ID parity.

For AC-1, the after-distribution accrues only after merge from consecutive named Windows jobs with matched selection and execution count. Report p50 and p90 with the sample count and run links. Keep the pilot's single 826-second Windows observation separate: n=1 establishes ceiling compliance, not a job-level speedup or an after-distribution.

## Stability boundaries

Do not change production code, public APIs, generated scaffold bytes, test node IDs, skip sets, assertion semantics, process-boundary coverage, Copier update coverage, the R-2 fresh-render byte-parity lane, or the 25-minute CI ceiling. Do not stage a key merely because it is renderable; it must be reused and byte-identical under the complete render key.

## Consequences

Repeated identical render cost becomes one real render plus cheap writable copies per family and xdist worker. The optimization remains local and explicit, so a family can fall back to fresh renders without affecting other callers. The trade-off is stage machinery and a byte-identity proof for every adopting key; single-use keys receive no benefit and remain unstaged.

## Rollback

Remove the affected rollout family's stage fixture and copier, then restore its call sites to the default `create_project` path. Re-run that family's node, sabotage, and JUnit comparisons plus the Windows lane. Keep the merged `test_classref_render_arms.py` pilot and the existing 25-minute timeout policy unless their own evidence fails. No data, schema, dependency, or production rollback is required.

## Evidence correction (2026-11-29)

The Windows figures of 663 s p50 and 815 s p90 above combine four execution counts and are withdrawn as an AC-1 baseline. The 826 s pilot observation is a single run. The [accepted AC-1 record](https://github.com/madeinoz67/benchweave/issues/637#issuecomment-7251986382) uses the same CI selection and 3,269 executions per run. The three pre-rollout main runs have p50 798 s and p90 860 s. The single post-rollout main run took 664 s, so both sample percentiles equal 664 s at n=1. This comparison establishes no timing improvement. The combined four-run p50 of 731 s mixes rollout states and is descriptive only.
