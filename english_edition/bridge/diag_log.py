"""Timestamped End-to-End Verbose Diagnostic Logger for Lucy MacLean AI Bridge.

Controlled by `verbose_logging = yes|no` in `companion.ini` (or the Settings GUI toggle).
When enabled, writes millisecond-accurate pipeline trace lines to stdout and
`bridge/logs/debug_trace_YYYY-MM-DD.log` (falling back to `%USERPROFILE%\\.lucy_ai_bridge\\logs`).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import threading
import time

HERE = Path(__file__).resolve().parent
LOG_DIR = HERE / "logs"
USER_LOG_DIR = Path.home() / ".lucy_ai_bridge" / "logs"

_seq_lock = threading.Lock()
_io_lock = threading.Lock()
_seq = 0


@dataclass
class TraceContext:
    """Correlation context carried across Papyrus -> Watcher -> Queue -> LLM -> TTS -> FUZ -> Playback."""

    trace_id: int
    event: str
    t0_mono: float
    ev_src: str = ""
    papyrus_ms: int | None = None
    fo4_log_ts: str = ""


def is_enabled() -> bool:
    """Returns True when verbose pipeline timing diagnostics are enabled."""
    try:
        import personas

        return bool(personas.verbose_logging_enabled())
    except Exception:
        return False


def get_log_path() -> Path:
    """Returns today's active diagnostic trace file path."""
    fname = f"debug_trace_{datetime.now():%Y-%m-%d}.log"
    for ldir in (LOG_DIR, USER_LOG_DIR):
        try:
            ldir.mkdir(parents=True, exist_ok=True)
            return ldir / fname
        except OSError:
            continue
    return USER_LOG_DIR / fname


def new_trace(
    event: str,
    ev_src: str = "",
    t0_mono: float | None = None,
    papyrus_ms: int | None = None,
    fo4_log_ts: str = "",
) -> TraceContext:
    """Creates a new sequential TraceContext anchored to `t0_mono` (or current monotonic clock)."""
    global _seq
    with _seq_lock:
        _seq += 1
        tid = _seq
    return TraceContext(
        trace_id=tid,
        event=str(event or "unknown"),
        t0_mono=time.monotonic() if t0_mono is None else float(t0_mono),
        ev_src=str(ev_src or ""),
        papyrus_ms=papyrus_ms,
        fo4_log_ts=str(fo4_log_ts or ""),
    )


def _format_line(
    stage: str,
    msg: str,
    trace: TraceContext | None = None,
    event: str = "",
) -> str:
    ts_wall = datetime.now().strftime("%H:%M:%S.%f")[:-3]
    if trace is not None:
        dt_ms = max(0, int(round((time.monotonic() - trace.t0_mono) * 1000.0)))
        ev_lbl = (event or trace.event or "event")[:18]
        tag = f"[#{trace.trace_id:04d} {ev_lbl:<18}]"
        delta_s = f"+{dt_ms}ms"
    else:
        ev_lbl = (event or "system")[:18]
        tag = f"[#---- {ev_lbl:<18}]"
        delta_s = "+0ms"
    stage_pad = f"{(stage or 'INFO')[:13]:<13}"
    return f"[{ts_wall}] {tag} [{stage_pad}] {delta_s:>8} | {msg}"


def emit(
    stage: str,
    msg: str,
    trace: TraceContext | None = None,
    event: str = "",
    force: bool = False,
) -> None:
    """Emits one timestamped diagnostic line to console and `debug_trace_YYYY-MM-DD.log`."""
    if not force and not is_enabled():
        return
    line = _format_line(stage, msg, trace=trace, event=event)
    print(f"[DIAG] {line}", flush=True)
    fname = f"debug_trace_{datetime.now():%Y-%m-%d}.log"
    with _io_lock:
        for ldir in (LOG_DIR, USER_LOG_DIR):
            try:
                ldir.mkdir(parents=True, exist_ok=True)
                with (ldir / fname).open("a", encoding="utf-8") as f:
                    f.write(line + "\n")
                return
            except OSError:
                continue


def log_papyrus_diag(diag: dict, fo4_log_ts: str = "") -> None:
    """Logs a `[LUCY_DIAG]` event emitted by `LucyCompanionSensorScript.psc`."""
    if not is_enabled() or not isinstance(diag, dict):
        return
    ev = str(diag.get("ev") or "unknown")
    src = str(diag.get("src") or "")
    action = str(diag.get("action") or "")
    reason = str(diag.get("reason") or "")
    since_ms = diag.get("since_ms", 0)
    lucy_talking = diag.get("lucy_talking")
    if lucy_talking is None:
        lucy_talking = diag.get("piper_talking")
    in_combat = diag.get("in_combat")
    rt = diag.get("rt")
    msg = (
        f"src={src} action={action} reason={reason} since_ms={since_ms} "
        f"lucy_talking={lucy_talking} in_combat={in_combat} rt={rt}"
    )
    if fo4_log_ts:
        msg += f" fo4_ts='{fo4_log_ts}'"
    emit("PAPYRUS_DIAG", msg, event=ev)
