# ADR 0637 — Roll out shared scaffold fixtures to three SDK test families

Status: Accepted

## Context

The owner approved the bounded Tier 3 pilot on Orca item 45, then approved rollout at Gate 1 on 2026-11-29. SDK PR #293 merged the pilot. Its report records five passing exit criteria, 3,272 identical collected nodes, identical sabotage failure sets, and a paired render-arms JUnit median of 24.07 s before and 10.49 s after. Windows baseline p50 was 663 s and p90 was 815 s. The pilot’s single Windows run fell inside the baseline distribution and establishes no job-level speedup.

## Decision

Roll the SDK pilot’s module-scoped, content-keyed immutable scaffold stage out to the reload, adapter_failure and binding_flow test families only. Pin rendered bytes by digest and give each test its own writable copy. Keep the five single-use probe_* keys byte-identical and unstaged. Preserve real Copier updates and real subprocesses wherever the test contract depends on a process boundary. Keep the 25-minute ceiling from SDK PR #264 and introduce no timing gate.

## Verification

- Preserve all 3,272 node IDs, outcomes and skips. Compare sabotage failure identities in each family, with recorded baselines of 12/25 for reload, 6/43 for adapter_failure and 31/32 for binding_flow.
- Prove the shared-stage isolation guard with the agreed mutation run. Keep the deferred per-family pin tests in their follow-up PR.
- Compare paired JUnit costs under comparable, recorded host load. Keep the same execution counts and selections. Verify the projected render-count reduction against observed process counts.
- For AC-1, accrue the after-distribution post-merge from consecutive named Windows jobs with matched selection and execution count. Report p50 and p90 with sample counts and run links. Keep the pilot’s n=1 observation separate.

## Rollback

Revert the rollout fixture changes if isolation, parity or sabotage coverage fails. Keep the merged pilot and existing timeout policy.

## Evidence

- [Pilot report and measured exit criteria](https://github.com/madeinoz67/benchweave/issues/637#issuecomment-7248238606)
- [SDK pilot PR #293](https://github.com/madeinoz67/benchweave-sdk/pull/293)
- [Owner rollout ruling and Gate 1 record, 2026-11-29](https://github.com/madeinoz67/benchweave/issues/637#issuecomment-7248802619)
