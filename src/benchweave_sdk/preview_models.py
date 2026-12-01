"""Immutable, JSON-safe models for deterministic UI preview data."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Literal

PREVIEW_API_VERSION = 1

Severity = Literal["neutral", "success", "advisory", "warning", "critical", "trip"]
TimestampStrategy = Literal["fixed", "relative"]
PlotKind = Literal["time_series", "waveform", "digital_lanes"]
ColorRole = Literal["accent", "muted"]


def _finite(value: bool | int | float | str | None) -> bool | int | float | str | None:
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError("Preview observation values must be finite")
    return value


@dataclass(frozen=True, slots=True)
class PreviewObservation:
    binding_id: str
    value: bool | int | float | str | None
    unit: str | None
    quality: str
    freshness_ms: int | None
    provenance: str

    def to_document(self) -> dict[str, Any]:
        return {
            "binding_id": self.binding_id,
            "value": _finite(self.value),
            "unit": self.unit,
            "quality": self.quality,
            "freshness_ms": self.freshness_ms,
            "provenance": self.provenance,
        }


@dataclass(frozen=True, slots=True)
class SimulatedReceipt:
    binding_id: str
    outcome: str
    message: str

    def to_document(self) -> dict[str, str]:
        return {
            "binding_id": self.binding_id,
            "outcome": self.outcome,
            "message": self.message,
        }


@dataclass(frozen=True, slots=True)
class CaptureLane:
    """One channel lane's captured state string over the ``LaneState``
    alphabet (``0``/``1``/``x``/``z``), keyed by the channel variable id."""

    channel: str
    states: str


@dataclass(frozen=True, slots=True)
class CaptureCursor:
    """One host-supplied cursor position in the capture's seconds axis."""

    position_s: float
    label: str = ""


@dataclass(frozen=True, slots=True)
class CaptureDecoderEvent:
    """One decoded event as a ``(start_s, end_s, payload)`` triple."""

    start_s: float
    end_s: float
    payload: str


@dataclass(frozen=True, slots=True)
class PreviewCapture:
    """A fixture-side capture for one dataset binding (issue #449 slice 2).

    FIXTURE-SIDE INPUT ONLY: a capture never rides the served wire document.
    The wire schema's ``plot_views`` stays declared-structure-only (deferral
    D7); ``PreviewScenario.to_document`` deliberately omits this member. The
    composition path composes it into the package's ``LanesDeclaration``.
    """

    binding_id: str
    samples: int
    lanes: tuple[CaptureLane, ...]
    sample_rate_hz: float | None = None
    trigger_s: float | None = None
    cursors: tuple[CaptureCursor, ...] = ()
    decoder_events: tuple[CaptureDecoderEvent, ...] = ()


@dataclass(frozen=True, slots=True)
class PreviewScenario:
    id: str
    title: str
    description: str
    timestamp_strategy: TimestampStrategy
    observations: tuple[PreviewObservation, ...]
    permissions: frozenset[str]
    lease_state: str
    approval_state: str
    unavailable_panels: tuple[str, ...]
    expected_severity: Severity
    request_outcomes: tuple[SimulatedReceipt, ...]
    baseline: bool
    captures: tuple[PreviewCapture, ...] = ()

    def to_document(self) -> dict[str, Any]:
        # Captures are fixture-side input, never a wire surface (D7): the
        # served document intentionally omits them below.
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "timestamp_strategy": self.timestamp_strategy,
            "observations": [row.to_document() for row in self.observations],
            "permissions": sorted(self.permissions),
            "lease_state": self.lease_state,
            "approval_state": self.approval_state,
            "unavailable_panels": list(self.unavailable_panels),
            "expected_severity": self.expected_severity,
            "request_outcomes": [row.to_document() for row in self.request_outcomes],
            "baseline": self.baseline,
        }


@dataclass(frozen=True, slots=True)
class PlotAxis:
    """One resolved axis of a projected plot view: variable id verbatim as the
    label (prettification is a renderer concern) and the catalogue unit."""

    label: str
    unit: str | None

    def to_document(self) -> dict[str, Any]:
        return {"label": self.label, "unit": self.unit}


@dataclass(frozen=True, slots=True)
class PlotChannel:
    """One y-channel of a projected plot view with the plugin's presentation
    hint merged in (the host keeps theme authority; the hint is a bias)."""

    variable_id: str
    label: str
    unit: str | None
    color_role: ColorRole | None = None
    visible: bool | None = None

    def to_document(self) -> dict[str, Any]:
        document: dict[str, Any] = {
            "variable_id": self.variable_id,
            "label": self.label,
            "unit": self.unit,
        }
        if self.color_role is not None:
            document["color_role"] = self.color_role
        if self.visible is not None:
            document["visible"] = self.visible
        return document


@dataclass(frozen=True, slots=True)
class PlotView:
    """A renderer-ready projection of one declared manifest plot.

    ``binding_id`` is the bound TARGET id, not the manifest binding's own id:
    preview observations (baselines and author fixtures alike) speak target
    ids, so the target id is the only key the renderer can join on.
    """

    page_id: str
    kind: PlotKind
    binding_id: str
    title: str
    x: PlotAxis
    channels: tuple[PlotChannel, ...]
    # digital_lanes (plugin-ui-preview 0.2.0): the declared capture
    # structure rides the served document verbatim — projection, never
    # authoring (the wire schema owns the shape).
    lane_groups: tuple[dict[str, Any], ...] = ()
    decoder_lanes: tuple[dict[str, Any], ...] = ()

    def to_document(self) -> dict[str, Any]:
        document: dict[str, Any] = {
            "page_id": self.page_id,
            "kind": self.kind,
            "binding_id": self.binding_id,
            "title": self.title,
            "x": self.x.to_document(),
            "channels": [channel.to_document() for channel in self.channels],
        }
        if self.lane_groups:
            document["lane_groups"] = list(self.lane_groups)
        if self.decoder_lanes:
            document["decoder_lanes"] = list(self.decoder_lanes)
        return document


@dataclass(frozen=True, slots=True)
class PreviewModel:
    plugin_id: str
    renderer_version: str
    pages: tuple[dict[str, Any], ...]
    scenarios: tuple[PreviewScenario, ...]
    simulation: bool = True
    plot_views: tuple[PlotView, ...] = ()

    def to_document(self) -> dict[str, Any]:
        return {
            "api_version": PREVIEW_API_VERSION,
            "plugin_id": self.plugin_id,
            "renderer_version": self.renderer_version,
            "pages": [dict(page) for page in self.pages],
            "scenarios": [scenario.to_document() for scenario in self.scenarios],
            "simulation": self.simulation,
            "plot_views": [view.to_document() for view in self.plot_views],
        }
