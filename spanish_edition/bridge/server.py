"""Servidor Puente 100% Local en Español para Lucy MacLean en Fallout 4 (Edición Íntegra en Español + Chat F8).

- Conecta con Ollama local (127.0.0.1:11434) en modo streaming sobre núcleos P de CPU (num_gpu=0) sin contención de GPU.
- Ventana interactiva Pip-Boy en vivo (F8) para hablar en español con Lucy en cualquier momento.
- Sintetiza voz en español en tiempo real cláusula por cláusula con Kokoro-ONNX (`ef_dora`, `lang="es"`).
- Incluye base de conocimiento RAG persistente SQLite en español (Temporadas 1 y 2 + Lore clásico de Fallout).
"""

import json
import random
import re
import threading
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Callable

import diag_log
import memory
import personas
from barks import is_bark_event, pick_bark_text
from decide import (
    FALLBACK_ACTION,
    Result,
    decide,
    ensure_ollama_running,
    get_kobold_model_name,
    will_use_kobold_llm,
)
from fo4_resolver import build_or_load_forms_db, enrich_papyrus_snapshot
from hud_subtitle import SubtitleHUD
from lip_sync import emit_companion_command_signal
from lore_rag import get_lore_rag
from stt_local import VoiceInputController
from voice_local import LocalVoice

HOST, PORT = "127.0.0.1", 7777
HERE = Path(__file__).parent
STATE_FILE = HERE / "state" / f"{personas.current()['id']}.json"
LOG_DIR = HERE / "logs"

FO4_USER_LOGS = [
    root / game_dir / "Logs" / "Script" / "User" / "LucyCompanionBridge.0.log"
    for root in (
        Path.home() / "Documents" / "My Games",
        Path.home() / "OneDrive" / "Documents" / "My Games",
    )
    for game_dir in ("Fallout4", "Fallout4VR")
]
FO4_USER_LOG = FO4_USER_LOGS[0]

DEFAULT_STATE = {
    "trust": 55,
    "respect": 40,
    "companion_name": "Lucy MacLean",
    "vault_origin": "Refugio 33",
    "player_title": "Único Superviviente del Refugio 111",
    "journal": [
        "Salí del Refugio 33 en Santa Mónica buscando a mi padre Hank, sobreviví a El Necrófago (Cooper Howard), viajé con Maximus y CX404 hasta New Vegas y seguí el rastro de Vault-Tec hasta la Commonwealth.",
        "Aquí conocí a otro morador del Refugio 111: ¡qué alivio viajar por fin con alguien educado que sabe usar un Pip-Boy y no intenta robarme los órganos!",
    ],
    "sessions": 0,
}

# Los 10 estilos de línea ponderados de Lucy MacLean (100% en español)
LINE_STYLES = {
    "vault_rule": (
        3,
        "Compara lo que está ocurriendo ahora mismo con una norma inocente del Refugio 33, una votación del comité, el pastel de gelatina o el manual de higiene.",
    ),
    "tv_callback": (
        3,
        "Conecta la situación actual con un recuerdo específico de la serie Fallout (El Necrófago/Cooper Howard, Maximus con su servoarmadura T-60, tu hermano Norm, el cerebro de Bud Askins en una Roomba en el Refugio 31, mi padre Hank en New Vegas, o Snip-Snip en el Super Duper Mart).",
    ),
    "golden_rule": (
        2,
        "Aplica (o adapta con optimismo) la Regla de Oro ('Trata a los demás como te gustaría que te trataran a ti') a lo que estáis haciendo tu compañero del Refugio 111 y tú.",
    ),
    "fallout_lore": (
        2,
        "Recuerda un dato histórico que estudiaste en tus clases del Refugio 33 sobre California (como Shady Sands o los experimentos de Vault-Tec), sin confundirlo con el lugar actual de la Commonwealth.",
    ),
    "polite_horror": (
        2,
        "Reacciona con educación escandalizada de chica de Refugio ('¡Ay, cielos!', '¡Madre mía!') ante algo asqueroso, radiactivo o violento cercano.",
    ),
    "okey_dokey": (
        2,
        "Una reacción corta y valiente que empiece o termine con tu característico '¡Okey-dokey!'.",
    ),
    "player_tease": (
        2,
        "Bromea con cariño y educación con tu compañero del Refugio 111 sobre lo que está haciendo ahora mismo.",
    ),
    "body_complaint": (
        1,
        "Una queja educada sobre lo difícil que es mantener limpio tu mono azul y dorado del Refugio 33, las ampollas, el contador Geiger o lo mucho que echas de menos las camas del Refugio 33.",
    ),
    "naive_question": (
        1,
        "Haz una pregunta corta e inocentemente desarmante sobre las costumbres de la superficie.",
    ),
    "environmental_sensory_detail": (
        5,
        "Reacciona directamente a los detalles sensoriales actuales en ENTORNO Y PERCEPCIÓN SENSORIAL (oscuridad/luz, hora del día, clima, radio del Pip-Boy o cuerpos caídos cerca), dirigiéndote al Único Superviviente con naturalidad.",
    ),
    "callback": (
        2,
        "Haz una referencia natural a uno de los recuerdos guardados en tu diario.",
    ),
}

STYLE_EXEMPT = {
    "campfire",
    "reunion",
    "player_chat",
    "companion_item_given",
    "player_pickup",
    "player_gear_changed",
    "player_swimming",
    "player_rads",
    "player_drop_item",
    "player_lockpicking",
    "player_hacking",
    "player_workbench_modding",
    "player_sit_furniture",
    "player_get_up",
    "player_sleep",
    "player_wait",
    "player_sneak_start",
    "player_power_armor_change",
    "player_overencumbered",
    "player_trespassing",
    "player_radio_changed",
    "location_arrived",
    "weather_changed",
    "environment_shift",
    "location_cleared",
    "player_fall_damage",
    "player_vertibird",
    "player_crippled",
    "telemetry_sync",
    "combat_start",
    "combat_taunt",
    "combat_kill",
    "combat_end",
    "companion_hurt",
    "companion_recovered",
    "player_hurt",
    "v111_greeting",
    "recruited",
    "recruit_declined",
    "dismissed",
    "follow_me",
    "wait_here",
    "affinity_like",
    "affinity_love",
    "affinity_dislike",
    "affinity_hate",
    "affinity_max_perk",
    "story_intro",
    "hotkey",
}

_ANTI_DUP_BUFFERED_EVENTS = {
    "player_lockpicking",
    "player_hacking",
}

recent_styles: list[str] = []
said_lately: list[str] = []
chat_history: list[dict] = []
last_live_snapshot: dict = {
    "location_name": "Sanctuary Hills",
    "weather": "Cielo despejado",
    "_telemetry_live": False,
    "story_flags": [],
    "player": {"hp": 100, "in_combat": False, "weapon": "Pistola de 10mm"},
    "companion": {"hp": 100, "in_combat": False, "distance_m": 2.0, "stance": "following", "affinity": 500},
    "world": {"location": "Sanctuary Hills", "weather": "Cielo despejado", "time": "12:00", "time_of_day": "mediodía", "interior": False},
}
_telemetry_connected_logged = False
_last_logged_telemetry_loc = ""
_unconnected_chat_warned = False
last_comment_at = float("-inf")
last_chat_at = float("-inf")
greeted = False
_decide_lock = threading.Lock()


def load_state() -> dict:
    for sf in (STATE_FILE, Path.home() / ".lucy_ai_bridge" / "state" / STATE_FILE.name):
        try:
            if sf.exists():
                return {**DEFAULT_STATE, **json.loads(sf.read_text(encoding="utf-8"))}
        except Exception:
            continue
    return dict(DEFAULT_STATE)


def save_state(state: dict) -> None:
    payload = json.dumps(state, indent=2, ensure_ascii=False)
    for sf in (STATE_FILE, Path.home() / ".lucy_ai_bridge" / "state" / STATE_FILE.name):
        try:
            sf.parent.mkdir(parents=True, exist_ok=True)
            sf.write_text(payload, encoding="utf-8")
            return
        except OSError:
            continue


def apply_decision(state: dict, d: dict) -> dict:
    state["trust"] = max(0, min(100, state["trust"] + int(d.get("trust_delta", 0))))
    state["respect"] = max(0, min(100, state["respect"] + int(d.get("respect_delta", 0))))
    return state


def pick_line_style(state: dict) -> str:
    names = [n for n in LINE_STYLES if n not in recent_styles[-2:]]
    if not state.get("journal"):
        names = [n for n in names if n != "callback"]
    style = random.choices(names, weights=[LINE_STYLES[n][0] for n in names])[0]
    recent_styles.append(style)
    del recent_styles[:-4]
    return style


def _ngrams(text: str, n: int = 4) -> set:
    words = re.findall(r"[a-z0-9áéíóúñü']+", text.lower())
    return {tuple(words[i : i + n]) for i in range(len(words) - n + 1)}


def repeats(line: str, earlier: list[str]) -> bool:
    if not line or not earlier:
        return False
    norm_line = re.sub(r"\W+", " ", line.lower()).strip()
    for prev in earlier:
        if norm_line and norm_line == re.sub(r"\W+", " ", prev.lower()).strip():
            return True
    grams = _ngrams(line)
    return bool(grams) and any(grams & _ngrams(e) for e in earlier)


def _json_safe_default(obj):
    if isinstance(obj, (set, frozenset, tuple)):
        return sorted(str(x) for x in obj) if isinstance(obj, (set, frozenset)) else list(obj)
    if isinstance(obj, Path):
        return str(obj)
    return str(obj)


def log_turn(entry: dict) -> None:
    try:
        line = json.dumps(entry, ensure_ascii=False, default=_json_safe_default) + "\n"
    except Exception as exc:
        print(f"[Bridge-ES] Nota al serializar log_turn: {exc}", flush=True)
        return
    fname = f"{datetime.now():%Y-%m-%d}.jsonl"
    for ldir in (LOG_DIR, Path.home() / ".lucy_ai_bridge" / "logs"):
        try:
            ldir.mkdir(parents=True, exist_ok=True)
            with (ldir / fname).open("a", encoding="utf-8") as f:
                f.write(line)
            return
        except OSError:
            continue


COMBAT_FREQUENCY_EVENTS: set[str] = {
    "combat_start",
    "combat_taunt",
    "combat_kill",
    "combat_end",
    "companion_hurt",
    "companion_recovered",
    "player_hurt",
    "player_crippled",
}

EXPLORATION_FREQUENCY_EVENTS: set[str] = {
    "location_arrived",
    "location_cleared",
    "weather_changed",
    "environment_shift",
    "player_gear_changed",
    "player_pickup",
    "player_swimming",
    "player_rads",
    "player_drop_item",
    "player_lockpicking",
    "player_hacking",
    "player_workbench_modding",
    "player_sit_furniture",
    "player_get_up",
    "player_sleep",
    "player_wait",
    "player_sneak_start",
    "player_power_armor_change",
    "player_overencumbered",
    "player_trespassing",
    "player_radio_changed",
    "player_fall_damage",
    "player_vertibird",
    "affinity_like",
    "affinity_love",
    "affinity_dislike",
    "affinity_hate",
    "heartbeat",
}

BARK_EVENT_COOLDOWNS: dict[str, float] = {
    "combat_start": 22.0,
    "combat_taunt": 12.0,
    "combat_kill": 7.5,
    "combat_end": 12.0,
    "companion_hurt": 22.0,
    "companion_recovered": 18.0,
    "player_hurt": 22.0,
    "companion_item_given": 5.0,
    "player_pickup": 6.0,
    "player_gear_changed": 10.0,
    "player_swimming": 25.0,
    "player_rads": 22.0,
    "player_drop_item": 8.0,
    "player_lockpicking": 10.0,
    "player_hacking": 10.0,
    "player_workbench_modding": 15.0,
    "player_sit_furniture": 15.0,
    "player_get_up": 15.0,
    "player_sleep": 10.0,
    "player_wait": 10.0,
    "player_sneak_start": 30.0,
    "player_power_armor_change": 18.0,
    "player_overencumbered": 40.0,
    "player_trespassing": 40.0,
    "player_radio_changed": 22.0,
    "location_arrived": 22.0,
    "location_cleared": 22.0,
    "weather_changed": 35.0,
    "environment_shift": 35.0,
    "player_fall_damage": 22.0,
    "player_vertibird": 25.0,
    "player_crippled": 22.0,
    "affinity_like": 18.0,
    "affinity_dislike": 18.0,
}


def _effective_event_cooldown(ev: str) -> tuple[bool, float]:
    """Devuelve `(permitido, enfriamiento_escalado_s)` según los deslizadores de frecuencia del usuario."""
    base = float(BARK_EVENT_COOLDOWNS.get(ev, 0.0))
    if ev in COMBAT_FREQUENCY_EVENTS:
        mult = personas.combat_cooldown_multiplier()
    elif ev in EXPLORATION_FREQUENCY_EVENTS:
        mult = personas.exploration_cooldown_multiplier()
    else:
        mult = 1.0
    if mult is None:
        return False, 0.0
    return True, base * mult


_last_bark_event_at: dict[str, float] = {}
_last_darkness_cell_at: dict[tuple[int, int], float] = {}
_FO4_LOG_TS_RE = re.compile(r"^\[(\d{2}/\d{2}/\d{4}\s*-\s*\d{2}:\d{2}:\d{2}(?:AM|PM)?)\]")


def _extract_fo4_log_ts(line: str) -> str:
    m = _FO4_LOG_TS_RE.match((line or "").lstrip())
    return m.group(1) if m else ""


def _is_stale_combat_event(ev: str, rx_mono: float, snapshot: dict | None = None) -> tuple[bool, str]:
    if not rx_mono:
        return False, ""
    age_s = time.monotonic() - rx_mono
    if isinstance(snapshot, dict):
        if ev in ("combat_taunt", "combat_start", "combat_kill") and snapshot.get("in_menu"):
            return True, "in_menu_paused"
        papyrus_s = max(0.0, float(snapshot.get("papyrus_ms") or 0) / 1000.0)
        total_age = age_s + papyrus_s
        if ev in ("combat_taunt", "combat_start") and total_age > 5.0:
            return True, f"total_age_{total_age:.2f}s>5s(papyrus_ms={int(round(papyrus_s * 1000))})"
        if ev == "combat_kill" and total_age > 8.0:
            return True, f"total_age_{total_age:.2f}s>8s(papyrus_ms={int(round(papyrus_s * 1000))})"
    live_rx = float(last_live_snapshot.get("_rx_mono") or 0.0)
    live_in_combat = bool(
        (last_live_snapshot.get("player") or {}).get("in_combat")
        or (last_live_snapshot.get("companion") or {}).get("in_combat")
    )
    if ev in ("combat_taunt", "combat_start"):
        if age_s > 5.0:
            return True, f"age_{age_s:.2f}s>5s"
        if live_rx > rx_mono and not live_in_combat:
            return True, "combat_already_ended"
    elif ev == "combat_kill":
        if age_s > 8.0:
            return True, f"age_{age_s:.2f}s>8s"
    return False, ""


def _sync_progression_from_snapshot(snapshot: dict) -> None:
    comp_aff = snapshot.get("companion", {}).get("affinity")
    s_flags = snapshot.get("story_flags")
    if comp_aff is not None or s_flags:
        with memory._lock:
            st = load_state()
            changed = False
            if comp_aff is not None and int(comp_aff) != st.get("affinity"):
                st["affinity"] = int(comp_aff)
                changed = True
            if isinstance(s_flags, list):
                merged = list(dict.fromkeys((st.get("story_flags") or []) + s_flags))
                if merged != st.get("story_flags"):
                    st["story_flags"] = merged
                    changed = True
            if changed:
                save_state(st)


def process_snapshot(
    snapshot: dict,
    hud: SubtitleHUD | None = None,
    voice: LocalVoice | None = None,
    stream_cb: Callable[[str], None] | None = None,
) -> Result:
    global last_comment_at, last_chat_at, greeted, last_live_snapshot, _telemetry_connected_logged, _last_logged_telemetry_loc
    ev = snapshot.get("event", "heartbeat")
    is_chat = ev == "player_chat"
    rx_mono = float(snapshot.get("_rx_mono") or time.monotonic())
    trace = snapshot.get("_trace")
    if trace is None and not is_chat and ev not in ("telemetry_sync", "open_chat"):
        trace = diag_log.new_trace(
            ev,
            ev_src=str(snapshot.get("ev_src") or ev),
            t0_mono=rx_mono,
            papyrus_ms=snapshot.get("papyrus_ms"),
            fo4_log_ts=str(snapshot.get("_fo4_log_ts") or ""),
        )

    if not is_chat:
        snapshot = enrich_papyrus_snapshot(snapshot)
        snapshot["_telemetry_live"] = True
        snapshot["_rx_mono"] = rx_mono
        _sync_progression_from_snapshot(snapshot)
        last_live_snapshot = dict(snapshot)
        loc_now = (snapshot.get("world") or {}).get("location") or snapshot.get("location_name") or "Commonwealth"
        wthr_now = (snapshot.get("world") or {}).get("weather") or snapshot.get("weather") or "Cielo despejado"
        if not _telemetry_connected_logged:
            _telemetry_connected_logged = True
            _last_logged_telemetry_loc = loc_now
            print(f"[Telemetría] Conectado con LucyCompanionFO4.esp -> Ubicación: '{loc_now}' | Clima: '{wthr_now}'", flush=True)
        elif loc_now and loc_now != _last_logged_telemetry_loc:
            _last_logged_telemetry_loc = loc_now
            print(f"[Telemetría] Ubicación actualizada -> '{loc_now}'", flush=True)
        if voice and voice.lip_driver:
            voice.lip_driver.notify_ingame_snapshot(snapshot)
    else:
        last_chat_at = time.monotonic()

    if ev == "telemetry_sync":
        return Result(dict(FALLBACK_ACTION), personas.current()["ollama_model"], 0.0)

    if ev == "open_chat":
        last_chat_at = time.monotonic()
        if hud:
            hud.open_chat()
        return Result(dict(FALLBACK_ACTION), personas.current()["ollama_model"], 0.0)

    if trace is not None and not is_chat:
        q_wait_ms = max(0, int(round((time.monotonic() - rx_mono) * 1000.0)))
        loc_d = (snapshot.get("world") or {}).get("location") or snapshot.get("location_name") or "Commonwealth"
        diag_log.emit(
            "2.DISPATCH",
            (
                f"queue_wait_ms={q_wait_ms} loc={loc_d!r} "
                f"killed={snapshot.get('killed_enemy', '')!r} killer_role={snapshot.get('killer_role', '')!r}"
            ),
            trace=trace,
        )

    # Si aún no ha sido reclutada como compañera, silenciar comentarios ambientales heartbeat
    if ev == "heartbeat" and snapshot.get("companion", {}).get("recruited") is False:
        if trace is not None:
            diag_log.emit("DROP_NOT_RECRUITED", "companion.recruited is False", trace=trace)
        return Result(dict(FALLBACK_ACTION), personas.current()["ollama_model"], 0.0)

    if ev == "heartbeat" and voice and voice.is_speaking(cooldown_s=2.5):
        if trace is not None:
            diag_log.emit("DROP_SPEAKING_HB", "heartbeat dropped while Lucy speaking", trace=trace)
        return Result(dict(FALLBACK_ACTION), personas.current()["ollama_model"], 0.0)

    stale_pre, stale_pre_reason = _is_stale_combat_event(ev, rx_mono, snapshot=snapshot)
    if stale_pre:
        if trace is not None:
            diag_log.emit("DROP_STALE", f"stage=pre_bark reason={stale_pre_reason}", trace=trace)
        return Result(dict(FALLBACK_ACTION), personas.current()["ollama_model"], 0.0)

    if (
        ev == "environment_shift"
        and str(snapshot.get("env_shift_kind") or "").strip().lower() == "darkness"
        and bool((snapshot.get("world") or {}).get("interior", snapshot.get("interior", False)))
    ):
        light_now = int(snapshot.get("light_level", 50) if snapshot.get("light_level") is not None else 50)
        if light_now >= 12:
            if trace is not None:
                diag_log.emit("DROP_LIGHT_NOISE", f"interior light_level={light_now}>=12 (stealth-corner sensor noise)", trace=trace)
            return Result(dict(FALLBACK_ACTION), personas.current()["ollama_model"], 0.0)
        cell_key = (int(snapshot.get("cell_fid") or 0), int(snapshot.get("loc_fid") or 0))
        now_dk = time.monotonic()
        if (now_dk - _last_darkness_cell_at.get(cell_key, -9999.0)) < 300.0:
            if trace is not None:
                diag_log.emit("DROP_LIGHT_REPEAT", f"cell={cell_key} light_level={light_now} (<300s dedup)", trace=trace)
            return Result(dict(FALLBACK_ACTION), personas.current()["ollama_model"], 0.0)
        _last_darkness_cell_at[cell_key] = now_dk

    # Frases icónicas instantáneas (0.00s latencia) fuera del chat: "¡Oki-doki, vamos al lío!", "¡Todo despachado!", Afinidad, etc.
    if is_bark_event(ev) or ev in BARK_EVENT_COOLDOWNS or ev in COMBAT_FREQUENCY_EVENTS or ev in EXPLORATION_FREQUENCY_EVENTS:
        allowed_ev, min_cd = _effective_event_cooldown(ev)
        if not allowed_ev:
            if trace is not None:
                diag_log.emit("DROP_FREQ_OFF", f"event={ev}", trace=trace)
            return Result(dict(FALLBACK_ACTION), personas.current()["ollama_model"], 0.0)
        if is_bark_event(ev) or ev in BARK_EVENT_COOLDOWNS:
            now_m = time.monotonic()
            elapsed_cd = now_m - _last_bark_event_at.get(ev, -999.0)
            if min_cd > 0.0 and elapsed_cd < min_cd:
                if trace is not None:
                    diag_log.emit("DROP_COOLDOWN", f"elapsed_s={elapsed_cd:.2f} < min_cd={min_cd:.1f}", trace=trace)
                return Result(dict(FALLBACK_ACTION), personas.current()["ollama_model"], 0.0)
        if is_bark_event(ev) and personas.use_prerecorded_barks():
            bark_text = pick_bark_text(ev)
            if bark_text:
                if voice and voice.is_speaking(cooldown_s=0.20):
                    max_b_wait = 2.0 if ev in ("combat_taunt", "combat_start") else 25.0
                    print(f"[Cola] Encolando comentario '{ev}' hasta que Lucy termine su frase actual...", flush=True)
                    t_wait_b = time.monotonic()
                    while voice.is_speaking(cooldown_s=0.20) and (time.monotonic() - t_wait_b) < max_b_wait:
                        stale_w, stale_w_reason = _is_stale_combat_event(ev, rx_mono, snapshot=snapshot)
                        if stale_w:
                            if trace is not None:
                                diag_log.emit("DROP_STALE", f"stage=bark_wait reason={stale_w_reason}", trace=trace)
                            return Result(dict(FALLBACK_ACTION), personas.current()["ollama_model"], 0.0)
                        time.sleep(0.05)
                    if ev in ("combat_taunt", "combat_start") and voice.is_speaking(cooldown_s=0.20):
                        if trace is not None:
                            diag_log.emit("DROP_STALE_BUSY", f"stage=bark_wait still speaking after {max_b_wait:.1f}s", trace=trace)
                        return Result(dict(FALLBACK_ACTION), personas.current()["ollama_model"], 0.0)
                stale_post_bw, stale_post_bw_reason = _is_stale_combat_event(ev, rx_mono, snapshot=snapshot)
                if stale_post_bw:
                    if trace is not None:
                        diag_log.emit("DROP_STALE", f"stage=post_bark_wait reason={stale_post_bw_reason}", trace=trace)
                    return Result(dict(FALLBACK_ACTION), personas.current()["ollama_model"], 0.0)
                dist = snapshot.get("companion", {}).get("distance_m", 2.0)
                speaker_name = personas.current()["name"]
                if hud:
                    hud.show(speaker_name, bark_text)
                if snapshot.get("voiced_ingame"):
                    ttfa_b = 0.0
                else:
                    ttfa_b = voice.play_bark_fast(bark_text, distance_m=dist, trace=trace) if voice else 0.0
                said_lately.append(bark_text)
                del said_lately[:-12]
                last_comment_at = time.monotonic()
                if ev in BARK_EVENT_COOLDOWNS:
                    _last_bark_event_at[ev] = last_comment_at
                mood_map = {
                    "combat_start": "alert",
                    "combat_taunt": "alert",
                    "combat_kill": "cheerful",
                    "combat_end": "cheerful",
                    "companion_hurt": "worried",
                    "affinity_dislike": "worried",
                    "affinity_hate": "protective",
                }
                bark_dec = {
                    "say": bark_text,
                    "mood": mood_map.get(ev, "cheerful"),
                    "action": "none",
                    "trust_delta": 2 if ev in ("recruited", "affinity_like", "affinity_love", "affinity_max_perk") else (-2 if ev in ("affinity_dislike", "affinity_hate") else 0),
                    "respect_delta": 1 if ev in ("combat_end", "affinity_like", "affinity_love") else 0,
                    "memory_note": "",
                }
                with memory._lock:
                    st = apply_decision(load_state(), bark_dec)
                    comp_aff = snapshot.get("companion", {}).get("affinity")
                    if comp_aff is not None:
                        st["affinity"] = int(comp_aff)
                    save_state(st)
                bark_model = "koboldcpp_tts_bark" if (voice and voice.use_kobold_tts) else "kokoro_bark_cache_es"
                res_bark = Result(bark_dec, bark_model, 0.0, ttfa_s=ttfa_b, streamed_voice=True)
                clean_bark_snap = {k: v for k, v in snapshot.items() if not str(k).startswith("_")}
                log_turn(
                    {
                        "at": datetime.now(timezone.utc).isoformat(),
                        "model": res_bark.model,
                        "snapshot": clean_bark_snap,
                        "decision": bark_dec,
                        "latency_s": 0.0,
                        "ttfa_s": ttfa_b,
                        "tokens_per_s": 0.0,
                        "error": None,
                        "problems": [],
                    }
                )
                return res_bark

    exp_mult = personas.exploration_cooldown_multiplier()
    base_cooldown = float(personas.current()["comment_cooldown_s"])
    chat_quiet_s = min(120.0, max(20.0, base_cooldown * (exp_mult if exp_mult is not None else 1.0)))
    # Si el jugador está usando o acaba de usar el chat, silenciar comentarios ambientales heartbeat
    if ev == "heartbeat" and ((hud and hud.chat_open) or (time.monotonic() - last_chat_at) < chat_quiet_s):
        if trace is not None:
            diag_log.emit("DROP_CHAT_QUIET", "heartbeat skipped during/after chat", trace=trace)
        return Result(dict(FALLBACK_ACTION), personas.current()["ollama_model"], 0.0)

    cooldown = max(12.0, base_cooldown * (exp_mult if exp_mult is not None else 1.0))
    hb_elapsed = time.monotonic() - last_comment_at
    if snapshot.get("event") == "heartbeat" and hb_elapsed < cooldown:
        if trace is not None:
            diag_log.emit("DROP_HB_COOLDOWN", f"elapsed_s={hb_elapsed:.1f} < cooldown_s={cooldown:.1f}", trace=trace)
        return Result(dict(FALLBACK_ACTION), personas.current()["ollama_model"], 0.0)

    t_lock_req = time.perf_counter()
    with _decide_lock:
        lock_wait_ms = int(round((time.perf_counter() - t_lock_req) * 1000.0))
        stale_lk, stale_lk_reason = _is_stale_combat_event(ev, rx_mono, snapshot=snapshot)
        if stale_lk:
            if trace is not None:
                diag_log.emit("DROP_STALE", f"stage=in_lock lock_wait_ms={lock_wait_ms} reason={stale_lk_reason}", trace=trace)
            return Result(dict(FALLBACK_ACTION), personas.current()["ollama_model"], 0.0)

        cfg_cur = personas.current()
        llm_uses_kobold = will_use_kobold_llm(cfg_cur)
        kobold_llm_url = str(cfg_cur.get("koboldcpp_url", "http://127.0.0.1:5001") or "http://127.0.0.1:5001").rstrip("/")
        same_single_kobold = bool(
            voice
            and voice.use_kobold_tts
            and llm_uses_kobold
            and voice.kobold_tts_url.rstrip("/") == kobold_llm_url
        )

        synth_wait_ms = 0
        if (not is_chat or same_single_kobold) and voice:
            t_syn0 = time.monotonic()
            max_syn_wait = 6.0 if is_chat else (2.0 if ev in ("combat_taunt", "combat_start") else 18.0)
            while (voice._currently_synthesizing or not voice._synth_queue.empty()) and (time.monotonic() - t_syn0) < max_syn_wait:
                if not is_chat:
                    stale_sw, stale_sw_reason = _is_stale_combat_event(ev, rx_mono, snapshot=snapshot)
                    if stale_sw:
                        if trace is not None:
                            diag_log.emit("DROP_STALE", f"stage=synth_wait reason={stale_sw_reason}", trace=trace)
                        return Result(dict(FALLBACK_ACTION), cfg_cur["ollama_model"], 0.0)
                time.sleep(0.1)
            synth_wait_ms = int(round((time.monotonic() - t_syn0) * 1000.0))
            if ev in ("combat_taunt", "combat_start") and (voice._currently_synthesizing or not voice._synth_queue.empty()):
                if trace is not None:
                    diag_log.emit("DROP_STALE_BUSY", f"stage=synth_wait synth_wait_ms={synth_wait_ms}", trace=trace)
                return Result(dict(FALLBACK_ACTION), cfg_cur["ollama_model"], 0.0)

        queued_behind_speech = bool(not is_chat and voice and voice.is_speaking(cooldown_s=0.20))
        if queued_behind_speech and ev in ("combat_taunt", "combat_start"):
            if trace is not None:
                diag_log.emit("DROP_STALE_BUSY", f"stage=pre_llm lucy_speaking=True lock_wait_ms={lock_wait_ms}", trace=trace)
            return Result(dict(FALLBACK_ACTION), personas.current()["ollama_model"], 0.0)
        if queued_behind_speech:
            print(
                f"[Cola] Encolando '{ev}' detrás de la frase actual de Lucy (preparando siguiente respuesta)...",
                flush=True,
            )

        state = load_state()

        if snapshot.get("event") == "summoned" and state.get("sessions") and not greeted:
            snapshot = {
                **snapshot,
                "event": "reunion",
                "last_together": memory.since_last_session(state),
            }

        if snapshot.get("event") in ("summoned", "reunion"):
            greeted = True

        lines = snapshot.get("recent_lines") or []
        snapshot = {
            **snapshot,
            "recent_lines": (said_lately + [l for l in lines if l not in said_lately])[-8:],
            "chat_history": list(chat_history[-6:]),
        }

        okey_mode = personas.okey_dokey_mode()
        if okey_mode == "off":
            allow_okey = False
            if cfg_cur["variety_mode"] and snapshot.get("event") not in STYLE_EXEMPT:
                style_key = pick_line_style(state)
                if style_key == "okey_dokey":
                    style_key = "golden_rule"
                snapshot = {
                    **snapshot,
                    "line_style_key": style_key,
                    "line_style": LINE_STYLES[style_key][1],
                    "allow_okey_dokey": False,
                }
            else:
                snapshot = {**snapshot, "allow_okey_dokey": False}
        elif cfg_cur["variety_mode"] and snapshot.get("event") not in STYLE_EXEMPT:
            style_key = pick_line_style(state)
            allow_okey = style_key == "okey_dokey" or (okey_mode == "normal" and snapshot.get("event") == "combat_start")
            snapshot = {
                **snapshot,
                "line_style_key": style_key,
                "line_style": LINE_STYLES[style_key][1],
                "allow_okey_dokey": allow_okey,
            }
        else:
            ev_now = snapshot.get("event")
            if ev_now == "player_chat":
                has_order = bool(snapshot.get("executed_order_note"))
                prob = 0.28 if okey_mode == "normal" else 0.10
                allow_okey = True if has_order else (random.random() < prob)
            else:
                allow_okey = ev_now in ("summoned", "reunion")
            snapshot = {**snapshot, "allow_okey_dokey": allow_okey}

        dist = snapshot.get("companion", {}).get("distance_m", 2.0)
        speaker_name = cfg_cur["name"]
        streamed_clauses: list[str] = []
        use_ingame_fuz = bool(voice and voice.can_use_ingame_fuz_audio(dist))
        can_stream_voice_live = bool(
            voice
            and voice.enabled
            and (voice.kokoro is not None or voice.use_kobold_tts)
            and not same_single_kobold
            and (not use_ingame_fuz or personas.fuz_clause_streaming_enabled())
        )
        voice_dispatched_live = False

        def _on_clause(clause: str) -> None:
            nonlocal voice_dispatched_live
            streamed_clauses.append(clause)
            partial_text = " ".join(streamed_clauses)
            if hud:
                hud.show(speaker_name, partial_text)
            if can_stream_voice_live:
                voice.speak_clause(clause, distance_m=dist, trace=trace)
                voice_dispatched_live = True
            if stream_cb:
                stream_cb(partial_text)

        buffer_for_anti_dup = (not is_chat) and (snapshot.get("event") in _ANTI_DUP_BUFFERED_EVENTS)
        use_live_clause_cb = (voice or hud or stream_cb) and not queued_behind_speech and not buffer_for_anti_dup
        if trace is not None:
            diag_log.emit(
                "3.DECIDE_LOCK",
                (
                    f"lock_wait_ms={lock_wait_ms} synth_wait_ms={synth_wait_ms} "
                    f"queued_behind_speech={queued_behind_speech} live_stream={bool(use_live_clause_cb)} "
                    f"same_single_kobold={same_single_kobold} prefer_fuz={use_ingame_fuz}"
                ),
                trace=trace,
            )
        if voice and not queued_behind_speech:
            voice.begin_stream()
        try:
            result = decide(
                state,
                snapshot,
                timeout_s=30.0 if is_chat else 20.0,
                on_clause=_on_clause if use_live_clause_cb else None,
                trace=trace,
            )

            say_raw = (result.decision.get("say") or "").strip()
            say_raw = re.sub(r"[^\x00-\xFF¡¿«»—–’'\"…]+", "", say_raw).strip()
            say_raw = re.sub(r"\s{2,}", " ", say_raw)
            if not allow_okey and say_raw:
                say_raw = re.sub(r"^(¡?okey[- ]?dokey!?|¡?oki[- ]?doki!?)[!.,]?\s*", "", say_raw, flags=re.IGNORECASE).strip()
                if say_raw:
                    say_raw = say_raw[0].upper() + say_raw[1:]
            result.decision["say"] = say_raw

            if (
                not is_chat
                and not result.streamed_voice
                and say_raw
                and repeats(say_raw, said_lately)
            ):
                retry_snap = {
                    **snapshot,
                    "recent_lines": (said_lately + [say_raw])[-10:],
                    "_temp_override": min(1.15, float(cfg_cur.get("llm_temperature", 0.55)) + 0.25),
                }
                retry_res = decide(state, retry_snap, timeout_s=18.0, on_clause=None, trace=trace)
                retry_say = re.sub(r"\s{2,}", " ", re.sub(r"[^\x00-\xFF¡¿«»—–’'\"…]+", "", (retry_res.decision.get("say") or "").strip())).strip()
                if not allow_okey and retry_say:
                    retry_say = re.sub(r"^(¡?okey[- ]?dokey!?|¡?oki[- ]?doki!?)[!.,]?\s*", "", retry_say, flags=re.IGNORECASE).strip()
                    if retry_say:
                        retry_say = retry_say[0].upper() + retry_say[1:]
                if retry_say and not repeats(retry_say, said_lately):
                    retry_res.decision["say"] = retry_say
                    result = retry_res

            p_name = personas.player_name()
            say_text = (result.decision.get("say") or "").strip()
            if not say_text and is_chat:
                if result.error:
                    if trace is not None:
                        diag_log.emit(
                            "5B.LLM_ERR",
                            f"model={result.model} err={str(result.error)[:180]}",
                            trace=trace,
                            event="player_chat",
                        )
                    print(f"[Bridge-ES] Error de LLM en chat ({result.model}): {result.error}", flush=True)
                    if hud:
                        hud.add_chat_message(
                            "status",
                            "",
                            f"⚠️ Error del backend de IA local ({result.model}): {str(result.error)[:140]}. "
                            "Comprueba que KoboldCpp/Ollama esté activo (si usas KoboldCpp v1.125.1 pocket_tts, vuelve a v1.124.2 o usa tts_backend = kokoro_onnx).",
                        )
                else:
                    say_text = (
                        "¡Oki-doki! Soy Lucy MacLean, del Refugio 33 en Santa Mónica. Salí a la superficie para rescatar a mi padre Hank "
                        "y ahora recorro la Commonwealth contigo siguiendo la Regla de Oro. ¡Pregúntame lo que quieras!"
                    )
                    result.decision["say"] = say_text
                    result.error = ""
                    result.problems = []

            if say_text and queued_behind_speech and voice:
                max_q_wait = 6.0 if ev == "combat_kill" else 25.0
                t_wait_q = time.monotonic()
                while voice.is_speaking(cooldown_s=0.20) and (time.monotonic() - t_wait_q) < max_q_wait:
                    time.sleep(0.05)

            if say_text and not is_chat and not voice_dispatched_live:
                stale_post, stale_post_reason = _is_stale_combat_event(ev, rx_mono, snapshot=snapshot)
                if stale_post:
                    if trace is not None:
                        diag_log.emit("DROP_STALE", f"stage=post_llm_wait reason={stale_post_reason} dropped_say={say_text!r}", trace=trace)
                    return Result(dict(FALLBACK_ACTION), result.model, result.latency_s)

            if say_text:
                said_lately.append(say_text)
                del said_lately[:-12]
                last_comment_at = time.monotonic()
                if ev in BARK_EVENT_COOLDOWNS:
                    _last_bark_event_at[ev] = last_comment_at
                if is_chat and snapshot.get("player_text"):
                    chat_history.append({"speaker": f"{p_name} (Refugio 111)", "text": snapshot["player_text"]})
                    chat_history.append({"speaker": "Lucy MacLean", "text": say_text})
                    del chat_history[:-12]

            if not result.error and not result.problems:
                with memory._lock:
                    st = apply_decision(load_state(), result.decision)
                    if is_chat and snapshot.get("player_text") and say_text:
                        note = f"Charla en {snapshot.get('location_name', 'Commonwealth')}: {p_name} me preguntó \"{snapshot['player_text'][:120]}\" y le respondí \"{say_text[:280]}\"."
                        journal = st.get("journal", [])
                        journal.append(note)
                        st["journal"] = journal[-10:]
                    save_state(st)
                if say_text:
                    if hud:
                        hud.show(speaker_name, say_text)
                        if is_chat:
                            hud.add_chat_message(
                                "status",
                                "",
                                "● Listo — Escribe tu siguiente mensaje para Lucy y pulsa ENTER (o ESC/F8 para volver a Fallout 4).",
                            )
                    if voice and (not voice_dispatched_live or queued_behind_speech):
                        voice.speak(say_text, distance_m=dist, trace=trace)
        finally:
            if voice and not queued_behind_speech:
                voice.end_stream()

        clean_log_snap = {k: v for k, v in snapshot.items() if not str(k).startswith("_")}
        log_turn(
            {
                "at": datetime.now(timezone.utc).isoformat(),
                "model": result.model,
                "snapshot": clean_log_snap,
                "decision": result.decision,
                "latency_s": round(result.latency_s, 3),
                "ttfa_s": result.ttfa_s,
                "tokens_per_s": result.tokens_per_s,
                "error": result.error,
                "problems": result.problems,
            }
        )
        return result


def _detect_chat_companion_order(player_text: str) -> tuple[str, str] | None:
    """Detecta órdenes directas de movimiento en el Chat F8 y devuelve (signal_cmd, prompt_note)."""
    low = re.sub(r"\s+", " ", (player_text or "").lower()).strip()
    if not low or "?" in low or "¿" in low:
        return None
    if "sanctuary" in low and any(w in low for w in ("ve", "vete", "espera", "espérame", "esperame", "adelántate", "adelantate", "ve hacia", "dirígete", "go", "head", "wait")):
        return (
            "send_sanctuary",
            "Has aceptado la orden del jugador de dirigirte a Sanctuary Hills y esperarle allí.",
        )
    wait_phrases = (
        "espera aquí",
        "espera aqui",
        "espérame aquí",
        "esperame aqui",
        "quédate aquí",
        "quedate aqui",
        "no me sigas",
        "deja de seguirme",
        "no te muevas",
        "mantén la posición",
        "wait here",
        "stay here",
        "don't follow",
    )
    if any(p in low for p in wait_phrases) or (re.search(r"\b(espera|espérame|quédate|quedate)\b", low) and len(low.split()) <= 5):
        return (
            "wait_here",
            "Has dejado de seguir al jugador y te quedas esperando aquí mismo.",
        )
    follow_phrases = (
        "sígueme",
        "sigueme",
        "ven conmigo",
        "acompáñame",
        "acompañame",
        "vamos juntos",
        "vuelve a seguirme",
        "follow me",
        "come with me",
    )
    if any(p in low for p in follow_phrases):
        return (
            "follow_me",
            "Ahora vuelves a seguir activamente al jugador.",
        )
    return None


def handle_player_chat(
    player_text: str,
    hud: SubtitleHUD | None = None,
    voice: LocalVoice | None = None,
    stream_cb: Callable[[str], None] | None = None,
) -> Result:
    """Procesa un mensaje libre en español enviado desde la ventana de chat F8."""
    global _unconnected_chat_warned
    player_text = (player_text or "").strip()
    if not player_text:
        return Result(dict(FALLBACK_ACTION), personas.current()["ollama_model"], 0.0)
    if voice is not None:
        voice._interrupted_until = 0.0
        voice._interrupt_event.clear()

    if not last_live_snapshot.get("_telemetry_live") and not _unconnected_chat_warned:
        _unconnected_chat_warned = True
        print(
            "[Telemetría] Nota: Aún no se han recibido datos en vivo de LucyCompanionFO4.esp. "
            "Asegúrate de haber cargado partida en Fallout 4 y de tener activado LucyCompanionFO4.esp (+ Main.ba2 + Scripts\\) en Fallout 4\\Data o en tu gestor de mods.",
            flush=True,
        )

    p_name = personas.player_name()
    order_hit = _detect_chat_companion_order(player_text)
    exec_note = ""
    if order_hit is not None:
        sig_cmd, exec_note = order_hit
        emit_companion_command_signal(sig_cmd)
        comp_d = dict(last_live_snapshot.get("companion") or {})
        if sig_cmd == "send_sanctuary":
            comp_d["stance"] = "waiting_sanctuary"
        elif sig_cmd == "wait_here":
            comp_d["stance"] = "waiting"
        elif sig_cmd == "follow_me":
            comp_d["stance"] = "following"
        last_live_snapshot["companion"] = comp_d
        print(f"[Order Bridge] Orden de Chat -> Fallout 4: {sig_cmd}", flush=True)

    chat_rx_mono = time.monotonic()
    chat_trace = diag_log.new_trace("player_chat", ev_src="chat_hud", t0_mono=chat_rx_mono)
    diag_log.emit("1.CHAT_RX", f"player={p_name!r} text={player_text!r}", trace=chat_trace)
    chat_snap = {
        **last_live_snapshot,
        "event": "player_chat",
        "player_text": player_text,
        "executed_order_note": exec_note,
        "recent_events": [f'{p_name} te dice: "{player_text}"'],
        "_rx_mono": chat_rx_mono,
        "_trace": chat_trace,
    }
    res = process_snapshot(chat_snap, hud=hud, voice=voice, stream_cb=stream_cb)
    if res.decision.get("say"):
        print(
            f"\n[CHAT-ES | TTFA {res.ttfa_s:.2f}s | Total {res.latency_s:.2f}s | {res.tokens_per_s} tok/s]\n"
            f"  {p_name} : \"{player_text}\"\n"
            f"  Lucy: \"{res.decision['say']}\"",
            flush=True,
        )
    return res


class BridgeHandler(BaseHTTPRequestHandler):
    hud: SubtitleHUD = None
    voice: LocalVoice = None

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        body = json.loads(self.rfile.read(length).decode("utf-8")) if length else {}

        if self.path == "/open_chat":
            if self.hud:
                self.hud.open_chat()
            payload = json.dumps({"ok": True, "hud_active": bool(self.hud), "companion": "lucy"}, ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            return

        if self.path == "/chat_stream":
            text = body.get("text", "")
            if self.hud:
                self.hud.add_chat_message("player", f"{personas.player_name()} (Refugio 111)", text)
            self.send_response(200)
            self.send_header("Content-Type", "application/x-ndjson; charset=utf-8")
            self.end_headers()

            def _send_partial(partial_say: str) -> None:
                try:
                    line = json.dumps({"type": "partial", "say": partial_say}, ensure_ascii=False) + "\n"
                    self.wfile.write(line.encode("utf-8"))
                    self.wfile.flush()
                except Exception:
                    pass

            res = handle_player_chat(text, hud=self.hud, voice=self.voice, stream_cb=_send_partial)
            try:
                done_line = (
                    json.dumps(
                        {"type": "done", "decision": res.decision, "ttfa_s": res.ttfa_s, "latency_s": res.latency_s},
                        ensure_ascii=False,
                    )
                    + "\n"
                )
                self.wfile.write(done_line.encode("utf-8"))
                self.wfile.flush()
            except Exception:
                pass
            return

        if self.path == "/chat":
            text = body.get("text", "")
            if self.hud:
                self.hud.add_chat_message("player", f"{personas.player_name()} (Refugio 111)", text)
            res = handle_player_chat(text, hud=self.hud, voice=self.voice)
        elif self.path == "/decide":
            snapshot = body.get("snapshot", body)
            res = process_snapshot(snapshot, hud=self.hud, voice=self.voice)
        else:
            self.send_error(404)
            return
        payload = json.dumps(res.decision, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, *args):
        pass


def _parse_snap_line(line: str, marker: str) -> dict | None:
    try:
        json_part = line.split(marker, 1)[1].strip()
        json_part = re.sub(r":\s*True\b", ":true", json_part)
        json_part = re.sub(r":\s*False\b", ":false", json_part)
        json_part = re.sub(r":\s*None\b", ":null", json_part)
        return json.loads(json_part)
    except Exception:
        return None


def _snap_priority(snap: dict) -> int:
    ev = snap.get("event", "heartbeat")
    if ev == "telemetry_sync":
        return 0
    if ev in ("hotkey", "open_chat"):
        return 4
    if ev in (
        "combat_start",
        "combat_kill",
        "combat_taunt",
        "combat_end",
        "recruited",
        "dismissed",
        "summoned",
        "companion_hurt",
        "player_hurt",
        "affinity_love",
        "affinity_max_perk",
        "affinity_like",
        "affinity_dislike",
        "affinity_hate",
    ):
        return 3
    if ev != "heartbeat":
        return 2
    return 1


def _preload_latest_snapshot_from_logs(max_age_s: float = 2700.0) -> bool:
    """Carga silenciosamente el último [LUCY_SNAPSHOT] de los logs Papyrus al arrancar sin hablar."""
    global last_live_snapshot, _telemetry_connected_logged, _last_logged_telemetry_loc
    marker = "[LUCY_SNAPSHOT]"
    candidates: list[tuple[float, Path]] = []
    now = time.time()
    for log_path in FO4_USER_LOGS:
        try:
            if log_path.is_file():
                st = log_path.stat()
                if st.st_size > 0 and (now - st.st_mtime) <= max_age_s:
                    candidates.append((st.st_mtime, log_path))
        except OSError:
            continue
    if not candidates:
        return False
    candidates.sort(key=lambda item: item[0], reverse=True)
    for _, log_path in candidates:
        try:
            with log_path.open("rb") as f:
                f.seek(0, 2)
                sz = f.tell()
                f.seek(max(0, sz - 131072))
                tail = f.read().decode("utf-8", errors="replace")
            snap_lines = [ln for ln in tail.splitlines() if marker in ln]
            if not snap_lines:
                continue
            parsed = _parse_snap_line(snap_lines[-1], marker)
            if not parsed:
                continue
            enriched = enrich_papyrus_snapshot(parsed)
            enriched["_telemetry_live"] = True
            _sync_progression_from_snapshot(enriched)
            last_live_snapshot = dict(enriched)
            loc_now = (enriched.get("world") or {}).get("location") or enriched.get("location_name") or "Commonwealth"
            wthr_now = (enriched.get("world") or {}).get("weather") or enriched.get("weather") or "Cielo despejado"
            _telemetry_connected_logged = True
            _last_logged_telemetry_loc = loc_now
            print(f"[Telemetría] Instantánea en vivo de Fallout 4 precargada -> Ubicación: '{loc_now}' | Clima: '{wthr_now}'", flush=True)
            return True
        except Exception:
            continue
    return False


def _merge_pending_snapshot(pending: list[dict], snap_item: dict, max_items: int = 3) -> list[dict]:
    """Encola una instantánea por prioridad, purgando heartbeats viejos o líneas de combate superadas."""
    ev_name = snap_item.get("event", "heartbeat")
    out: list[dict] = []
    for s in pending:
        s_ev = s.get("event", "heartbeat")
        drop_reason = ""
        if s_ev == ev_name:
            drop_reason = f"replaced_by_newer_{ev_name}"
        elif ev_name != "heartbeat" and s_ev == "heartbeat":
            drop_reason = f"preempted_by_{ev_name}"
        elif ev_name == "combat_end" and s_ev in ("combat_start", "combat_taunt"):
            drop_reason = "superseded_by_combat_end"
        elif ev_name == "combat_kill" and s_ev == "combat_taunt":
            drop_reason = "superseded_by_combat_kill"
        if drop_reason:
            tr = s.get("_trace")
            if tr is not None:
                diag_log.emit("DROP_SUPERSEDED", f"reason={drop_reason}", trace=tr)
            continue
        out.append(s)
    out.append(snap_item)
    out.sort(key=_snap_priority, reverse=True)
    if len(out) > max_items:
        for dropped in out[max_items:]:
            tr = dropped.get("_trace")
            if tr is not None:
                diag_log.emit("DROP_SUPERSEDED", "reason=queue_overflow", trace=tr)
    return out[:max_items]


def watch_papyrus_log(hud: SubtitleHUD, voice: LocalVoice) -> None:
    marker = "[LUCY_SNAPSHOT]"
    diag_marker = "[LUCY_DIAG]"
    last_sizes: dict[Path, int] = {
        log_path: (log_path.stat().st_size if log_path.exists() else 0)
        for log_path in FO4_USER_LOGS
    }
    print(
        "[Watcher-ES] Escuchando logs Papyrus de Fallout 4 y Fallout 4 VR:\n  - "
        + "\n  - ".join(str(p) for p in FO4_USER_LOGS[:2]),
        flush=True,
    )
    _preload_latest_snapshot_from_logs()

    dispatch_lock = threading.Lock()
    dispatch_cv = threading.Condition(dispatch_lock)
    pending_snaps: list[dict] = []

    def _enqueue_snapshot(snap_item: dict) -> None:
        with dispatch_cv:
            pending_snaps[:] = _merge_pending_snapshot(pending_snaps, snap_item, max_items=3)
            dispatch_cv.notify()

    def _dispatch_worker() -> None:
        while True:
            with dispatch_cv:
                while not pending_snaps:
                    dispatch_cv.wait()
                snap_item = pending_snaps.pop(0)
            try:
                res = process_snapshot(snap_item, hud=hud, voice=voice)
                if res.decision.get("say"):
                    print(
                        f"\n[TTFA {res.ttfa_s:.2f}s | Total {res.latency_s:.2f}s | {res.tokens_per_s} tok/s | {res.decision['mood']}] "
                        f"Lucy: \"{res.decision['say']}\"",
                        flush=True,
                    )
            except Exception as e:
                print(f"[Dispatcher-ES] Error procesando '{snap_item.get('event')}': {e}", flush=True)

    threading.Thread(target=_dispatch_worker, daemon=True).start()

    while True:
        time.sleep(0.02)
        for log_path in FO4_USER_LOGS:
            if not log_path.exists():
                continue
            size = log_path.stat().st_size
            last_size = last_sizes.get(log_path, 0)
            if size < last_size:
                last_size = 0
            if size == last_size:
                continue
            try:
                with log_path.open("r", encoding="utf-8", errors="replace") as f:
                    f.seek(last_size)
                    new_text = f.read()
                    last_sizes[log_path] = f.tell()
                raw_lines = new_text.splitlines()
                for line in raw_lines:
                    if diag_marker in line:
                        d_parsed = _parse_snap_line(line, diag_marker)
                        if d_parsed is not None:
                            diag_log.log_papyrus_diag(d_parsed, fo4_log_ts=_extract_fo4_log_ts(line))
                snap_lines = [line for line in raw_lines if marker in line]
                if snap_lines:
                    parsed: list[dict] = []
                    for l in snap_lines:
                        s = _parse_snap_line(l, marker)
                        if s is None:
                            continue
                        rx_now = time.monotonic()
                        fo4_ts = _extract_fo4_log_ts(l)
                        s["_rx_mono"] = rx_now
                        s["_fo4_log_ts"] = fo4_ts
                        ev_s = s.get("event", "heartbeat")
                        pl_c = bool((s.get("player") or {}).get("in_combat") or (s.get("companion") or {}).get("in_combat"))
                        if ev_s == "telemetry_sync":
                            diag_log.emit(
                                "0.TELEMETRY_SYNC",
                                f"in_combat={pl_c} in_menu={s.get('in_menu')} loc_fid={s.get('loc_fid')} papyrus_ms={s.get('papyrus_ms', '?')} fo4_ts='{fo4_ts}'",
                                event="telemetry_sync",
                            )
                        else:
                            tr = diag_log.new_trace(
                                ev_s,
                                ev_src=str(s.get("ev_src") or ev_s),
                                t0_mono=rx_now,
                                papyrus_ms=s.get("papyrus_ms"),
                                fo4_log_ts=fo4_ts,
                            )
                            s["_trace"] = tr
                            diag_log.emit(
                                "1.PAPYRUS_RX",
                                (
                                    f"src={tr.ev_src} papyrus_ms={s.get('papyrus_ms', '?')} fo4_ts='{fo4_ts}' "
                                    f"lucy_talking={s.get('lucy_talking')} vanilla_busy={s.get('vanilla_busy')} "
                                    f"in_combat={pl_c} in_menu={s.get('in_menu')} ev_rt={s.get('ev_rt')} emit_rt={s.get('emit_rt')}"
                                ),
                                trace=tr,
                            )
                        parsed.append(s)
                    if not parsed:
                        continue
                    non_hb = [s for s in parsed if s.get("event", "heartbeat") not in ("heartbeat", "telemetry_sync")]
                    inline_syncs = [s for s in parsed if s.get("event", "heartbeat") == "telemetry_sync"]
                    if inline_syncs and (not non_hb or parsed[-1].get("event", "heartbeat") == "telemetry_sync"):
                        process_snapshot(inline_syncs[-1], hud=hud, voice=voice)
                    if non_hb:
                        by_ev: dict[str, dict] = {}
                        for s in non_hb:
                            ev_k = s.get("event", "heartbeat")
                            prev_s = by_ev.get(ev_k)
                            if prev_s is not None and prev_s.get("_trace") is not None:
                                diag_log.emit("DROP_SUPERSEDED", f"reason=batch_dup_{ev_k}", trace=prev_s["_trace"])
                            by_ev[ev_k] = s
                        batch_snaps = sorted(by_ev.values(), key=_snap_priority, reverse=True)
                        for dropped in batch_snaps[3:]:
                            if dropped.get("_trace") is not None:
                                diag_log.emit("DROP_SUPERSEDED", "reason=batch_cap_3", trace=dropped["_trace"])
                        for snap_item in batch_snaps[:3]:
                            ev_name = snap_item.get("event", "heartbeat")
                            if ev_name in ("open_chat", "hotkey"):
                                process_snapshot(snap_item, hud=hud, voice=voice)
                            else:
                                _enqueue_snapshot(snap_item)
                    elif parsed[-1].get("event", "heartbeat") == "heartbeat":
                        _enqueue_snapshot(parsed[-1])
            except Exception as e:
                print(f"[Watcher-ES] Error leyendo log ({log_path.name}): {e}", flush=True)


def run_server() -> None:
    cfg = personas.current()
    companion_dir = getattr(personas, "COMPANIONS_DIR", getattr(personas, "COMPANION_DIR", HERE / "companions"))
    ini_file = companion_dir / "lucy" / "companion.ini"
    custom_ini = companion_dir / "lucy" / "companion_custom.ini"
    model_banner = (
        f"KoboldCpp ({get_kobold_model_name(cfg.get('koboldcpp_url', 'http://127.0.0.1:5001'))})"
        if will_use_kobold_llm(cfg)
        else cfg["ollama_model"]
    )
    print(
        f"=== Puente IA Local (ESPAÑOL): {cfg['full_name']} | Modelo: {model_banner} | Voz: {cfg['kokoro_voice']} ({cfg['language']}) ===",
        flush=True,
    )
    print(
        f"[Config] Cargado {ini_file} (+ {custom_ini.name}) | "
        f"chat_hotkey='{cfg.get('chat_hotkey', 'F8')}' | player_name='{cfg['player_name']}' | "
        f"subtitles_enabled={cfg['subtitles_enabled']} | llm_backend='{cfg['llm_backend']}' | "
        f"tts_backend='{cfg['tts_backend']}' | verbose_logging={cfg['verbose_logging']}",
        flush=True,
    )
    if cfg.get("verbose_logging"):
        diag_log.emit(
            "CONFIG",
            f"Log de diagnóstico detallado activo -> {diag_log.get_log_path()}",
            force=True,
        )
    forms_db = build_or_load_forms_db()
    print(f"[Resolver-ES] Cargados {len(forms_db)} FormIDs de Fallout 4.", flush=True)
    rag_db = get_lore_rag()
    print(f"[LoreRAG-ES] Base RAG SQLite lista ({len(rag_db._docs)} bloques canónicos en español activos).", flush=True)
    voice = LocalVoice()
    hud = SubtitleHUD(
        enabled=True,
        on_player_chat=lambda msg: handle_player_chat(msg, hud=hud, voice=voice),
    )
    voice_in = VoiceInputController(
        hud=hud,
        voice=voice,
        on_transcribed=lambda msg: handle_player_chat(msg, hud=hud, voice=voice),
    )
    BridgeHandler.hud = hud
    BridgeHandler.voice = voice

    try:
        if cfg.get("llm_backend") != "koboldcpp":
            ensure_ollama_running()
        w_res = decide(load_state(), {"event": "summoned", "recent_events": ["Calentamiento inicial."]}, timeout_s=25.0)
        if w_res.error:
            print(f"[Warmup-ES] Aviso: error de warmup en {w_res.model}: {w_res.error}", flush=True)
        else:
            print(
                f"[Warmup-ES] Modelo {w_res.model} listo: "
                f"{w_res.latency_s:.2f}s ({w_res.tokens_per_s} tok/s).",
                flush=True,
            )
    except Exception as e:
        print(f"[Warmup-ES] Nota: {e}", flush=True)

    if voice and voice.use_kobold_tts:
        threading.Thread(target=voice.prewarm_kobold_tts_after_llm, daemon=True).start()

    threading.Thread(target=watch_papyrus_log, args=(hud, voice), daemon=True).start()
    server = None
    bound_port = PORT
    for cand_port in (PORT, 7778, 7779, 7780, 7781, 7782):
        try:
            server = ThreadingHTTPServer((HOST, cand_port), BridgeHandler)
            bound_port = cand_port
            if cand_port != PORT:
                print(
                    f"[Server] Nota: El puerto {PORT} ya está en uso (p. ej. por el puente de Piper); "
                    f"asignado automáticamente http://{HOST}:{bound_port} para que ambos puentes funcionen a la vez.",
                    flush=True,
                )
            break
        except OSError:
            continue
    if server is None:
        server = ThreadingHTTPServer((HOST, 0), BridgeHandler)
        bound_port = server.server_address[1]
    print(f"Servidor Español activo en http://{HOST}:{bound_port}/decide y /chat_stream", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    run_server()
