"""The plot wrapper (I2a §3.3): host-side composition and decimation.

Every declared plot composes through the package's own exported plot
machinery (:func:`benchweave_ui_html.plot.compose_plot` over the projected
``PlotView``) — the host writes no second copy of the slot/axis/hint
vocabulary. The samples are the session's bounded observation ring
(host-observed values, nothing fabricated), decimated min/max-per-column
HOST-SIDE per #310's ruling; the acquisition disclosure therefore derives
from the decimation output, never caller-supplied (G1b fold M1's rule).
The decimated columns ride in a ``application/json`` block keyed to the
figure — data, CSP-safe — and the vendored uPlot hydrator draws them.

Digital lanes compose through the package's lanes module the same way
(:func:`benchweave_ui_html.lanes.compose_lanes` + ``partials.render_lanes``
over a ``LanesDeclaration`` projected from the view): lane rows, bus cells,
decoder spans and the acquisition furniture are the package's bytes. Preview
acquires no capture data (that is the preview fixtures train's work), so the
declaration is declaration-only: ``acquired=0``, no states, no events — the
package's own "Acquired 0 samples · plotted 0" line is the one shown.

No plugin-supplied plot options enter anywhere: the wrapper is closed.
The manifest's channel hints are the only plugin input, and each branch
resolves exactly what it renders: the scalar branch flows hints through
the package's own hint resolution (colour role, visibility per channel);
the lanes branch honors exactly one key — an explicit ``visible: false``
maps to ``LaneSpec.hidden`` and the package renders the hidden lane
(issue #449 fold F1). Every other hint key has no lanes rendering, and
``lane_group.default_collapsed`` and decoder ``settings`` stay unwired —
the refute slate's row-call, recorded here, not an oversight.
"""

from __future__ import annotations

import json
import math
from collections import deque
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from typing import Any, cast
from urllib.parse import quote

from benchweave_ui_html.decimate import LaneState
from benchweave_ui_html.lanes import (
    Cursor,
    DecoderEvent,
    LanesDeclaration,
    LaneSpec,
    compose_lanes,
)
from benchweave_ui_html.plot import ChannelHint, TraceSpec, compose_plot

from benchweave_sdk.preview_models import PlotView, PreviewCapture

#: Per-parameter sample cap — a presentation bound (the ring is host state
#: for the live page, not a capture store; retained observations belong to
#: the gateway). Deliberately not a commissioned envelope (A02 posture:
#: this bounds memory, not safety).
RING_CAP = 4096


class NonPositiveSampleRate(ValueError):
    """The declaration's sample rate cannot survive composition (<= 0;
    fold F7 — the composer divides by it, so it never forwards)."""


class CaptureInvariantRefused(ValueError):
    """The declaration breaches a windower invariant (fold F8: a states-
    length unequal to ``acquired`` would silently re-grid the draw)."""


class PreviewCaptureShapeRefused(ValueError):
    """A fixture capture does not match the view it binds (issue #449 slice
    2): a declared channel lane with no captured states, a bus-group member
    with no channel source, or decoder events under an ambiguous decoder-lane
    count. Refused loudly — an omitted member never becomes a captured-empty
    lane."""

#: The decimation column budget: the host decimates to a bounded column
#: count before the payload leaves the server (#310's ruling — host-side
#: min/max decimation regardless of renderer). The client draws the
#: columns at its own resolution.
PLOT_COLUMNS = 600

#: The x axis is the acquisition clock (the receipt-time variable the
#: scaffold's own example plot declares, in seconds).
X_UNIT = "s"


@dataclass(frozen=True)
class ObservationRing:
    """A bounded per-parameter ring of ``(monotonic_ms, value)`` samples.

    Host-observed values only — every entry comes from a successful
    ``parameter_read``. Only finite numeric values feed a numeric plot;
    absent (``None``), boolean and string values are not observations of
    a numeric axis and are not recorded.
    """

    cap: int = RING_CAP
    _samples: dict[str, deque[tuple[float, float]]] = field(
        init=False, default_factory=dict, repr=False
    )

    def __post_init__(self) -> None:
        if self.cap <= 0:
            raise ValueError("the observation ring cap must be positive")

    def record(self, parameter: str, monotonic_ms: float, value: Any) -> None:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return
        if not math.isfinite(float(value)) or not math.isfinite(monotonic_ms):
            return
        ring = self._samples.setdefault(parameter, deque(maxlen=self.cap))
        ring.append((float(monotonic_ms), float(value)))

    def clear(self) -> None:
        """Drop every sample. A reload resets the ring: the previous
        plugin version's observations are not the new version's data, and
        plotting them would launder one version's samples into another's
        axes."""
        self._samples.clear()

    def snapshot(self, parameter: str) -> list[tuple[float, float]]:
        """The parameter's samples in acquisition order (oldest first)."""
        return list(self._samples.get(parameter, ()))


def decimate_minmax(
    points: list[tuple[float, float]], *, columns: int
) -> list[tuple[float, float]]:
    """Min/max per column, x-ordered: every drawn column carries its own
    minimum and maximum, so an interior spike survives any reduction
    (#310's ruling — the edge-preserving shape for time series).

    At or below the column budget this is the identity (no reduction, no
    disclosure owed). The output count is bounded by ``2 * columns``.
    """
    if columns < 1:
        raise ValueError("the decimation column budget must be positive")
    if len(points) <= columns:
        return list(points)
    first_x = points[0][0]
    last_x = points[-1][0]
    if last_x <= first_x:
        return [min(points, key=lambda point: point[1]), max(points, key=lambda p: p[1])]
    width = (last_x - first_x) / columns
    reduced: list[tuple[float, float]] = []
    column: list[tuple[float, float]] = []
    current = 0

    def flush() -> None:
        if not column:
            return
        # Ties resolve to the FIRST minimum and the LAST maximum, so a
        # multi-point column of equal values keeps its x-extent instead of
        # collapsing onto its first point.
        low = min(column, key=lambda point: point[1])
        high = max(reversed(column), key=lambda point: point[1])
        if low == high:
            # A single-point column emits ONE point (fold 3): emitting its
            # min and max twice inflated the drawn count past the acquired
            # count - a duplicated wire payload and a disclosure the
            # package's drawn>=acquired rule then skipped.
            reduced.append(low)
            return
        pair = [low, high] if low[0] <= high[0] else [high, low]
        reduced.extend(pair)

    for point in points:
        index = min(columns - 1, int((point[0] - first_x) / width))
        if index != current:
            flush()
            column = []
            current = index
        column.append(point)
    flush()
    return reduced


@dataclass(frozen=True)
class PlotRender:
    """One composed plot's server-side output."""

    html: str
    json: str


def compose_page_plot(
    view: PlotView,
    ring: ObservationRing,
    capture: PreviewCapture | None = None,
) -> PlotRender:
    """Compose one ``PlotView`` into the rendered figure and its payload.

    The figure is the package's own ``render_plot(compose_plot(...))``
    output; the payload is the decimated columns per channel, keyed to the
    figure's wrapper. Digital lanes delegate to the package's lanes module
    (no payload: the figure is semantic HTML, no canvas to hydrate), fed by
    the fixture capture for the view's binding when one exists (issue #449
    slice 2; a dataset binding with no capture keeps declared structure).
    """
    from benchweave_ui_html.partials import render_plot

    if view.kind == "digital_lanes":
        return PlotRender(html=plot_lanes_html(view, capture), json="")
    hints = {
        channel.variable_id: ChannelHint(
            color_role=channel.color_role,
            # An OMITTED manifest visibility key is not a hide request: the
            # projected ``PlotChannel.visible`` is None for hints that only
            # carry a colour role, and ``ChannelHint(visible=None)`` computes
            # ``hidden = not None`` — hiding every hinted channel (fold 1:
            # the unmodified scaffold rendered its one channel "hidden by
            # presentation preference"). Default the omission to VISIBLE;
            # an explicit ``visible: false`` keeps hiding.
            visible=True if channel.visible is None else channel.visible,
        )
        for channel in view.channels
        if channel.color_role is not None or channel.visible is not None
    }
    samples = ring.snapshot(view.binding_id)
    reduced = decimate_minmax(samples, columns=PLOT_COLUMNS)
    if samples:
        origin = samples[0][0]
        x_values = [(x - origin) / 1000.0 for x, _ in reduced]
        y_values = [value for _, value in reduced]
    else:
        x_values, y_values = [], []
    channels_payload = [
        {"id": view.channels[0].variable_id if view.channels else "value",
         "x": x_values, "y": y_values}
    ]
    traces = tuple(
        TraceSpec(
            channel_id=channel.variable_id,
            unit=str(channel.unit or ""),
            samples=tuple(y_values) if index == 0 else (),
            acquired=len(samples) if index == 0 else None,
        )
        for index, channel in enumerate(view.channels)
    )
    composed = compose_plot(
        title=view.title,
        description=(
            f"{view.title}: {view.kind} over {view.binding_id}; "
            "1 plotted channel from host-observed reads"
            + (
                f"; {len(view.channels) - 1} declared channel(s) have no "
                "host data path yet (capture data is I3's)"
                if len(view.channels) > 1
                else ""
            )
        ),
        traces=traces,
        hints=hints,
    )
    payload = {"channels": channels_payload, "x_unit": view.x.unit or X_UNIT}
    html = render_plot(composed)
    if len(samples) >= ring.cap:
        # The package's disclosure row says "Acquired {n}" - but at the cap
        # n is the RETAINED count, not everything ever acquired (the ring
        # dropped the oldest to get here). The retention window is
        # disclosed beside the figure (fold 3: the wording must not claim
        # more than the window).
        html += (
            '\n<p class="bw-plot-retention" role="status">The host retains '
            f"the most recent {ring.cap} samples of this parameter.</p>"
        )
    return PlotRender(html=html, json=json.dumps(payload))


def _lane_states(states: str) -> tuple[LaneState, ...]:
    """One capture state string over the ``LaneState`` alphabet (the 0.2.1
    schema already refused any other character) in the composer's tuple form."""
    return tuple(cast(LaneState, character) for character in states)


def _capture_channel_states(
    capture: PreviewCapture,
) -> dict[str, tuple[LaneState, ...]]:
    return {lane.channel: _lane_states(lane.states) for lane in capture.lanes}


def build_lanes_declaration(
    view: PlotView, capture: PreviewCapture | None = None
) -> LanesDeclaration:
    """The projected view -> the package's declaration (issue #449 slices 1-2).

    Lane specs in declared order: channel lanes from ``view.channels`` — an
    explicit ``visible: false`` channel hint hides its lane (the package
    renders ``data-hidden``; an omitted hint is not a hide request) — group
    lanes from ``view.lane_groups`` (members and radix), decoder lanes from
    ``view.decoder_lanes`` (first declared source channel).

    Without a capture the declaration is declaration-only (``acquired=0``, no
    states, no events): a dataset binding with no capture block keeps
    rendering declared structure. With a capture (issue #449 slice 2) the
    binding's channel states, sample count, optional rate, trigger, cursors
    and decoder events ride the declaration. Every declared channel lane must
    have its captured states — an omitted member never becomes a captured-
    empty lane. The lane index is the declared position (the package's lane
    identity — never renumbered).
    """
    channel_states = _capture_channel_states(capture) if capture is not None else {}
    decoder_lanes = view.decoder_lanes
    if capture is not None and capture.decoder_events and len(decoder_lanes) != 1:
        raise PreviewCaptureShapeRefused(
            f"preview_capture_decoder_ambiguous: {capture.binding_id}: "
            f"{len(decoder_lanes)} decoder lanes for "
            f"{len(capture.decoder_events)} decoder events (decoder events "
            "attach to exactly one decoder lane)"
        )
    lanes: list[LaneSpec] = []
    index = 0
    for channel in view.channels:
        if capture is not None:
            states = channel_states.get(channel.variable_id)
            if states is None:
                raise PreviewCaptureShapeRefused(
                    f"preview_capture_lane_missing: {capture.binding_id}: "
                    f"channel {channel.variable_id}"
                )
        else:
            states = ()
        # The hint's visibility rides the spec (fold F1): an explicit
        # ``visible: false`` hides the lane — the package renders
        # ``data-hidden`` plus its hidden marker — and an OMITTED hint is
        # not a hide request (the scalar branch's own default, fold 1).
        lanes.append(
            LaneSpec(
                index=index,
                kind="channel",
                label=channel.label,
                states=states,
                hidden=channel.visible is False,
            )
        )
        index += 1
    for group in view.lane_groups:
        members = tuple(str(member) for member in group["member_ids"])
        lanes.append(
            LaneSpec(
                index=index,
                kind="group",
                label=str(group.get("label") or group["id"]),
                members=members,
                bit_width=len(members),
                radix=group.get("radix", "hex"),
            )
        )
        index += 1
    for decoder in decoder_lanes:
        events = (
            tuple(
                DecoderEvent(event.start_s, event.end_s, event.payload)
                for event in capture.decoder_events
            )
            if capture is not None
            else ()
        )
        lanes.append(
            LaneSpec(
                index=index,
                kind="decoder",
                label=str(decoder.get("label") or decoder["id"]),
                source_channel=str(decoder["source_channel_ids"][0]),
                events=events,
            )
        )
        index += 1
    if capture is not None:
        description = (
            f"{view.title}: preview capture from fixture {capture.binding_id}."
        )
        acquired = capture.samples
        rate = capture.sample_rate_hz
        trigger = capture.trigger_s
        cursors = tuple(
            Cursor(cursor.position_s, cursor.label) for cursor in capture.cursors
        )
    else:
        description = (
            f"{view.title}: the declared capture structure; "
            "no capture data is acquired in preview."
        )
        acquired = 0
        rate = None
        trigger = None
        cursors = ()
    return LanesDeclaration(
        title=view.title,
        description=description,
        lanes=tuple(lanes),
        acquired=acquired,
        columns=PLOT_COLUMNS,
        axis_label=view.x.label,
        axis_unit="s",
        sample_rate_hz=rate,
        trigger_s=trigger,
        cursors=cursors,
    )


def lanes_source(
    view: PlotView, capture: PreviewCapture | None = None
) -> tuple[LanesDeclaration, dict[str, tuple[LaneState, ...]]]:
    """The page's lanes capture source (issue #449 slice 3's seam, fed by
    slice 2's fixture captures).

    Returns the composer's two inputs — the declaration and the bus-group
    member states. Without a capture the declaration is declaration-only with
    EMPTY member sequences: a dataset binding with no capture block keeps
    rendering declared structure. With a capture the channel states drive
    both the channel lanes and the bus cells: a bus-group member is sourced
    from the capture channel of the same id, so an omitted member refuses
    loudly rather than rendering an empty bus.

    The bus-cell walk needs every declared member present in
    ``member_states`` (the package raises on a missing member even when the
    sequence is empty), so without a capture each member binds an EMPTY
    sequence: no samples, no cells — the package's empty path.
    """
    declaration = build_lanes_declaration(view, capture)
    if capture is None:
        member_states: dict[str, tuple[LaneState, ...]] = {
            str(member): ()
            for group in view.lane_groups
            for member in group["member_ids"]
        }
        return declaration, member_states
    channel_states = _capture_channel_states(capture)
    member_states = {}
    for group in view.lane_groups:
        for member in group["member_ids"]:
            key = str(member)
            states = channel_states.get(key)
            if states is None:
                raise PreviewCaptureShapeRefused(
                    f"preview_capture_member_missing: {capture.binding_id}: "
                    f"member {key}"
                )
            member_states[key] = states
    return declaration, member_states


def plot_lanes_html(view: PlotView, capture: PreviewCapture | None = None) -> str:
    """The package's lanes figure for one declared digital-lanes view.

    Composition runs through :func:`benchweave_ui_html.lanes.compose_lanes`
    and the package's ``render_lanes`` partial — the host authors no lane
    markup.
    """
    from benchweave_ui_html.partials import render_lanes

    declaration, member_states = lanes_source(view, capture)
    return render_lanes(compose_lanes(declaration, member_states))


def window_lanes_capture(
    declaration: LanesDeclaration,
    member_states: Mapping[str, Sequence[LaneState]],
    first: int,
    last: int,
) -> tuple[LanesDeclaration, dict[str, tuple[LaneState, ...]]]:
    """The windowed recomposition of one lanes capture (issue #449 slice 3,
    design §3.3): zoom and scroll are VIEWPORT state over composed columns.

    ``first``/``last`` are ABSOLUTE SAMPLE INDICES into the capture — the
    composer's native grid (``reduce_lane`` partitions sample indices;
    ``LaneSegment.first/last`` are sample indices) and the only unit
    addressable both with and without a declared rate (the composer's
    seconds form, ``round(t * (rate or 0.0))``, degenerates without one).
    The half-open window ``[first, last)`` clamps into ``[0, acquired)``; a
    window that clamps empty raises ``ValueError`` — an empty figure would
    launder an empty window as a rendered capture.

    Recomposition slices the channel states and the bus members to the
    window, resets ``acquired`` to the window's count and the column budget
    to ``min(columns, window)`` — the acquisition line's TEXT therefore
    reports the windowed counts (the ``data-bw-plotted`` attribute carries
    the package's requested budget, ``declaration.columns``, not the drawn
    count; the attribute's own behavior is an upstream ui-html carrier) —
    and discloses the absolute span on the axis label
    (``· samples first–last-1``), because every drawn position is now
    window-relative and an undisclosed offset would launder it.

    The capture's annotations rebase, never duplicate: in-window trigger and
    cursor markers shift to ``sample - first`` (the composer's own
    seconds→samples round-trip absorbs the float slop), out-of-window
    markers drop rather than render off the shown range, and decoder events
    shift by the window offset in seconds (never quantized to samples). A
    declaration without a rate has no honest seconds↔samples mapping, so
    its trigger/cursors drop instead of pinning to the window start; its
    decoder events were never renderable (the composer awaits a rate) and
    pass through untouched.
    """
    first = max(0, first)
    last = min(declaration.acquired, last)
    if first >= last:
        raise ValueError(
            f"empty window [{first}, {last}) over {declaration.acquired} acquired samples"
        )
    for spec in declaration.lanes:
        if spec.kind == "channel" and len(spec.states) != declaration.acquired:
            raise CaptureInvariantRefused(
                f"lane {spec.index} declares {len(spec.states)} states for "
                f"{declaration.acquired} acquired samples"
            )
    for member, sequence in member_states.items():
        if len(sequence) != declaration.acquired:
            raise CaptureInvariantRefused(
                f"member {member} declares {len(sequence)} states for "
                f"{declaration.acquired} acquired samples"
            )
    rate = declaration.sample_rate_hz
    window_samples = last - first
    lanes: list[LaneSpec] = []
    for spec in declaration.lanes:
        if spec.kind == "channel":
            lanes.append(replace(spec, states=tuple(spec.states[first:last])))
        elif spec.kind == "decoder" and rate:
            offset_s = first / rate
            window_s = window_samples / rate
            kept_events = []
            for event in spec.events:
                start = event.start_s - offset_s
                end = event.end_s - offset_s
                # The gate judges the SHIFTED values with the composer's own
                # overlap semantics (fold F4): a zero-width point renders its
                # min-mark when the point lies IN the window; a non-zero-width
                # event survives unless fully outside. No seconds-domain
                # rounding (fold F5) — the shift is float subtraction and the
                # composer's clip consumes the shifted extent directly.
                if start == end:
                    if not 0.0 <= start < window_s:
                        continue
                elif end <= 0.0 or start >= window_s:
                    continue
                kept_events.append(replace(event, start_s=start, end_s=end))
            lanes.append(replace(spec, events=tuple(kept_events)))
        else:
            lanes.append(spec)  # bus groups: states ride member_states
    states = {
        str(name): tuple(sequence[first:last])
        for name, sequence in member_states.items()
    }

    trigger_s = declaration.trigger_s
    cursors = declaration.cursors
    if rate:
        rate_hz = rate  # non-optional binding for the helpers below

        def _in_window(position_s: float) -> int | None:
            sample = round(position_s * rate_hz)
            return sample if first <= sample < last else None

        def _rebased(sample: int) -> float:
            # Sample-domain rebase (fold F5): the seconds value exists only
            # for the composer's own seconds→samples round-trip, which
            # recovers the exact integer — no seconds-domain rounding
            # (round(..., 9) quantized sub-nanosecond positions to zero at
            # high rates, F5's RED table).
            return (sample - first) / rate_hz

        if trigger_s is not None:
            sample = _in_window(trigger_s)
            trigger_s = None if sample is None else _rebased(sample)
        kept: list[Cursor] = []
        for cursor in cursors:
            sample = _in_window(cursor.position_s)
            if sample is not None:
                kept.append(replace(cursor, position_s=_rebased(sample)))
        cursors = tuple(kept)
    else:
        trigger_s = None
        cursors = ()

    return (
        replace(
            declaration,
            lanes=tuple(lanes),
            acquired=window_samples,
            columns=min(declaration.columns, window_samples),
            axis_label=(
                f"{declaration.axis_label} · samples {first}–{last - 1}"
            ),
            trigger_s=trigger_s,
            cursors=cursors,
        ),
        states,
    )


def lanes_viewport_controls(
    page_id: str, view_id: str, first: int, last: int, acquired: int
) -> list[dict[str, str]]:
    """The viewport toolbar for one window (issue #449 slice 3): server-
    computed GET URLs the block's buttons swap through. Every URL's window
    is clamped HERE, server-side — the client carries no window state (a
    poll could not wipe it, but it could also drift stale); the swapped
    block re-renders with the new window's own controls.

    ``◀``/``▶`` shift by half the window, size-preserving, clamped into the
    capture; ``Zoom ×½`` halves the window around its centre; ``Full``
    resets (no parameters). The ◀/Zoom/▶ controls are omitted when their
    action is a no-op; ``Full`` always renders (an explicit reset is
    meaningful even on the full view), and the whole toolbar is empty over
    a capture nothing can navigate (``acquired == 0``).
    """
    if acquired <= 0:
        return []
    size = last - first
    step = max(1, size // 2)
    # Schema-legal ids may contain "/" (fold F10): percent-encode them into
    # the toolbar URLs (safe='') — the single-segment route decodes back.
    base = f"/pages/{page_id}/lanes/{quote(str(view_id), safe='')}"

    def _shifted(delta: int) -> tuple[int, int]:
        new_first = first + delta
        new_last = last + delta
        if new_first < 0:
            new_last -= new_first
            new_first = 0
        if new_last > acquired:
            new_first -= new_last - acquired
            new_last = acquired
        return new_first, new_last

    controls: list[dict[str, str]] = []
    if first > 0:
        shift_first, shift_last = _shifted(-step)
        controls.append(
            {"label": "◀", "url": f"{base}?from={shift_first}&to={shift_last}"}
        )
    controls.append({"label": "Full", "url": base})
    half = size // 4
    if size >= 4 and last - half - (first + half) >= 2:
        controls.append(
            {
                "label": "Zoom ×½",
                "url": f"{base}?from={first + half}&to={last - half}",
            }
        )
    if last < acquired:
        shift_first, shift_last = _shifted(step)
        controls.append(
            {"label": "▶", "url": f"{base}?from={shift_first}&to={shift_last}"}
        )
    return controls


def plot_host_html(view: PlotView, ring: ObservationRing) -> str:
    """The wrapper the hydrator keys on: the figure plus its JSON block."""
    render = compose_page_plot(view, ring)
    slug = "".join(
        character if character.isalnum() else "-" for character in view.title.lower()
    )
    return (
        f'<div class="bw-plot-host" data-bw-plot-host data-bw-plot-slug="{slug}">\n'
        f"{render.html}\n"
        f'<script type="application/json" data-bw-plot-data>{render.json}</script>\n'
        "</div>"
    )
