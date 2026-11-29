"""The ``benchweave-sdk-server`` CLI: serve and the stdio MCP entry.

``serve`` validates the plugin's descriptor and presentation documents
BEFORE binding any port (SW-05 — refusal text carries the SDK's diagnostics
under a ``standalone_plugin_invalid:`` prefix), reuses the SDK preview
server's listener rules verbatim (loopback default, wildcard refused,
non-loopback only with ``--allow-network`` plus a warning — NFR-S1), and
constructs the COMPLETE guard set unconditionally. The per-launch bearer
token is printed with the URL. ``mcp`` runs the same MCP server over stdio
with no HTTP listener and no HTTP guard material (NFR-S4).

On an install without the ``[server]`` extra, both commands refuse before
any work with ``benchweave_sdk_server_extras_missing:`` and exit 2 (the
R-9 shim pattern: Python extras cannot gate console scripts, so the
default install's entry point degrades honestly instead of tracebacking).
"""

from __future__ import annotations

import contextlib
import json
import os
import sys
from pathlib import Path
from typing import TYPE_CHECKING, Any, NoReturn

import click

from benchweave_sdk import __version__

from .env_file import (
    ENV_FILE_HAND_NAMED_KEYS,
    EnvFileError,
    load_env_file,
    serve_env_file_keys,
)
from .seam import StandaloneSeam
from .session import (
    LoadedPlugin,
    PluginLoadError,
    load_plugin_project,
)

if TYPE_CHECKING:
    from .scenarios import ScenarioSelection

#: What a default (no-extra) install hears from serve/mcp/preview-ui: the
#: prefixed error names the install command (the R-9 shim pattern, exit 2).
def _scenario_ids() -> tuple[str, ...]:
    """The nine scenario ids, for the CLI's choice set (lazy import — the
    cli module stays importable on a default install)."""
    from .scenarios import SCENARIOS

    return tuple(row.id for row in SCENARIOS)


_EXTRAS_MESSAGE = (
    "benchweave_sdk_server_extras_missing: install 'benchweave-sdk[server]' "
    "for the serve, mcp and preview-ui commands"
)


def _require_server_extra(exc: ImportError) -> NoReturn:
    """Refuse on a missing extra: message, exit 2, never a traceback."""
    click.echo(_EXTRAS_MESSAGE, err=True)
    raise SystemExit(2) from exc


def _load(project: Path) -> LoadedPlugin:
    try:
        return load_plugin_project(project)
    except PluginLoadError as exc:
        click.echo(str(exc), err=True)
        raise SystemExit(2) from exc


def _deliver_operator_action_token(
    root_argument: Path | None, token: str, host: str, port: int
) -> Path | None:
    """Write the per-launch operator action token under the capture-root
    family (explicit argument over ``BENCHWEAVE_CAPTURE_DIR`` over
    ``captures/`` under the working directory — Decision 9's precedence,
    the state-file family the bindings document already follows).

    The banner already carries the token, so this second out-of-band
    channel DEGRADES, never blocks: a root that refuses to resolve or a
    write that fails warns on stderr and serve continues (the capture
    library itself stays lazy — this file is not a capture, takes no
    library lock, and the root tolerates root-level files)."""
    from benchweave_sdk.capture import capture_root

    try:
        root = capture_root(root_argument)
        root.mkdir(parents=True, exist_ok=True)
        path = root / "operator-action-token.json"
        path.write_text(
            json.dumps(
                {
                    "pid": os.getpid(),
                    "operator_action_token": token,
                    "url": f"http://{host}:{port}/?operator_action={token}",
                },
                indent=2,
                sort_keys=True,
            ),
            encoding="utf-8",
        )
        return path
    except (OSError, ValueError) as exc:
        click.echo(
            f"warning: the operator action token file was not written: {exc}",
            err=True,
        )
        return None


def _retention_for(retention_rules: Path | None) -> Any:
    """Resolve the retention configuration both launch surfaces share
    (I3c): an absent flag arms the RULED DEFAULTS (Q13, ruled 2026-10-07 —
    mcp captures kept 30 days unless pinned, ui and rest kept until
    deleted, the quota warning at 80% of a configured byte quota); a
    document is validated and composed ON TOP of them (additive — the
    ruling's composition). Any refusal exits 2 with the STD-4 prefix
    before work starts."""
    from .retention import effective_config, load_config

    # Both paths share the refusal mapping (the refute fold's row 1): a
    # corrupt packaged document on the NO-flag path must exit 2 with the
    # one-line STD-4 refusal exactly as a malformed custom document does —
    # never an uncaught ValueError traceback (exit 1).
    try:
        if retention_rules is None:
            return effective_config(None)
        return effective_config(load_config(retention_rules))
    except ValueError as exc:
        click.echo(str(exc), err=True)
        raise SystemExit(2) from exc


def _seam(session: Any, **kwargs: Any) -> StandaloneSeam:
    """Construct the seam, mapping a construction-time contract refusal
    (the ``profile_contract_*:`` family and the action-budget check —
    issue #589 §3.1/§3.2) to this module's message-and-exit-2 load-check
    shape, never a traceback."""
    try:
        return StandaloneSeam(session, **kwargs)
    except ValueError as exc:
        click.echo(str(exc), err=True)
        raise SystemExit(2) from exc


def _build_seam(
    project: Path,
    *,
    transport: str = "mock",
    scenario: str | None = None,
    unattended: bool = False,
    device: str | None = None,
    open_port: Any = None,
    driver_factory: Any = None,
    driver_hooks: Any = None,
    capture_root: Any = None,
    bindings: Path | None = None,
    serial_hooks: Any = None,
    retention: Any | None = None,
    replay: Path | None = None,
    record: Path | None = None,
) -> tuple[StandaloneSeam, ScenarioSelection | None]:
    """Compose the seam over one transport (§4.1's composition step).

    Transport selection happens HERE and nowhere else: the factory bound
    below is the transport's whole expression, and nothing server-side —
    the seam, the routes, the templates — knows or cares which one it is.
    A scenario selection is refused on any transport but the mock
    (scenarios do not exist on real hardware, the banner rule's sibling)
    and returns the mutable selection the device page can switch. The
    session factories read the CURRENT plugin at connect time (the
    late-bound ``mock_plugin_session`` shape) so a reload's reconnect
    speaks the new plugin's own script; scenario mode additionally hands
    the seam the scenario wrapper so a reload re-binds the scenario
    adapter over the reloaded project. The serial branch composes ONE
    ``SerialEndpoint`` (issue #385 §1.4) shared by the session factory and
    the seam, and opens the binding store HERE — a malformed
    ``device-bindings.json`` refuses serve construction with the prefixed
    message and exit 2, never a mid-request traceback. ``--device`` is the
    headless/scripted CONSTANT endpoint (the binding bypass, §1.6);
    without it the endpoint is binding-backed and the host serves
    binding-pending until the operator picks. ``serial_hooks`` is the
    test-injection axis for discovery + resolution enumeration (the
    ``open_port`` sibling). The replay branch (#564) parses and validates
    the journal HERE — a refused journal is a typed ``replay_journal_*:``
    exit 2 before any port binds, and the frozen parse serves every
    connection after it.
    """
    from .scenarios import (
        ScenarioSelection,
        scenario_session,
        wrap_scenario_plugin,
    )
    from .serial import SerialEndpoint, serial_plugin_session
    from .session import mock_plugin_session

    plugin = _load(project)
    if scenario is not None:
        if transport != "mock":
            click.echo(
                "standalone_scenario_mock_only: scenarios exist on the mock "
                "transport; serve real hardware without --scenario",
                err=True,
            )
            raise SystemExit(2)
        selection = ScenarioSelection(scenario)
        return (
            _seam(
                scenario_session(plugin, selection),
                transport_kind="mock",
                unattended=unattended,
                reload_wrapper=wrap_scenario_plugin,
                capture_root=capture_root,
                retention=retention,
            ),
            selection,
        )
    # Flag-agreement guards run BEFORE any transport branch builds (the
    # refute fold's F2: the serial branch returned ahead of these checks, so
    # ``--transport serial --replay`` silently ignored the journal and served
    # LIVE hardware, and the replay branch returned ahead of the --bindings
    # and --device checks, silently ignoring both). A flag disagreement
    # refuses — it never resolves toward the live device, and no flag is
    # silently dropped on any transport.
    if replay is not None and transport != "replay":
        # One flag one meaning (the --device precedent's family): the
        # journal names the replay transport's recording.
        click.echo(
            "standalone_transport_replay_flag: --replay applies only to "
            "--transport replay",
            err=True,
        )
        raise SystemExit(2)
    if transport == "replay" and replay is None:
        click.echo(
            "standalone_transport_replay_journal: --transport replay needs "
            "--replay <journal.json> (the recorded capture it serves)",
            err=True,
        )
        raise SystemExit(2)
    if device is not None and transport not in ("serial", "ftdi"):
        # One flag one meaning (maintainer ruling 2, issue #568): --device
        # names the constant endpoint of a LIVE transport — a port path on
        # serial, an FTDI URL on ftdi. The guard row is AMENDED (the
        # serial-only wording retired with the second live transport), not
        # duplicated.
        click.echo(
            "standalone_transport_device_live_only: --device applies only to "
            "a live transport (--transport serial or --transport ftdi)",
            err=True,
        )
        raise SystemExit(2)
    if bindings is not None and transport not in ("serial", "ftdi"):
        # drift-2 (review fold): --bindings names the live transports'
        # binding document; on any other transport it is not silently
        # ignored. Widened to ftdi by row a (issue #568).
        click.echo(
            "standalone_transport_bindings_live_only: --bindings applies only "
            "to a live transport (--transport serial or --transport ftdi)",
            err=True,
        )
        raise SystemExit(2)
    if record is not None and transport != "ftdi":
        # Row b (owner directive 2026-10-28): --record names the ftdi
        # transport's live journal recording — meaningless on the mock,
        # and the serial and replay transports do not serve provider
        # kinds to record. One flag one meaning, the --device family.
        click.echo(
            "standalone_transport_record_ftdi_only: --record applies only to "
            "--transport ftdi (it records the live provider session as a "
            "replay journal)",
            err=True,
        )
        raise SystemExit(2)
    if transport == "serial":
        from .binding import BindingStore, binding_endpoint, bindings_path

        try:
            store = BindingStore.open(bindings_path(bindings))
        except ValueError as exc:
            click.echo(str(exc), err=True)
            raise SystemExit(2) from exc
        hooks = serial_hooks
        # ONE enumeration callable serves both masters in both forms: the
        # binding-backed resolver (below) and the mint-time serial
        # recording (serial_plugin_session) — the discovery short-circuit's
        # reconciliation reads what the factory noted, so the CLI's two
        # forms arm it equally (trust-2).
        if hooks is not None:
            enumerate_ports = hooks.enumerate_ports
        else:
            from .serial import _pyserial_enumerate

            enumerate_ports = _pyserial_enumerate
        if device:
            # The --device form is the constant endpoint (the binding
            # bypass, §1.6): the store is loaded and validated but never
            # consulted for resolution, and never modified.
            endpoint = SerialEndpoint(device)
        else:
            # F-385-2 (adopted): serve starts BINDING-PENDING — the
            # refusal moved to connect time (``binding_absent``) so the UI
            # can render the pick; a stored binding resolves straight away.
            endpoint = SerialEndpoint(
                binding_endpoint(
                    store, plugin.package, plugin.device_id, enumerate_ports
                )
            )
        return (
            _seam(
                serial_plugin_session(
                    plugin,
                    endpoint,
                    open_port=open_port,
                    capture_root=capture_root,
                    enumerate_ports=enumerate_ports,
                ),
                transport_kind="serial",
                unattended=unattended,
                serial_ports=hooks,
                # The no-re-probe clause (I3 §3.3, issue #389) now flows
                # from the endpoint's last_resolution — the path the live
                # session actually opened. Alias spellings of the same
                # physical port (cu vs tty, by-id symlinks) are matched by
                # node equivalence at discovery (#392), not byte equality.
                serial_endpoint=endpoint,
                bindings=store,
                capture_root=capture_root,
                retention=retention,
            ),
            None,
        )
    if transport == "replay":
        from .replay import replay_plugin_session

        # The hoisted agreement guards proved the journal is present; the
        # assert is the type-level narrowing for that proof.
        assert replay is not None
        try:
            # Fail fast: the journal, its provider triple against the
            # plugin's pin, and every row validate BEFORE the seam exists —
            # a refused recording never serves (issue #564's load-time rule).
            session = replay_plugin_session(plugin, replay, capture_root=capture_root)
        except ValueError as exc:
            click.echo(str(exc), err=True)
            raise SystemExit(2) from exc
        return (
            _seam(
                session,
                transport_kind="replay",
                unattended=unattended,
                capture_root=capture_root,
                retention=retention,
            ),
            None,
        )
    if transport == "ftdi":
        from .binding import BindingStore, binding_endpoint, bindings_path
        from .ftdi import (
            FtdiDeviceHooks,
            FtdiEndpoint,
            default_ftdi_hooks,
            ftdi_plugin_session,
            verify_ftdi_plugin,
        )

        try:
            # Fail fast (the journal precedent): the pin, the feature gate,
            # the grammar probe and the pyftdi backend all verify BEFORE
            # the seam exists — a refused plugin or a missing backend never
            # binds a port.
            verify_ftdi_plugin(plugin)
        except (ValueError, RuntimeError) as exc:
            click.echo(str(exc), err=True)
            raise SystemExit(2) from exc
        # The endpoint lifecycle (row a, the serial lane's shape one
        # transport over): --device is the headless CONSTANT endpoint; a
        # serve without it starts BINDING-PENDING over the same store, and
        # the UI drives the scan-and-pick. The binding document is opened
        # and validated HERE (a malformed document refuses construction).
        try:
            store = BindingStore.open(bindings_path(bindings))
        except ValueError as exc:
            click.echo(str(exc), err=True)
            raise SystemExit(2) from exc
        base_hooks = driver_hooks or default_ftdi_hooks()

        def open_resolved(resolved_url: str) -> Any:
            if driver_factory is not None:
                return driver_factory(resolved_url)
            return base_hooks.open_url(resolved_url)

        # A factory reaches the session only when this seam injects a driver:
        # a caller's factory, or hooks. Either is an injection by presence,
        # so hooks whose open is the real one still read as injected. A
        # production serve injects neither, so its connections open through
        # the default driver and take the full verifier on every connection.
        # The rehearsal marker is independent of this check (#678, below).
        injected = driver_factory is not None or driver_hooks is not None

        effective_hooks = FtdiDeviceHooks(
            enumerate_urls=base_hooks.enumerate_urls,
            open_url=open_resolved,
        )
        if device:
            # The --device form is the constant endpoint (the binding
            # bypass): the store is loaded and validated but never
            # consulted for resolution.
            endpoint_any: Any = FtdiEndpoint(device)
        else:
            # F-385-2's shape: serve starts BINDING-PENDING — the refusal
            # moved to connect time so the UI can render the pick.
            endpoint_any = FtdiEndpoint(
                binding_endpoint(
                    store,
                    plugin.package,
                    plugin.device_id,
                    lambda: [],
                    enumerate_urls=base_hooks.enumerate_urls,
                )
            )
        ftdi_session = ftdi_plugin_session(
            plugin,
            endpoint_any,
            driver_factory=open_resolved if injected else None,
            capture_root=capture_root,
            record_path=record,
        )
        # ADR 0001 (#678): every FTDI session the CLI constructs carries the
        # whole rehearsal marker, whatever the injection state — the banner
        # row, host_info.rehearsal and the capture sidecar. The marker is
        # deliberately separate from factory presence, which still selects
        # the opener and the validator above.
        ftdi_session.rehearsal = True
        return (
            _seam(
                ftdi_session,
                transport_kind="ftdi",
                unattended=unattended,
                ftdi_hooks=effective_hooks,
                ftdi_endpoint=endpoint_any,
                bindings=store,
                capture_root=capture_root,
                retention=retention,
            ),
            None,
        )
    return (
        _seam(
            mock_plugin_session(plugin, capture_root=capture_root),
            transport_kind=transport,
            unattended=unattended,
            capture_root=capture_root,
            retention=retention,
        ),
        None,
    )


@click.group()
# PR #90 carry-forward row R4: the explicit derived version follows the
# core precedent (benchweave_sdk.cli) — bare version_option() infers the
# distribution name from the module, and benchweave_sdk_server is never a
# distribution (the host rides benchweave-sdk), so --version crashed with
# RuntimeError on every install shape. Derived, never a literal (the
# zero-literal gate's register discipline); a source checkout answers
# "0.0.0+source" instead of crashing.
@click.version_option(__version__)
def cli() -> None:
    """Standalone BenchWeave host: one process, no gateway."""


@cli.command()
@click.argument("project", type=click.Path(path_type=Path, exists=True))
@click.option("--host", default="127.0.0.1", show_default=True)
@click.option("--port", default=8477, type=click.IntRange(1, 65535), show_default=True)
@click.option("--allow-network", is_flag=True)
@click.option("--no-open", is_flag=True)
@click.option(
    "--transport",
    type=click.Choice(["mock", "serial", "replay", "ftdi"]),
    default="mock",
    show_default=True,
)
@click.option(
    "--replay",
    "replay",
    type=click.Path(path_type=Path, exists=True),
    default=None,
    help=(
        "The recorded journal to serve (replay transport only): the capture "
        "a hardware session recorded, validated against the plugin's pinned "
        "provider contract at startup. The host replays the recorded wire "
        "bytes exactly; a plugin whose builders diverged fails at the first "
        "mismatched row. Refused on other transports."
    ),
)
@click.option(
    "--device",
    default=None,
    help=(
        "The constant endpoint of a live transport. On --transport serial "
        "it is a serial port path; without it a serial host serves "
        "binding-pending until an endpoint is picked in the UI, or a stored "
        "binding resolves. On --transport ftdi it is the device selector, "
        "in either form: 'ftdi://0x0403:0x6001/1' or '0403:6001/1'. The "
        "ids are hexadecimal, with an optional '0x'. A third part names "
        "the device serial ('0403:6001:610042'), the part after '/' is "
        "the interface index counted from 1, and a bare vendor id "
        "('0403') admits any product under it. In the URL form, a third "
        "part that is a bare number of value 255 or less is refused: "
        "pyftdi reads such a part as a device index, not a serial — use "
        "the colon form to name such a serial. Any device remains "
        "openable by an operator-supplied selector; only auto-discovery "
        "is family-scoped. Refused on non-live transports."
    ),
)
@click.option(
    "--record",
    "record",
    type=click.Path(path_type=Path),
    default=None,
    help=(
        "Record the live session as a replay journal (ftdi transport only): "
        "every completed exchange the device made is written to this path as "
        "a #564-format journal at session close, so the bench session "
        "produces replay evidence directly. Refused on other transports."
    ),
)
@click.option(
    "--bindings",
    type=click.Path(path_type=Path),
    default=None,
    help=(
        "The device-bindings document (default: "
        "BENCHWEAVE_STANDALONE_BINDINGS, then device-bindings.json under "
        "the working directory). One row per plugin and connection key; "
        "validated at startup."
    ),
)
@click.option(
    "--capture-root",
    type=click.Path(path_type=Path),
    default=None,
    help="Directory captures publish under (default: BENCHWEAVE_CAPTURE_DIR, "
    "then captures/ under the working directory). One host process per root.",
)
@click.option(
    "--scenario",
    type=click.Choice(_scenario_ids()),
    default=None,
    help="Serve one of the nine baseline states (mock transport only).",
)
@click.option("--authoring", is_flag=True)
@click.option(
    "--unattended",
    is_flag=True,
    help="Waive the reload confirmation for adapter-code changes while a "
    "device is connected (valid only with --authoring; Q11 option 2).",
)
@click.option(
    "--retention-rules",
    type=click.Path(path_type=Path, exists=True),
    default=None,
    help="The retention rules document (JSON): prune rules composed ON TOP "
    "of the shipped defaults, the sweep's orphan grace, the in-host "
    "schedule interval and the storage reserve. Without it the shipped "
    "ruled defaults apply (mcp captures kept 30 days unless pinned; ui and "
    "rest kept until deleted) and the schedule runs daily.",
)
@click.option(
    "--env-file",
    "env_file",
    type=click.Path(path_type=Path, exists=True),
    default=None,
    help=(
        "Load KEY=VALUE lines from this file into the environment, "
        "set-if-not-set, before the host resolves its configuration "
        f"(allowed keys: {', '.join(ENV_FILE_HAND_NAMED_KEYS)}). "
        "Flags and the process environment always win."
    ),
)
@click.option(
    "--supervised",
    "supervised",
    is_flag=True,
    hidden=True,
    help=(
        "INTERNAL (set by `start`): arm the lifecycle surface — write the "
        "pidfile beside the bindings document, deliver the per-launch "
        "tokens to a 0600 sibling file instead of stdout, and answer the "
        "stop doorbell."
    ),
)
def serve(
    project: Path,
    host: str,
    port: int,
    allow_network: bool,
    no_open: bool,
    transport: str,
    replay: Path | None,
    device: str | None,
    record: Path | None,
    bindings: Path | None,
    capture_root: Path | None,
    scenario: str | None,
    authoring: bool,
    unattended: bool,
    retention_rules: Path | None,
    env_file: Path | None,
    supervised: bool,
) -> None:
    """Serve UI, REST and MCP over one plugin project."""
    if env_file is not None:
        # Issue #422 increment 1 — the gateway twin's one standard: bridge
        # the file's allowlisted keys set-if-not-set BEFORE the serve body
        # resolves its configuration (capture_root/bindings_path read the
        # environment inside this command, so the loader must run first).
        # Without the flag, zero filesystem reads change (arm S6).
        try:
            applied = load_env_file(env_file, serve_env_file_keys())
        except EnvFileError as exc:
            click.echo(str(exc), err=True)
            raise SystemExit(2) from exc
        if applied:
            # Key NAMES only, never values (the file may carry credentials).
            click.echo(
                f"benchweave-sdk-server: loaded {env_file} "
                f"(set {', '.join(applied)})",
                err=True,
            )
    if unattended and not authoring:
        raise click.UsageError(
            "--unattended requires --authoring (Q11: it waives an operator gate)"
        )
    # Refuse before any work: a malformed or colliding rules document must
    # not reach a half-armed host (STD-4's prefix carries the reason), and
    # an absent document arms the ruled defaults (Q13, ruled 2026-10-07).
    retention = _retention_for(retention_rules)
    try:
        # All three ride the [server] extra: web and uvicorn directly, and
        # security through starlette's middleware base -- the module-level
        # import set must stay free of every name the extra owns, or the
        # console script dies before click can even print --help (the A-E
        # default-venv arm caught exactly that, through starlette).
        import uvicorn

        from .security import GuardPolicy, new_token, validate_listener
        from .web import build_app
    except ImportError as exc:
        _require_server_extra(exc)

    try:
        validate_listener(host, allow_network)
    except ValueError as exc:
        click.echo(str(exc), err=True)
        raise SystemExit(2) from exc
    if allow_network:
        click.echo(
            f"warning: listening on {host} exposes this bench beyond loopback; "
            "the bearer token below is the only gate.",
            err=True,
        )
    seam, selection = _build_seam(
        project,
        transport=transport,
        scenario=scenario,
        unattended=unattended,
        device=device,
        bindings=bindings,
        capture_root=capture_root,
        retention=retention,
        replay=replay,
        record=record,
    )
    if seam.session.plugin.load_diagnostic is not None:
        # §4.5: the degraded load BINDS (exit 0) with its diagnostic on
        # stderr — the author sees the UI and the reason before the adapter
        # works.
        click.echo(seam.session.plugin.load_diagnostic, err=True)
    policy = GuardPolicy.complete(
        bound_host=host,
        bound_port=port,
        bearer_token=new_token(),
        csrf_token=new_token(),
        operator_action_token=new_token(),
    )
    effective_bindings = _effective_bindings_path(bindings)
    # S2 (the gateway's F2 twin): the stop decision closes live SSE
    # streams through this event so an open /events tab can never hang
    # the drain into the kill rung; None keeps the unarmed serve's
    # stream posture unchanged.
    streams_closing: Any = None
    if supervised:
        import threading

        streams_closing = threading.Event()
    app = build_app(
        seam,
        policy=policy,
        authoring=authoring,
        scenario=selection,
        streams_closing=streams_closing,
    )
    click.echo(f"Serving {seam.session.plugin.package} on http://{host}:{port}")
    # Issue #422 inc3 — the lifecycle twin's started mode (F5 fold): a
    # supervised spawn's stdout is devnull and its stderr lands in
    # <bindings>.log, so the per-launch tokens go to the 0600 delivery
    # file INSTEAD of the banner (never destroyed in devnull, never
    # leaked into the log; `logs` never displays the file).
    if supervised:
        from .lifecycle import LifecycleError, deliver_tokens, write_pidfile

        try:
            # S7: the tokens file lands BEFORE the pidfile — readiness
            # (the pidfile naming this child) then implies the tokens
            # were deliverable; a failed delivery leaves NO readiness
            # handle behind. S5: an unwritable family refuses TYPED at
            # the boot, never a raw PermissionError traceback.
            tokens_file = deliver_tokens(
                effective_bindings,
                bearer_token=policy.bearer_token,
                operator_action_token=policy.operator_action_token,
                host=host,
                port=port,
            )
            write_pidfile(effective_bindings, log_destination=os.environ.get(
                "BENCHWEAVE_SDK_LOG_DESTINATION", "stderr"))
        except (OSError, LifecycleError) as error:
            # A click-level typed refusal: the boot exits 1 with the
            # prefix on stderr, never a raw PermissionError traceback.
            # LifecycleError rides the same refusal class because the
            # WINDOWS delivery path refuses through it (an unreadable SID,
            # a failed ACL restriction, a stuck consult —
            # lifecycle._restrict_windows): without it in the tuple the
            # windows boot dies a raw traceback, unreachable by S5's
            # typed-refusal doctrine.
            raise click.ClickException(
                f"supervision_refused_unwritable: cannot write the "
                f"supervision family beside {effective_bindings} ({error})"
            ) from error
        click.echo(f"Tokens file (mode 0600): {tokens_file}")
        launch_url = f"http://{host}:{port}"
    else:
        click.echo(f"Bearer token (REST mutations and MCP over HTTP): {policy.bearer_token}")
        # trust-1: the per-launch operator action token, minted for every serve
        # (uniform and fail-closed — the routes refuse everything without one)
        # but DELIVERED only where it has a consumer: the live transports'
        # bind/unbind routes (row a widened ftdi into them). Two out-of-band
        # channels, never a page GET: the banner line below, and a file
        # under the capture-root family.
        launch_url = f"http://{host}:{port}"
        if transport in ("serial", "ftdi"):
            click.echo(
                "Operator action token (endpoint bind/unbind in the UI): "
                f"{policy.operator_action_token}"
            )
            token_file = _deliver_operator_action_token(
                capture_root, policy.operator_action_token, host, port
            )
            if token_file is not None:
                click.echo(f"Operator action token file: {token_file}")
            # The launch URL carries the token as a QUERY: the page view it
            # opens is the armed view (the forms' headers carry it), while a
            # GET without the credential never yields it.
            launch_url = (
                f"http://{host}:{port}/?operator_action={policy.operator_action_token}"
            )
    if not no_open:
        import webbrowser

        # A host with no registered browser is headless Linux's ordinary
        # state — webbrowser.open RAISES webbrowser.Error there, which used
        # to crash serve before uvicorn ran (crash-before-bind; the old SDK
        # preview carried this same guard, and the old gateway arm pinned
        # it). Degrade to the notice: the server is the point, not the
        # browser (review fold F1 on gateway PR #400).
        try:
            opened = webbrowser.open(launch_url)
        except webbrowser.Error:
            opened = False
        if not opened:
            click.echo(f"Browser did not open; use {launch_url}", err=True)
    if supervised:
        _run_supervised(
            app, host, port, effective_bindings, streams_closing=streams_closing
        )
        return
    uvicorn.run(app, host=host, port=port, log_level="warning")


def _effective_bindings_path(bindings: Path | None) -> Path:
    """The supervision family's anchor: the resolved bindings document
    (``--bindings`` → ``BENCHWEAVE_STANDALONE_BINDINGS`` →
    ``device-bindings.json`` under the working directory — the one
    resolver ``binding.bindings_path`` applies, resolved once here)."""
    from .binding import bindings_path

    return bindings_path(bindings).resolve()


def _run_supervised(
    app: Any, host: str, port: int, bindings: Path,
    streams_closing: Any = None,
) -> None:
    """The armed serve tail: doorbell poll + SIGTERM → the graceful
    shutdown DIRECTLY (``should_exit`` — never a captured-signal replay),
    pidfile removed at clean shutdown. The SDK twin has NO refusal
    machinery (nothing is at stake) and no reconciliation (no store).

    S2: the drain is BOUNDED explicitly (``timeout_graceful_shutdown`` —
    uvicorn's default waits for open connections forever, and one open
    /events tab would hang every stop into the kill rung) and the stop
    decision CLOSES live SSE streams first (``streams_closing``).

    S4: the daemon writes NO journal row on consuming a request — the
    verdict file carries the fields; the CLI (the journal's one writer)
    journals them on observation.
    """
    import signal
    import threading
    import time as time_module

    import uvicorn

    from . import lifecycle

    def _decide() -> None:
        stop_seen.set()
        if streams_closing is not None:
            # S2: close live SSE streams at the decision — the drain must
            # not wait on an open events tab.
            streams_closing.set()
        server.should_exit = True

    config = uvicorn.Config(
        app,
        host=host,
        port=port,
        log_level="warning",
        timeout_graceful_shutdown=lifecycle.GRACEFUL_TIMEOUT_S,
    )
    server = uvicorn.Server(config)
    stop_seen = threading.Event()

    def _poll_once() -> None:
        if lifecycle.answer_stop_request(bindings):
            _decide()

    def _poll() -> None:
        while not stop_seen.is_set():
            time_module.sleep(1.0)
            with contextlib.suppress(OSError):
                # a transient read races the writer's replace
                _poll_once()

    poller = threading.Thread(target=_poll, name="sdk-supervision-poll", daemon=True)
    previous_handler: Any = None
    if sys.platform != "win32" and threading.current_thread() is threading.main_thread():
        previous_handler = signal.getsignal(signal.SIGTERM)

        def _handler(signum: int, frame: Any) -> None:
            # The SDK decision is a flag set (no refusal, no wait): the
            # scheduled form of the F12 discipline. The signal and the
            # doorbell file are ONE protocol — whichever arrives first
            # consumes the request (a POSIX drain can outrun the 1 s poll
            # cadence, so the handler answers the file too; on Windows
            # the poll is the only channel). S7's comment fix: nothing
            # runs "during the drain" here — uvicorn's capture_signals
            # restores this handler at context exit and REPLAYS the
            # signal (raise_signal) AFTER the drain; should_exit set
            # above is what ends the drain.
            with contextlib.suppress(OSError):
                lifecycle.answer_stop_request(bindings)
            _decide()

        signal.signal(signal.SIGTERM, _handler)
    try:
        poller.start()
        server.run()
    finally:
        stop_seen.set()
        if streams_closing is not None:
            streams_closing.set()
        if previous_handler is not None:
            signal.signal(signal.SIGTERM, previous_handler)
        lifecycle.remove_pidfile(bindings)


@cli.command()
@click.argument("project", type=click.Path(path_type=Path, exists=True))
@click.option("--authoring", is_flag=True)
@click.option(
    "--unattended",
    is_flag=True,
    help="Waive the reload confirmation for adapter-code changes while a "
    "device is connected (valid only with --authoring; Q11 option 2).",
)
@click.option(
    "--bindings",
    type=click.Path(path_type=Path),
    default=None,
    help=(
        "The bindings document the supervision family anchors beside "
        "(default: BENCHWEAVE_STANDALONE_BINDINGS, then "
        "device-bindings.json under the working directory). The stdio "
        "session proxies to the host this family verifies, or serves "
        "the disclosed in-process fallback when no host runs."
    ),
)
def mcp(
    project: Path, authoring: bool, unattended: bool, bindings: Path | None
) -> None:
    """Run the MCP server over stdio: proxy to the verified running
    host, or serve the disclosed in-process fallback, or refuse typed.

    One session owner per device: this entry holds no state and never
    spawns. A live host it cannot authenticate to is a refusal, never a
    fallback. The fallback serves its capture family over an isolated
    ephemeral root (fold R5) — the ambient capture root is untouched in
    every outcome."""
    import asyncio

    if unattended and not authoring:
        raise click.UsageError(
            "--unattended requires --authoring (Q11: it waives an operator gate)"
        )
    try:
        # The discovery machinery (shim.py stays importable without the
        # extra) and the extra's own machinery import inside ONE guard:
        # blocking fastmcp refuses TYPED before any discovery work (AM2).
        from .mcp import build_mcp  # noqa: F401 — the extra's guard
        from .shim import (
            AUTHORING_DEGRADE_LINE,
            AUTHORING_PROBE_FAILED_LINE,
            FALLBACK_STDERR_LINE,
            PROXY_TIMEOUT_DISCLOSURE,
            NoHost,
            ProxyTarget,
            Refuse,
            build_fallback_server,
            build_shim_proxy,
            discover,
            fork_guard,
            host_serves_authoring,
        )
    except ImportError as exc:
        _require_server_extra(exc)

    effective_bindings = _effective_bindings_path(bindings)
    verdict = discover(effective_bindings)

    if isinstance(verdict, ProxyTarget):
        # §2.4: no pidfile, no journal row, no tokens write, no
        # capture-root open, no bindings write — the family's CONSUMER.
        # Fold R11: the timeout posture is DISCLOSED, not silently
        # assumed. Fold R3: the authoring probe is best-effort — a probe
        # that cannot run discloses and serves (degraded session beats
        # none, loudly — §2.6's own principle applied to the probe).
        click.echo(PROXY_TIMEOUT_DISCLOSURE, err=True)
        if authoring:
            try:
                if not host_serves_authoring(verdict):
                    click.echo(AUTHORING_DEGRADE_LINE, err=True)
            except Exception as error:  # noqa: BLE001 — best-effort probe
                click.echo(
                    AUTHORING_PROBE_FAILED_LINE.format(detail=error),
                    err=True,
                )
        server = build_shim_proxy(verdict)
        server.run()
        return

    if isinstance(verdict, Refuse):
        click.echo(
            f"{verdict.prefix} {verdict.detail} — {verdict.action}", err=True
        )
        raise SystemExit(1)

    # NoHost → the §2.3 fork guard, then the in-process body plus the
    # disclosures. Fold R5: the fallback's capture family serves over an
    # ISOLATED EPHEMERAL root — the ambient capture root is untouched in
    # ALL cases (the seam's lazy library construction included), and the
    # temp dir is removed on exit.
    if not isinstance(verdict, NoHost):
        raise AssertionError(verdict)
    try:
        held = fork_guard()
    except ValueError as error:
        click.echo(f"standalone_capture_root_refused: {error}", err=True)
        raise SystemExit(2) from error
    if held is not None:
        click.echo(
            f"{held.prefix} {held.detail} — {held.action}", err=True
        )
        raise SystemExit(1)
    click.echo(
        FALLBACK_STDERR_LINE.format(
            bindings=effective_bindings, verdict=verdict.reason
        ),
        err=True,
    )
    import tempfile

    with tempfile.TemporaryDirectory(prefix="bws-shim-fallback-") as ephemeral:
        seam, _ = _build_seam(
            project, unattended=unattended, capture_root=Path(ephemeral)
        )
        server = build_fallback_server(seam, authoring=authoring)
        try:
            server.run()
        finally:
            # NFR-O1's close-down runs on EVERY exit from run() — the clean
            # return AND the interrupt paths (SIGINT raises KeyboardInterrupt
            # out of run(), which click surfaces as Abort; without this
            # finally the settle and the root lock's release never execute
            # and the guide's "through an interrupt ... settled honestly"
            # claim is false). The settle needs its own FRESH loop here:
            # server.run() owned — and closed — its event loop, so a watcher
            # that died with it is aborted directly, nothing half-published.
            # The interrupt itself propagates after this block.
            asyncio.run(seam.settle_capture_for_shutdown())
            seam.close()


# --- the lifecycle twins (issue #422 inc3 — one standard, per-surface
# --- application; the recorded divergences are named in lifecycle.py) --------------


@cli.command()
@click.argument("project", type=click.Path(path_type=Path, exists=True))
@click.option("--host", default="127.0.0.1", show_default=True)
@click.option("--port", default=8477, type=click.IntRange(1, 65535), show_default=True)
@click.option(
    "--bindings",
    type=click.Path(path_type=Path),
    default=None,
    help=(
        "The bindings document the supervision family anchors beside "
        "(default: the serve surface's own resolution — "
        "BENCHWEAVE_STANDALONE_BINDINGS, then device-bindings.json under "
        "the working directory)."
    ),
)
@click.option(
    "--transport",
    type=click.Choice(["mock", "serial"]),
    default="mock",
    show_default=True,
)
@click.option("--device", default=None, help="Serial device path (serial transport only).")
@click.option("--scenario", type=click.Choice(_scenario_ids()), default=None,
              help="Serve one of the nine baseline states (mock transport only).")
def start(
    project: Path,
    host: str,
    port: int,
    bindings: Path | None,
    transport: str,
    device: str | None,
    scenario: str | None,
) -> None:
    """Start the host detached (supervised; stderr to <bindings>.log).

    The per-launch bearer tokens land in a 0600 <bindings>.tokens sibling
    (never devnull, never the log). Readiness is the pidfile naming the
    child."""
    from . import lifecycle
    from .binding import bindings_path

    try:
        payload = lifecycle.start(
            project,
            bindings=bindings_path(bindings),
            host=host,
            port=port,
            transport=transport,
            device=device,
            scenario=scenario,
        )
    except lifecycle.LifecycleError as exc:
        click.echo(str(exc), err=True)
        raise SystemExit(1) from exc
    click.echo(json.dumps(payload, indent=2, sort_keys=True))


@cli.command()
@click.option(
    "--bindings",
    type=click.Path(path_type=Path),
    default=None,
    help="The bindings document the supervision family anchors beside.",
)
def stop(bindings: Path | None) -> None:
    """Stop the host (doorbell + SIGTERM; one audited SIGKILL past the
    bounded wedge wait). No refusal machinery — nothing is ever at stake
    on this surface (no runs)."""
    from . import lifecycle
    from .binding import bindings_path

    try:
        payload = lifecycle.stop(bindings_path(bindings))
    except lifecycle.LifecycleError as exc:
        click.echo(str(exc), err=True)
        raise SystemExit(1) from exc
    click.echo(json.dumps(payload, indent=2, sort_keys=True))


@cli.command()
@click.argument("project", type=click.Path(path_type=Path, exists=True))
@click.option("--host", default="127.0.0.1", show_default=True)
@click.option("--port", default=8477, type=click.IntRange(1, 65535), show_default=True)
@click.option(
    "--bindings",
    type=click.Path(path_type=Path),
    default=None,
    help="The bindings document the supervision family anchors beside.",
)
@click.option(
    "--transport",
    type=click.Choice(["mock", "serial"]),
    default="mock",
    show_default=True,
)
@click.option("--device", default=None, help="Serial device path (serial transport only).")
@click.option("--scenario", type=click.Choice(_scenario_ids()), default=None)
def restart(
    project: Path,
    host: str,
    port: int,
    bindings: Path | None,
    transport: str,
    device: str | None,
    scenario: str | None,
) -> None:
    """Stop then start (a stop refusal propagates: nothing starts)."""
    from . import lifecycle
    from .binding import bindings_path

    try:
        payload = lifecycle.restart(
            project,
            bindings=bindings_path(bindings),
            host=host,
            port=port,
            transport=transport,
            device=device,
            scenario=scenario,
        )
    except lifecycle.LifecycleError as exc:
        click.echo(str(exc), err=True)
        raise SystemExit(1) from exc
    click.echo(json.dumps(payload, indent=2, sort_keys=True))


@cli.command()
@click.option(
    "--bindings",
    type=click.Path(path_type=Path),
    default=None,
    help="The bindings document the supervision family anchors beside.",
)
def status(bindings: Path | None) -> None:
    """The lifecycle verdicts for this host (pid identity, log, tokens file)."""
    from . import lifecycle
    from .binding import bindings_path

    payload = lifecycle.status(bindings_path(bindings))
    click.echo(json.dumps(payload, indent=2, sort_keys=True))


@cli.command()
@click.option(
    "--bindings",
    type=click.Path(path_type=Path),
    default=None,
    help="The bindings document the supervision family anchors beside.",
)
def doctor(bindings: Path | None) -> None:
    """Five typed triage checks over the supervision family (read-only).

    pid identity, log-destination resolvability, tokens-file 0600 (the
    family's one credential-carrying member — the bearer value never
    reaches output), journal parseability, and the stale stop request.
    Exit 0 iff no fail and no unknown row."""
    from . import lifecycle
    from .binding import bindings_path

    payload = lifecycle.doctor(bindings_path(bindings))
    click.echo(json.dumps(payload, indent=2, sort_keys=True))
    if not payload["ok"]:
        raise SystemExit(1)


@cli.command("logs")
@click.argument(
    "project",
    type=click.Path(path_type=Path, exists=True),
)
@click.option(
    "--bindings",
    type=click.Path(path_type=Path),
    default=None,
    help="The bindings document the supervision family anchors beside.",
)
@click.option(
    "--lines",
    type=int,
    default=50,
    show_default=True,
    help="Lines to tail (a positive integer; the windowed read bounds the IO).",
)
def logs(project: Path, bindings: Path | None, lines: int) -> None:
    """Tail the host's named log destination.

    Resolution: the pidfile's log_destination (a path — the tokens file
    is refused as a destination even when named — or a typed stderr
    refusal), else the <bindings>.log sibling post-mortem. The project
    argument is the surface's consistency shape with start/restart; the
    tail itself reads the supervision family beside the bindings
    document."""
    from . import lifecycle
    from .binding import bindings_path

    try:
        payload = lifecycle.logs(bindings_path(bindings), lines)
    except lifecycle.LifecycleError as exc:
        click.echo(str(exc), err=True)
        raise SystemExit(1) from exc
    click.echo(json.dumps(payload, indent=2, sort_keys=True))


@cli.command("service")
@click.argument("action", type=click.Choice(["install"]), required=True)
def service(action: str) -> None:
    """REFUSED on this surface (the recorded divergence, §5).

    A plugin-author preview server is not a boot daemon: no commissioned
    policy, no procedures, nothing for a service manager's stop ladder to
    respect. An operator who wants one supervised writes their own unit
    (documented in the gateway's deploy tree)."""
    click.echo(
        "benchweave_sdk_service_refused: a plugin-author preview server is "
        "not a boot daemon — no commissioned policy, no procedures; an "
        "operator who wants one supervised writes their own unit",
        err=True,
    )
    raise SystemExit(2)


@cli.command()
@click.option(
    "--capture-root",
    type=click.Path(path_type=Path),
    default=None,
    help="Directory captures publish under (default: the same resolution the "
    "host uses — BENCHWEAVE_CAPTURE_DIR, then captures/ under the working "
    "directory). One library per root.",
)
@click.option(
    "--retention-rules",
    type=click.Path(path_type=Path, exists=True),
    default=None,
    help="The retention rules document (JSON), composed ON TOP of the "
    "shipped defaults. Without it the shipped ruled defaults apply: mcp "
    "captures older than 30 days are pruned unless pinned; ui and rest "
    "captures are kept until deleted; the orphan sweep runs.",
)
@click.option("--dry-run", is_flag=True, help="List the removals and their rule; change nothing.")
@click.option("--json", "as_json", is_flag=True, help="Machine-comparable JSON output.")
def prune(
    capture_root: Path | None,
    retention_rules: Path | None,
    dry_run: bool,
    as_json: bool,
) -> None:
    """Prune captures under a capture root per the retention rules (SW-57).

    Root-scoped — no plugin project argument. The library's one-writer lock
    IS the prune-vs-host exclusion: a live host holding the root refuses
    this command (stop the host or use the in-host schedule). Every removal
    deletes the directory and its index row together and appends a row to
    the root's append-only retention.log; the sweep removes crash-left
    orphan directories past their grace window.
    """
    import shutil
    import time
    from datetime import UTC, datetime

    from benchweave_sdk.capture import capture_root as resolve_capture_root

    from .library import CaptureLibrary
    from .retention import LOG_NAME, plan, record, sweep_plan

    config = _retention_for(retention_rules)
    rules = config.rules
    grace_s = config.orphan_grace_s
    try:
        root = resolve_capture_root(capture_root)
    except ValueError as exc:
        click.echo(f"standalone_capture_root_refused: {exc}", err=True)
        raise SystemExit(2) from exc
    try:
        library = CaptureLibrary(root)
    except RuntimeError as exc:
        # standalone_library_locked: one host process per capture root.
        click.echo(str(exc), err=True)
        raise SystemExit(2) from exc
    try:
        rows = library.list_captures()
        by_id = {row["capture_id"]: row for row in rows}
        removals = plan(rules, rows, now=datetime.now(UTC))
        swept = sweep_plan(root, now=time.time(), grace_s=grace_s)
    finally:
        library.close()

    def _dir_size(path: Path) -> int:
        return sum(entry.stat().st_size for entry in path.rglob("*") if entry.is_file())

    plan_rows = [
        {"capture_id": m.capture_id, "rule": m.rule_id, "bytes": m.bytes}
        for m in removals
    ]
    sweep_rows = [
        {"capture_id": name, "rule": "orphan-sweep", "bytes": _dir_size(root / name)}
        for name in swept
    ]
    removal_payload: list[dict[str, Any]] = [*plan_rows, *sweep_rows]
    summary = {
        "count": len(removal_payload),
        "bytes": sum(row["bytes"] for row in removal_payload),
    }
    if dry_run:
        if as_json:
            click.echo(json.dumps({"removals": removal_payload, "summary": summary}))
        else:
            for row in removal_payload:
                click.echo(
                    f"would remove {row['capture_id']} "
                    f"({row['bytes']} bytes, rule {row['rule']})"
                )
            click.echo(
                f"{summary['count']} removal(s), {summary['bytes']} bytes total"
            )
        return
    if as_json:
        click.echo(json.dumps({"removals": removal_payload, "summary": summary}))
    # The prune removes exactly the plan (directory + index row together)
    # and also runs the sweep. Each removal records ITS OWN log row
    # immediately after the removal (window = one capture — the fold
    # wave's row 4: the log is the artifact that survives index rebuilds,
    # so a crash or a record failure mid-run must not lose every row).
    library = CaptureLibrary(root)
    try:
        for removal in removals:
            library.remove(removal.capture_id)
            record(
                root,
                [
                    {
                        "capture_id": removal.capture_id,
                        "sha256": by_id[removal.capture_id]["sha256"],
                        "rule": removal.rule_id,
                    }
                ],
                trigger="cli",
            )
    finally:
        library.close()
    for name in swept:
        try:
            shutil.rmtree(root / name)
        except OSError as error:
            # Per-entry isolation (the fold wave's row 3, second sweep
            # site): one entry whose removal fails cannot abort the rest.
            click.echo(f"orphan sweep could not remove {name}: {error}", err=True)
            continue
        record(
            root,
            [{"capture_id": name, "sha256": None, "rule": "orphan-sweep"}],
            trigger="sweep",
        )
    if not as_json:
        click.echo(
            f"pruned {summary['count']} removal(s), {summary['bytes']} bytes; "
            f"log: {root / LOG_NAME}"
        )


def main(argv: list[str] | None = None) -> int:
    """Run the Click group and return a process-compatible exit code
    (the SDK CLI's main shape: click's own errors — UsageError,
    BadParameter — surface as usage text with their exit codes, never
    as tracebacks out of the console script; fold F2).
    """
    try:
        cli.main(
            args=list(argv) if argv is not None else None,
            prog_name="benchweave-sdk-server",
            standalone_mode=False,
        )
    except click.ClickException as exc:
        exc.show()
        return exc.exit_code
    except click.exceptions.Exit as exc:
        return exc.exit_code
    except click.exceptions.Abort:
        # Ctrl-C at a prompt: match standalone mode's clean exit, not a
        # traceback (the SDK CLI's wording and rationale, verbatim).
        click.echo("Aborted!", err=True)
        return 1
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
