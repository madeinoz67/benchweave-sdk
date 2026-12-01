"""Preview fixture captures — the 0.2.1 loader admission (issue #449 slice 2).

The Accepted ADR (0449) and the pinned design's §7 pre-commit these arms:

- AC-2: the 0.2.0 validator refuses the ``captures`` member; the 0.2.1
  validator admits it — both deltas reproduced with the REAL vendored
  validators (the issue-#62 governance shape).
- AC-3: a capture with a trigger or cursors but no sample rate refuses at
  load (else every seconds position stacks at sample 0).
- AC-4: a capture that omits a required member refuses and names the member;
  an omitted member never becomes a captured-empty lane.
- AC-5: a capture block on a binding whose target kind is not ``dataset``
  refuses.
- Boundary: a dataset binding with NO capture block is admitted and keeps
  rendering declared structure (the omission does not refuse).
- Boundary: the served wire document stays declared-structure-only (D7) — a
  capture never reaches ``PreviewScenario.to_document``.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from benchweave_sdk import fixtures

REPO = Path(__file__).resolve().parents[1]
STANDARDS = REPO / "src/benchweave_sdk/standards/plugin-ui-preview"


def _catalogue() -> dict[str, object]:
    """One observation target and one dataset target (the capture host)."""
    return {
        "contract_version": "0.1.0",
        "targets": [
            {
                "id": "voltage",
                "kind": "observation",
                "parameter_id": "voltage",
                "variables": [
                    {
                        "id": "value",
                        "type": "number",
                        "unit": "V",
                        "shape": "scalar",
                        "axis_role": "value",
                    }
                ],
            },
            {"id": "capture", "kind": "dataset"},
        ],
    }


def _capture(**overrides: object) -> dict[str, object]:
    block: dict[str, object] = {
        "binding_id": "capture",
        "samples": 16,
        "sample_rate_hz": 1_000_000,
        "lanes": [
            {"channel": "d0", "states": "0" * 8 + "1" * 8},
            {"channel": "d1", "states": "1" * 16},
        ],
        "decoder_events": [{"start_s": 0.000001, "end_s": 0.000002, "payload": "A5"}],
    }
    block.update(overrides)
    return block


def _fixture(
    *, contract_version: str, captures: list[dict[str, object]] | None = None
) -> dict[str, object]:
    document: dict[str, object] = {
        "contract_version": contract_version,
        "id": "lanes-sample",
        "title": "Lanes sample",
        "description": "Synthetic lane capture",
        "timestamp_strategy": "fixed",
        "bindings": [
            {
                "id": "capture",
                "value": None,
                "unit": None,
                "quality": "simulated",
                "freshness_ms": 0,
                "provenance": "Author fixture",
            }
        ],
        "permissions": ["observer"],
        "lease_state": "none",
        "approval_state": "not_required",
        "unavailable_panels": [],
        "expected_severity": "neutral",
        "request_outcomes": [],
    }
    if captures is not None:
        document["captures"] = captures
    return document


def _write(directory: Path, document: dict[str, object]) -> None:
    (directory / "lanes-sample.json").write_text(json.dumps(document), encoding="utf-8")


# --- AC-2: the two real validators disagree exactly on `captures` -----------------


def test_capture_member_is_refused_by_0_2_0_and_admitted_by_0_2_1(tmp_path: Path) -> None:
    old = json.loads((STANDARDS / "0.2.0/fixture.schema.json").read_bytes())
    new = json.loads((STANDARDS / "0.2.1/fixture.schema.json").read_bytes())
    old_validator = Draft202012Validator(old)
    new_validator = Draft202012Validator(new)

    old_doc = _fixture(contract_version="0.2.0", captures=[_capture()])
    new_doc = _fixture(contract_version="0.2.1", captures=[_capture()])

    old_errors = sorted(old_validator.iter_errors(old_doc), key=lambda e: list(e.path))
    assert old_errors, "the 0.2.0 validator must refuse the captures member"
    assert any(
        "captures" in list(error.path) or "captures" in error.message
        for error in old_errors
    ), old_errors

    assert list(new_validator.iter_errors(new_doc)) == []


def test_capture_loads_with_all_members(tmp_path: Path) -> None:
    _write(tmp_path, _fixture(contract_version="0.2.1", captures=[_capture()]))
    scenarios = fixtures.load_author_fixtures(tmp_path, _catalogue())

    assert len(scenarios) == 1
    assert len(scenarios[0].captures) == 1
    capture = scenarios[0].captures[0]
    assert capture.binding_id == "capture"
    assert capture.samples == 16
    assert [lane.channel for lane in capture.lanes] == ["d0", "d1"]
    assert capture.decoder_events[0].payload == "A5"


# --- AC-3: a trigger or cursors require a sample rate -----------------------------


def test_capture_trigger_without_rate_refuses(tmp_path: Path) -> None:
    block = _capture(trigger_s=0.000004)
    del block["sample_rate_hz"]
    _write(tmp_path, _fixture(contract_version="0.2.1", captures=[block]))

    with pytest.raises(ValueError, match="preview_capture_rate_required"):
        fixtures.load_author_fixtures(tmp_path, _catalogue())


def test_capture_cursors_without_rate_refuses(tmp_path: Path) -> None:
    block = _capture(cursors=[{"position_s": 0.000001}])
    del block["sample_rate_hz"]
    _write(tmp_path, _fixture(contract_version="0.2.1", captures=[block]))

    with pytest.raises(ValueError, match="preview_capture_rate_required"):
        fixtures.load_author_fixtures(tmp_path, _catalogue())


# --- AC-4: an omitted required member refuses and names the member ----------------


@pytest.mark.parametrize("member", ["samples", "lanes"])
def test_capture_omitted_member_names_the_missing_member(
    tmp_path: Path, member: str
) -> None:
    block = _capture()
    del block[member]
    _write(tmp_path, _fixture(contract_version="0.2.1", captures=[block]))

    with pytest.raises(ValueError) as excinfo:
        fixtures.load_author_fixtures(tmp_path, _catalogue())
    message = str(excinfo.value)
    assert message.startswith("preview_invalid_fixture:")
    assert member in message


def test_capture_lane_omitted_states_names_the_member(tmp_path: Path) -> None:
    block = _capture()
    block["lanes"] = [{"channel": "d0"}]  # no `states`
    _write(tmp_path, _fixture(contract_version="0.2.1", captures=[block]))

    with pytest.raises(ValueError) as excinfo:
        fixtures.load_author_fixtures(tmp_path, _catalogue())
    assert "states" in str(excinfo.value)


def test_capture_states_length_mismatch_refuses(tmp_path: Path) -> None:
    block = _capture(samples=8, lanes=[{"channel": "d0", "states": "0" * 4}])
    _write(tmp_path, _fixture(contract_version="0.2.1", captures=[block]))

    with pytest.raises(ValueError, match="preview_capture_states_length"):
        fixtures.load_author_fixtures(tmp_path, _catalogue())


# --- AC-5: a capture on a non-dataset target refuses ------------------------------


def test_capture_on_observation_target_refuses(tmp_path: Path) -> None:
    document = _fixture(contract_version="0.2.1", captures=[_capture(binding_id="voltage")])
    document["bindings"] = [
        {
            "id": "voltage",
            "value": 1.0,
            "unit": "V",
            "quality": "simulated",
            "freshness_ms": 0,
            "provenance": "Author fixture",
        }
    ]
    _write(tmp_path, document)

    with pytest.raises(ValueError, match="preview_capture_not_dataset"):
        fixtures.load_author_fixtures(tmp_path, _catalogue())


# --- Boundary: a dataset binding with no capture is admitted ----------------------


def test_dataset_binding_without_capture_is_admitted(tmp_path: Path) -> None:
    _write(tmp_path, _fixture(contract_version="0.2.1"))
    scenarios = fixtures.load_author_fixtures(tmp_path, _catalogue())

    assert scenarios[0].captures == ()
    # A dataset binding contributes no scalar observation.
    assert scenarios[0].observations == ()


# --- Boundary: the served wire document stays declared-structure-only (D7) --------


def test_captures_never_reach_the_served_document(tmp_path: Path) -> None:
    _write(tmp_path, _fixture(contract_version="0.2.1", captures=[_capture()]))
    scenario = fixtures.load_author_fixtures(tmp_path, _catalogue())[0]

    document = scenario.to_document()
    assert "captures" not in document
    # The capture is still carried on the model (fixture-side input only).
    assert len(scenario.captures) == 1
