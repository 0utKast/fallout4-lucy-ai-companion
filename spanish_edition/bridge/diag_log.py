"""Registrador de Diagnóstico Detallado (Timestamps) para Lucy MacLean AI Bridge [ES].

Controlado por `verbose_logging = yes|no` en `companion.ini` (o desde el panel de Ajustes).
Cuando está activado, registra con precisión de milisegundos cada etapa en stdout y en
`bridge/logs/debug_trace_YYYY-MM-DD.log` (o `%USERPROFILE%\\.lucy_ai_bridge\\logs`).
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
    """Contexto de correlación Papyrus -> Watcher -> Cola -> LLM -> TTS -> FUZ -> Reproducción."""

    trace_id: int
    event: str
    t0_mono: float
    ev_src: str = ""
    papyrus_ms: int | None = None
    fo4_log_ts: str = ""


def is_enabled() -> bool:
    """Devuelve True si el registro diagnóstico detallado está activado."""
    try:
        import personas

        return bool(personas.verbose_logging_enabled())
    except Exception:
        return False


def get_log_path() -> Path:
    """Devuelve la ruta al archivo de traza diagnóstico activo de hoy."""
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
    """Crea un TraceContext secuencial anclado a `t0_mono` (o reloj monotónico actual)."""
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
    """Emite una línea diagnóstica con marca temporal en consola y `debug_trace_YYYY-MM-DD.log`."""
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
    """Registra un evento `[LUCY_DIAG]` emitido por `LucyCompanionSensorScript.psc`."""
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
