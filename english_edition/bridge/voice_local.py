"""Synchronous Clause-Streaming Local Voice Engine supporting both Kokoro-ONNX (82M) and KoboldCpp (audio.cpp TTS).

Runs 100% locally with zero GPU contention for Fallout 4 & Fallout 4 VR.
Splits each companion line into natural clauses so the first clause ("Okey-dokey!",
"Oh, sugar!", etc.) finishes synthesizing in ~180 ms and begins playing immediately
while subsequent clauses synthesize in parallel in the background.
"""

from array import array
import ctypes
import hashlib
import http.client
import importlib
import json
import math
import os
import queue
import re
import socket
import struct
import sys
import threading
import time
import urllib.error
import urllib.request
import winsound
from pathlib import Path

# Ensure eSpeak NG path is configured on Windows before importing kokoro_onnx
for _espeak_candidate in (
    Path(r"C:\Program Files\eSpeak NG"),
    Path(r"C:\Program Files (x86)\eSpeak NG"),
):
    if _espeak_candidate.exists():
        os.environ.setdefault("PHONEMIZER_ESPEAK_PATH", str(_espeak_candidate))
        _dll = _espeak_candidate / "libespeak-ng.dll"
        if _dll.exists():
            os.environ.setdefault("PHONEMIZER_ESPEAK_LIBRARY", str(_dll))
        break

try:
    import numpy as np
except ImportError:
    np = None

import diag_log
import personas
from lip_sync import FalloutLipSyncDriver, wav_duration_seconds

HERE = Path(__file__).resolve().parent
LOCAL_MODELS_DIR = HERE / "models" / "kokoro"
USER_CACHE_MODELS_DIR = Path.home() / ".lucy_ai_bridge" / "models" / "kokoro"
SHARED_PIPER_CACHE_DIR = Path.home() / ".piper_ai_bridge" / "models" / "kokoro"
FALLBACK_MODELS_DIR = Path(r"C:\proyectos_python\MisApps\Texto_a_voz")

_FAST_LIP_EVENTS = {
    "combat_kill",
    "combat_taunt",
    "combat_start",
    "combat_end",
    "companion_hurt",
    "ally_hurt",
    "player_hurt",
}


def _use_fast_lip(trace) -> bool:
    """Uses fast built-in Python waveform lip-sync for combat/damage barks so FaceFXWrapper never blocks playback."""
    return bool(trace is not None and getattr(trace, "event", "") in _FAST_LIP_EVENTS)


def _use_waveform_lip(trace) -> bool:
    """Determines whether to build fast in-Python waveform .lip instead of FaceFXWrapper/LipGenerator.

    Always True for combat/damage events; for narrative speech obeys companion.ini `lip_sync_mode`:
      - chat_only (default): LipGenerator only for `player_chat`; instant waveform for ambient remarks
      - waveform: instant waveform for all dialogue including `player_chat`
      - non_combat: LipGenerator for all dialogue (chat + ambient remarks)
    """
    if _use_fast_lip(trace):
        return True
    mode = personas.lip_sync_mode() if hasattr(personas, "lip_sync_mode") else "chat_only"
    if mode == "waveform":
        return True
    if mode == "non_combat":
        return False
    ev = str(getattr(trace, "event", "") or "").strip() if trace is not None else ""
    return ev != "player_chat"


def _is_kobold_tts_timeout(exc: BaseException) -> bool:
    reason = getattr(exc, "reason", None)
    for item in (exc, reason):
        if item is None:
            continue
        if isinstance(item, (TimeoutError, socket.timeout)):
            return True
        if isinstance(item, OSError) and getattr(item, "winerror", None) == 10060:
            return True
    return False


def _is_kobold_tts_crash_or_drop(exc: BaseException) -> bool:
    reason = getattr(exc, "reason", None)
    for item in (exc, reason):
        if item is None:
            continue
        if isinstance(
            item,
            (
                ConnectionRefusedError,
                ConnectionResetError,
                ConnectionAbortedError,
                BrokenPipeError,
                http.client.RemoteDisconnected,
            ),
        ):
            return True
        if isinstance(item, OSError):
            if getattr(item, "winerror", None) in (10053, 10054, 10061):
                return True
            if getattr(item, "errno", None) in (10053, 10054, 10061, 32, 104, 111):
                return True
    return False

KOKORO_RELEASE_BASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0"
KOKORO_AUTO_FILES = (
    ("voices-v1.0.bin", f"{KOKORO_RELEASE_BASE}/voices-v1.0.bin"),
    ("kokoro-v1.0.int8.onnx", f"{KOKORO_RELEASE_BASE}/kokoro-v1.0.int8.onnx"),
)

KOKORO_SAMPLE_RATE = 24000
KOKORO_MAX_PHONEME_LEN = 510
KOKORO_VOCAB: dict[str, int] = {
    ";": 1, ":": 2, ",": 3, ".": 4, "!": 5, "?": 6, "—": 9, "…": 10, '"': 11,
    "(": 12, ")": 13, "“": 14, "”": 15, " ": 16, "\u0303": 17, "ʣ": 18, "ʥ": 19,
    "ʦ": 20, "ʨ": 21, "ᵝ": 22, "\uab67": 23, "A": 24, "I": 25, "O": 31, "Q": 33,
    "S": 35, "T": 36, "W": 39, "Y": 41, "ᵊ": 42, "a": 43, "b": 44, "c": 45,
    "d": 46, "e": 47, "f": 48, "h": 50, "i": 51, "j": 52, "k": 53, "l": 54,
    "m": 55, "n": 56, "o": 57, "p": 58, "q": 59, "r": 60, "s": 61, "t": 62,
    "u": 63, "v": 64, "w": 65, "x": 66, "y": 67, "z": 68, "ɑ": 69, "ɐ": 70,
    "ɒ": 71, "æ": 72, "β": 75, "ɔ": 76, "ɕ": 77, "ç": 78, "ɖ": 80, "ð": 81,
    "ʤ": 82, "ə": 83, "ɚ": 85, "ɛ": 86, "ɜ": 87, "ɟ": 90, "ɡ": 92, "ɥ": 99,
    "ɨ": 101, "ɪ": 102, "ʝ": 103, "ɯ": 110, "ɰ": 111, "ŋ": 112, "ɳ": 113,
    "ɲ": 114, "ɴ": 115, "ø": 116, "ɸ": 118, "θ": 119, "œ": 120, "ɹ": 123,
    "ɾ": 125, "ɻ": 126, "ʁ": 128, "ɽ": 129, "ʂ": 130, "ʃ": 131, "ʈ": 132,
    "ʧ": 133, "ʊ": 135, "ʋ": 136, "ʌ": 138, "ɣ": 139, "ɤ": 140, "χ": 142,
    "ʎ": 143, "ʒ": 147, "ʔ": 148, "ˈ": 156, "ˌ": 157, "ː": 158, "ʰ": 162,
    "ʲ": 164, "↓": 169, "→": 171, "↗": 172, "↘": 173, "ᵻ": 177,
}


def _build_kokoro_onnx_inputs(sess, padded, v_slice, speed: float) -> dict:
    """Builds the ONNX Runtime input dict matching the exact tensor names and dtypes declared by the loaded Kokoro ONNX graph."""
    meta = {i.name: (i.type or "") for i in sess.get_inputs()}
    tok_key = "input_ids" if "input_ids" in meta else "tokens"
    tok_type = meta.get(tok_key, "tensor(int64)")
    tok_dtype = np.int32 if "int32" in tok_type else np.int64

    style_type = meta.get("style", "tensor(float)")
    style_dtype = np.float16 if "float16" in style_type else np.float32
    style_arr = np.array(v_slice, dtype=style_dtype)
    if style_arr.ndim == 1:
        style_arr = style_arr.reshape(1, -1)

    speed_type = meta.get("speed", "tensor(float)")
    if "int32" in speed_type:
        speed_arr = np.array([speed], dtype=np.int32)
    elif "int64" in speed_type:
        speed_arr = np.array([speed], dtype=np.int64)
    elif "float16" in speed_type:
        speed_arr = np.array([speed], dtype=np.float16)
    else:
        speed_arr = np.ones(1, dtype=np.float32) * float(speed)

    return {
        tok_key: np.array(padded, dtype=tok_dtype),
        "style": style_arr,
        "speed": speed_arr,
    }


class _DirectKokoroEngine:
    """Built-in Kokoro-ONNX runner using onnxruntime + numpy + espeak-ng directly.

    Bypasses the `kokoro-onnx` PyPI package's `Requires-Python: <3.14` metadata restriction
    so Kokoro works natively on Python 3.10 through 3.14+ without pip backtracking errors.
    """

    def __init__(self, model_path: str, voices_path: str):
        import onnxruntime as rt

        providers = ["CPUExecutionProvider"]
        self.sess = rt.InferenceSession(model_path, providers=providers)
        self.voices = np.load(voices_path)
        self._input_names = {i.name for i in self.sess.get_inputs()}
        self._espeak_dll = None
        self._espeak_lock = threading.Lock()
        self._use_phonemizer = False
        self._init_phonemizer()

    def _init_phonemizer(self) -> None:
        lib_path = os.environ.get("PHONEMIZER_ESPEAK_LIBRARY")
        data_path = os.environ.get("PHONEMIZER_ESPEAK_PATH")
        try:
            import espeakng_loader

            if not lib_path:
                lib_path = espeakng_loader.get_library_path()
            if not data_path:
                data_path = espeakng_loader.get_data_path()
        except Exception:
            pass

        if not lib_path:
            for cand in (
                Path(r"C:\Program Files\eSpeak NG\libespeak-ng.dll"),
                Path(r"C:\Program Files (x86)\eSpeak NG\libespeak-ng.dll"),
            ):
                if cand.exists():
                    lib_path = str(cand)
                    if not data_path:
                        data_path = str(cand.parent)
                    break

        try:
            import phonemizer
            from phonemizer.backend.espeak.wrapper import EspeakWrapper

            if data_path:
                EspeakWrapper.set_data_path(data_path)
            if lib_path:
                EspeakWrapper.set_library(lib_path)
            self._phonemizer_mod = phonemizer
            self._use_phonemizer = True
            return
        except Exception:
            pass

        if not lib_path:
            raise RuntimeError("libespeak-ng.dll not found (install espeakng-loader or eSpeak NG).")

        dll = ctypes.CDLL(lib_path)
        dll.espeak_Initialize.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_char_p, ctypes.c_int]
        dll.espeak_Initialize.restype = ctypes.c_int
        dp_bytes = data_path.encode("utf-8") if data_path else None
        dll.espeak_Initialize(0, 0, dp_bytes, 0)
        dll.espeak_SetVoiceByName.argtypes = [ctypes.c_char_p]
        dll.espeak_SetVoiceByName.restype = ctypes.c_int
        dll.espeak_TextToPhonemes.argtypes = [ctypes.POINTER(ctypes.c_void_p), ctypes.c_int, ctypes.c_int]
        dll.espeak_TextToPhonemes.restype = ctypes.c_char_p
        self._espeak_dll = dll

    def _phonemize(self, text: str, lang: str = "en-us") -> str:
        text = text.strip()
        if not text:
            return ""
        if self._use_phonemizer:
            try:
                ph = self._phonemizer_mod.phonemize(
                    text, lang, preserve_punctuation=True, with_stress=True
                )
                return "".join(c for c in ph if c in KOKORO_VOCAB).strip()
            except Exception:
                pass
        if self._espeak_dll is None:
            return ""
        with self._espeak_lock:
            self._espeak_dll.espeak_SetVoiceByName(lang.encode("utf-8"))
            parts = re.split(r'([;:,.!?—…"()])', text)
            out: list[str] = []
            for part in parts:
                if not part or not part.strip():
                    continue
                if part in ';:,.!?—…"()':
                    out.append(part + " ")
                else:
                    raw = part.strip().encode("utf-8")
                    buf = ctypes.create_string_buffer(raw)
                    ptr = ctypes.c_void_p(ctypes.addressof(buf))
                    chunks: list[str] = []
                    while ptr.value:
                        res = self._espeak_dll.espeak_TextToPhonemes(ctypes.byref(ptr), 1, 2)
                        if res:
                            chunks.append(res.decode("utf-8", errors="ignore").strip())
                    if chunks:
                        out.append(" ".join(chunks))
            merged = re.sub(r"\s+([;:,.!?])", r"\1", " ".join(out))
            merged = re.sub(r"\s+", " ", merged).strip()
            return "".join(c for c in merged if c in KOKORO_VOCAB).strip()

    def get_voice_style(self, name: str):
        return self.voices[name]

    def get_voices(self) -> list[str]:
        return sorted(list(self.voices.keys()))

    def _split_phonemes(self, phonemes: str) -> list[str]:
        words = re.split(r"([.,!?;])", phonemes)
        batches: list[str] = []
        cur = ""
        for part in words:
            part = part.strip()
            if not part:
                continue
            if len(cur) + len(part) + 1 >= KOKORO_MAX_PHONEME_LEN:
                if cur.strip():
                    batches.append(cur.strip())
                cur = part
            else:
                if part in ".,!?;":
                    cur += part
                else:
                    cur = f"{cur} {part}".strip() if cur else part
        if cur.strip():
            batches.append(cur.strip())
        return batches

    def create(self, text: str, voice, speed: float = 1.0, lang: str = "en-us"):
        if isinstance(voice, str):
            voice = self.get_voice_style(voice)
        phonemes = self._phonemize(text, lang)
        batches = self._split_phonemes(phonemes)
        if not batches:
            return np.zeros(int(KOKORO_SAMPLE_RATE * 0.05), dtype=np.float32), KOKORO_SAMPLE_RATE
        audio_parts = []
        for ph in batches:
            ph = ph[:KOKORO_MAX_PHONEME_LEN]
            tokens = [KOKORO_VOCAB[c] for c in ph if c in KOKORO_VOCAB][:KOKORO_MAX_PHONEME_LEN]
            if not tokens:
                continue
            v_slice = voice[len(tokens)]
            padded = [[0, *tokens, 0]]
            inputs = _build_kokoro_onnx_inputs(self.sess, padded, v_slice, speed)
            part = self.sess.run(None, inputs)[0].squeeze()
            nz = np.flatnonzero(np.abs(part) > 0.0015)
            if nz.size > 0:
                s_idx = max(0, int(nz[0]) - 240)
                e_idx = min(part.shape[-1], int(nz[-1]) + 480)
                part = part[s_idx:e_idx]
            audio_parts.append(part)
        if not audio_parts:
            return np.zeros(int(KOKORO_SAMPLE_RATE * 0.05), dtype=np.float32), KOKORO_SAMPLE_RATE
        return np.concatenate(audio_parts), KOKORO_SAMPLE_RATE

# Split on sentence boundaries (. ! ? ; —) so each sentence plays as a continuous, synchronized .fuz stream
CLAUSE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+|(?<=[;—])\s+")
_ABBREV_TOKENS = {
    "mr.", "mrs.", "ms.", "dr.", "prof.", "st.", "lt.", "capt.", "sgt.", "col.",
    "gen.", "cpl.", "pvt.", "jr.", "sr.", "vs.", "etc.", "inc.", "corp.", "co.",
    "no.", "srta.", "sra.", "dra.", "ud.", "uds.",
}


def _is_abbreviation_token(word: str) -> bool:
    tok = (word or "").lstrip("\"'([¡¿«").lower()
    if tok in _ABBREV_TOKENS:
        return True
    if len(tok) == 2 and tok[0].isalpha() and tok[1] == ".":
        return True
    if len(tok) <= 8 and re.fullmatch(r"(?:[a-z]\.){2,}", tok):
        return True
    return False


def split_into_clauses(
    text: str,
    min_first_words: int | None = None,
    min_next_words: int = 5,
    max_first_words: int | None = None,
) -> list[str]:
    """Splits a line into natural sentence clauses so lip-sync .fuz slots never switch mid-comma."""
    pieces = [c.strip() for c in CLAUSE_SPLIT_RE.split(text.strip()) if c.strip()]
    if not pieces:
        return []
    raw: list[str] = []
    for piece in pieces:
        if raw:
            prev_words = raw[-1].split()
            if prev_words and _is_abbreviation_token(prev_words[-1]):
                raw[-1] = f"{raw[-1]} {piece}"
                continue
        raw.append(piece)

    if max_first_words is None:
        max_first_words = personas.first_sentence_max_words()
    if min_first_words is None:
        min_first_words = 1 if max_first_words > 0 else personas.tts_min_clause_words()
    first_thresh = max(1, int(min_first_words))
    next_thresh = max(
        personas.tts_min_clause_words() if max_first_words > 0 else first_thresh,
        int(min_next_words),
    )

    if max_first_words > 0 and raw and len(raw[0].split()) > max_first_words + 1:
        best_m = None
        for cm in re.finditer(r"([,;:–—])\s+", raw[0]):
            head = raw[0][: cm.end(1)].strip()
            tail = raw[0][cm.end() :].strip()
            if 1 <= len(head.split()) <= max_first_words + 1 and len(tail.split()) >= 2:
                best_m = cm
            else:
                break
        if best_m is not None:
            head = raw[0][: best_m.end(1)].strip()
            tail = raw[0][best_m.end() :].strip()
            raw = [head, tail] + raw[1:]

    clauses: list[str] = []
    buf = ""
    for part in raw:
        if not buf:
            buf = part
        else:
            thresh = first_thresh if not clauses else next_thresh
            if len(buf.split()) < thresh:
                buf = f"{buf} {part}"
            else:
                clauses.append(buf)
                buf = part
    if buf:
        clauses.append(buf)
    return clauses


def _float_to_wav(samples, sample_rate: int, gain: float = 1.0) -> bytes:
    if np is not None:
        arr = np.clip(samples * gain, -1.0, 1.0)
        pcm16 = (arr * 32767.0).astype(np.int16).tobytes()
    else:
        pcm = array("h", (max(-32768, min(32767, int(s * gain * 32767.0))) for s in samples))
        pcm16 = pcm.tobytes()
    header = b"RIFF" + struct.pack("<I", 36 + len(pcm16)) + b"WAVE"
    header += b"fmt " + struct.pack("<IHHIIHH", 16, 1, 1, sample_rate, sample_rate * 2, 2, 16)
    header += b"data" + struct.pack("<I", len(pcm16))
    return header + pcm16


_EN_GRAWLIX_MAP = {"f": "hell", "s": "crap", "c": "crap", "b": "jerk", "a": "jerk", "d": "damn"}
_ES_GRAWLIX_MAP = {"s": "mierda", "m": "mierda", "p": "mierda", "c": "mierda"}


def _grawlix_word(lead: str, is_es: bool) -> str:
    lc = lead.lower()
    word = _ES_GRAWLIX_MAP.get(lc, "diablos") if is_es else _EN_GRAWLIX_MAP.get(lc, "hell")
    return word.capitalize() if lead.isupper() else word


def _sanitize_text_for_tts(text: str, lang: str = "en-us") -> str:
    """Replaces grawlix/censored profanity and Markdown symbols with clean speakable words so TTS never mutes or spells punctuation."""
    s = str(text or "").strip()
    if not s:
        return ""
    is_es = str(lang or "").lower().startswith("es")
    s = re.sub(
        r"(?<![A-Za-z0-9À-ÿ])([A-Za-z])(?=[A-Za-z\*#@\$%!]*[\*#@\$%])[\*#@\$%!]{2,}[A-Za-z]*(?![A-Za-z0-9À-ÿ])",
        lambda m: _grawlix_word(m.group(1), is_es),
        s,
    )
    s = re.sub(
        r"(?<![A-Za-z0-9À-ÿ])(f[\*#@\$%!]+(?:u[\*#@\$%!]*)?(?:ck|k)|sh[\*#@\$%!]+t|s[\*#@\$%!]+it|b[\*#@\$%!]+tch|d[\*#@\$%!]+mn|p[\*#@\$%!]+ta|j[\*#@\$%!]+der|m[\*#@\$%!]+erda)(?![A-Za-z0-9À-ÿ])",
        lambda m: _grawlix_word(m.group(0)[0], is_es),
        s,
        flags=re.IGNORECASE,
    )
    s = re.sub(
        r"(?<![A-Za-z0-9À-ÿ])(?=[\*#@\$%!]*[\*#@\$%])[\*#@\$%!]{2,}(?![A-Za-z0-9À-ÿ])",
        "diablos" if is_es else "hell",
        s,
    )
    s = re.sub(r"[\*#@~^|_]+", "", s)
    s = re.sub(r"\s+", " ", s).strip()
    s = re.sub(r"(?<![—–-])\s+([,\.\!\?;:])", r"\1", s)
    s = re.sub(r"^[,;:\s\-]+", "", s).strip()
    return s


def _iter_wav_chunks(wav_bytes: bytes) -> tuple[dict | None, tuple[int, int] | None]:
    """Walks RIFF/WAVE subchunks safely and returns `(fmt_info, (data_start, data_end))`."""
    n = len(wav_bytes)
    if n < 12 or wav_bytes[:4] != b"RIFF" or wav_bytes[8:12] != b"WAVE":
        return None, None
    fmt_info = None
    data_span = None
    pos = 12
    while pos + 8 <= n:
        cid = wav_bytes[pos : pos + 4]
        csz = struct.unpack_from("<I", wav_bytes, pos + 4)[0]
        cstart = pos + 8
        cend = n if csz == 0xFFFFFFFF or cstart + csz > n else (cstart + csz)
        if cid == b"fmt " and cend - cstart >= 16:
            audio_fmt, channels, sample_rate, _, _, bits = struct.unpack_from("<HHIIHH", wav_bytes, cstart)
            fmt_info = {
                "audio_fmt": audio_fmt,
                "channels": max(1, channels),
                "sample_rate": max(8000, sample_rate),
                "bits": bits,
            }
        elif cid == b"data":
            data_span = (cstart, cend)
        if fmt_info is not None and data_span is not None:
            break
        if csz == 0xFFFFFFFF:
            break
        pos = cstart + csz + (csz & 1)
    return fmt_info, data_span


def _parse_wav_pcm16(wav_bytes: bytes) -> tuple[bytes, int, int] | None:
    """Extracts `(pcm16_bytes, channels, sample_rate)` from a RIFF WAV (converting float32 format 3 to PCM16)."""
    fmt_info, data_span = _iter_wav_chunks(wav_bytes)
    if data_span is None:
        return None
    d0, d1 = data_span
    raw = wav_bytes[d0:d1]
    if not raw:
        return None
    if fmt_info is None:
        rem = len(raw) - (len(raw) % 2)
        return raw[:rem], 1, 24000
    audio_fmt = fmt_info["audio_fmt"]
    channels = fmt_info["channels"]
    sr = fmt_info["sample_rate"]
    bits = fmt_info["bits"]
    if audio_fmt == 3 and bits == 32:
        n_f = len(raw) // 4
        if n_f <= 0:
            return None
        f_arr = array("f")
        f_arr.frombytes(raw[: n_f * 4])
        if sys.byteorder != "little":
            f_arr.byteswap()
        pcm = array("h", (max(-32768, min(32767, int(v * 32767.0))) for v in f_arr))
        if sys.byteorder != "little":
            pcm.byteswap()
        return pcm.tobytes(), channels, sr
    if audio_fmt == 1 and bits == 16:
        rem = len(raw) - (len(raw) % 2)
        return raw[:rem], channels, sr
    return None


def _wav_pcm_stats(wav_bytes: bytes) -> tuple[int, float]:
    """Returns `(peak_abs_int16, rms_norm)` for a WAV payload, or `(0, 0.0)` if empty/unparseable."""
    parsed = _parse_wav_pcm16(wav_bytes)
    if parsed is None:
        return 0, 0.0
    pcm16_bytes, _, _ = parsed
    if len(pcm16_bytes) < 2:
        return 0, 0.0
    if np is not None:
        arr = np.frombuffer(pcm16_bytes, dtype="<i2").astype(np.float64)
        if arr.size == 0:
            return 0, 0.0
        peak = int(min(32768, np.max(np.abs(arr))))
        rms = float(np.sqrt(np.mean(arr * arr))) / 32768.0
        return peak, rms
    samples = array("h")
    samples.frombytes(pcm16_bytes)
    n = len(samples)
    if n == 0:
        return 0, 0.0
    peak = 0
    sq_sum = 0.0
    for s in samples:
        a = -s if s < 0 else s
        if a > peak:
            peak = a
        sq_sum += float(s) * float(s)
    rms = math.sqrt(sq_sum / n) / 32768.0
    return peak, rms


def _scale_wav_bytes(wav_bytes: bytes, gain: float) -> bytes:
    """Scales RIFF PCM WAV bytes by `gain` (and converts IEEE float32 WAVs to standard PCM16)."""
    if not wav_bytes.startswith(b"RIFF"):
        return wav_bytes
    fmt_info, data_span = _iter_wav_chunks(wav_bytes)
    if data_span is None:
        return wav_bytes
    if fmt_info is not None and fmt_info["audio_fmt"] == 3 and fmt_info["bits"] == 32:
        parsed = _parse_wav_pcm16(wav_bytes)
        if parsed is None:
            return wav_bytes
        pcm16, channels, sr = parsed
        if abs(gain - 1.0) >= 0.03:
            samples = array("h")
            samples.frombytes(pcm16)
            for i in range(len(samples)):
                val = int(samples[i] * gain)
                samples[i] = 32767 if val > 32767 else (-32768 if val < -32768 else val)
            pcm16 = samples.tobytes()
        block_align = channels * 2
        header = b"RIFF" + struct.pack("<I", 36 + len(pcm16)) + b"WAVE"
        header += b"fmt " + struct.pack("<IHHIIHH", 16, 1, channels, sr, sr * block_align, block_align, 16)
        header += b"data" + struct.pack("<I", len(pcm16))
        return header + pcm16
    if abs(gain - 1.0) < 0.03:
        return wav_bytes
    d0, d1 = data_span
    raw_pcm = wav_bytes[d0:d1]
    rem = len(raw_pcm) - (len(raw_pcm) % 2)
    if rem <= 0:
        return wav_bytes
    samples = array("h")
    samples.frombytes(raw_pcm[:rem])
    for i in range(len(samples)):
        val = int(samples[i] * gain)
        samples[i] = 32767 if val > 32767 else (-32768 if val < -32768 else val)
    return wav_bytes[:d0] + samples.tobytes() + wav_bytes[d1:]


def _boost_wav_for_3d_distance(
    wav_bytes: bytes,
    distance_m: float,
    volume: float = 0.80,
) -> tuple[bytes, float]:
    """Applies clean linear headroom-safe distance boost above 5 m for 3D engine playback.

    Leaves close-range speech (<= 5 m) and near-silent waveforms (peak < 80) byte-for-byte untouched
    to prevent close-range distortion or clipping.
    """
    try:
        d = max(0.0, float(distance_m))
    except (TypeError, ValueError):
        d = 2.0
    if d <= 5.0:
        return wav_bytes, 1.0
    parsed = _parse_wav_pcm16(wav_bytes)
    if parsed is None:
        return wav_bytes, 1.0
    pcm16, channels, sr = parsed
    if len(pcm16) < 2:
        return wav_bytes, 1.0

    t = min(1.0, (d - 5.0) / 19.0)
    desired_gain = 1.0 + 1.50 * t
    max_safe_peak = 26500.0

    if np is not None:
        arr = np.frombuffer(pcm16, dtype="<i2").astype(np.float64)
        if arr.size == 0:
            return wav_bytes, 1.0
        peak = float(np.max(np.abs(arr)))
        if peak < 80.0:
            return wav_bytes, 1.0
        gain = min(desired_gain, max_safe_peak / peak)
        if gain <= 1.03:
            return wav_bytes, 1.0
        out_i16 = np.clip(np.rint(arr * gain), -32768, 32767).astype("<i2")
        out_pcm = out_i16.tobytes()
    else:
        samples = array("h")
        samples.frombytes(pcm16)
        if sys.byteorder != "little":
            samples.byteswap()
        n = len(samples)
        if n == 0:
            return wav_bytes, 1.0
        peak = 0
        for s in samples:
            a = -s if s < 0 else s
            if a > peak:
                peak = a
        if peak < 80:
            return wav_bytes, 1.0
        gain = min(desired_gain, max_safe_peak / float(peak))
        if gain <= 1.03:
            return wav_bytes, 1.0
        out_arr = array("h", [0]) * n
        for i, s in enumerate(samples):
            iv = int(round(float(s) * gain))
            out_arr[i] = 32767 if iv > 32767 else (-32768 if iv < -32768 else iv)
        if sys.byteorder != "little":
            out_arr.byteswap()
        out_pcm = out_arr.tobytes()

    block_align = channels * 2
    header = b"RIFF" + struct.pack("<I", 36 + len(out_pcm)) + b"WAVE"
    header += b"fmt " + struct.pack("<IHHIIHH", 16, 1, channels, sr, sr * block_align, block_align, 16)
    header += b"data" + struct.pack("<I", len(out_pcm))
    return header + out_pcm, round(gain, 2)


class LocalVoice:
    def __init__(self, enabled: bool | None = None, voice_name: str | None = None):
        cfg = personas.current()
        self.enabled = cfg["voice_enabled"] if enabled is None else enabled
        self.voice_name = voice_name or cfg["kokoro_voice"]
        self.kobold_tts_voice = cfg.get("kobold_tts_voice", "").strip()
        self.volume = cfg["voice_volume"]
        self.lang = cfg.get("language", "en-us")
        self.tts_backend = cfg.get("tts_backend", "auto")
        self.koboldcpp_url = cfg.get("koboldcpp_url", "http://127.0.0.1:5001")
        self.kobold_tts_url = personas.kobold_tts_url()
        self.kokoro = None
        self.voice_style = None
        self.use_kobold_tts = False
        self._working_kobold_voice: str | None = None
        self._kobold_tts_lock = threading.Lock()
        self._kokoro_lock = threading.Lock()
        self.lip_driver = FalloutLipSyncDriver(
            "LucyCompanionFO4.esp", "NPCFTinaDeLuca", "LucyCompanionFO4"
        )

        # Two-stage pipeline for synchronous streaming:
        # 1. _synth_queue receives (clauses, distance_m, trace) and synthesizes clause-by-clause
        # 2. _play_queue receives ready WAV bytes and plays them back-to-back with zero gap
        self._synth_queue: queue.Queue = queue.Queue(maxsize=16)
        self._play_queue: queue.Queue = queue.Queue(maxsize=16)
        self._interrupt_event = threading.Event()
        self._interrupted_until: float = 0.0
        self._currently_synthesizing: bool = False
        self._stream_active: bool = False
        self._workers_started = False
        self._currently_playing = False
        self._last_spoke_at = 0.0
        self._active_wav_buf = None
        self._watch_late_ack_in_2d: bool = False
        self._watch_late_ack_ctx: tuple | None = None
        self._synth_worker_started = False
        self._play_worker_started = False
        self._kobold_tts_down_until: float = 0.0
        self._kobold_tts_consec_fails: int = 0
        self._kobold_tts_last_warn: float = 0.0
        self._kobold_version: str = ""
        self._kobold_caps: dict | None = None
        self._fallback_kokoro_active: bool = False
        self._kokoro_init_attempted: bool = False
        self._active_synth_lock = threading.Lock()
        self._active_synth_count: int = 0

        if self.enabled:
            self._start_play_worker()
            self._init_voice_engine()

    def _set_synth_active(self, delta: int) -> None:
        with self._active_synth_lock:
            self._active_synth_count = max(0, self._active_synth_count + delta)
            self._currently_synthesizing = self._active_synth_count > 0

    def _start_play_worker(self) -> None:
        if not self._play_worker_started:
            self._play_worker_started = True
            threading.Thread(target=self._play_worker, daemon=True).start()

    def _start_synth_worker(self) -> None:
        if not self._synth_worker_started:
            self._synth_worker_started = True
            threading.Thread(target=self._synth_worker, daemon=True).start()

    def begin_stream(self) -> None:
        """Marks an active LLM token stream so `_play_worker` does not prematurely stop lip-sync between clauses."""
        self._stream_active = True

    def end_stream(self) -> None:
        """Marks the end of an LLM token stream and closes lip-sync if all queued audio has already finished."""
        self._stream_active = False
        if (
            self.lip_driver is not None
            and not self._currently_playing
            and not self._currently_synthesizing
            and self._play_queue.empty()
            and self._synth_queue.empty()
        ):
            self.lip_driver.stop_lipsync()

    def _sync_from_ini(self) -> None:
        """Hot-reloads voice settings and switches TTS backend cleanly if edited in companion.ini / companion_custom.ini."""
        cfg = personas.current()
        self.enabled = cfg["voice_enabled"]
        self.volume = cfg["voice_volume"]
        self.koboldcpp_url = cfg.get("koboldcpp_url", "http://127.0.0.1:5001")
        self.kobold_tts_url = personas.kobold_tts_url()
        new_kobold_voice = cfg.get("kobold_tts_voice", "").strip()
        if new_kobold_voice != self.kobold_tts_voice:
            self.kobold_tts_voice = new_kobold_voice
            self._working_kobold_voice = None
        new_backend = cfg.get("tts_backend", "auto")
        if new_backend != self.tts_backend:
            self.tts_backend = new_backend
            if new_backend == "koboldcpp":
                self.use_kobold_tts = True
                self.kokoro = None
                self._kobold_tts_down_until = 0.0
                self._kobold_tts_consec_fails = 0
                self._fallback_kokoro_active = False
                self._start_play_worker()
                self._start_synth_worker()
                v_desc = self.kobold_tts_voice or "auto (active KoboldCpp voice)"
                print(
                    f"[LocalVoice] Hot-switched TTS backend -> KoboldCpp at {self.kobold_tts_url} (voice='{v_desc}').",
                    flush=True,
                )
            elif new_backend in ("kokoro_onnx", "auto"):
                if self._load_kokoro_engine(allow_download=True, play_greeting=False):
                    self.use_kobold_tts = False
                    self._fallback_kokoro_active = False
                    print(
                        f"[LocalVoice] Hot-switched TTS backend -> Kokoro-ONNX (voice='{self.voice_name}', lang='{self.lang}').",
                        flush=True,
                    )
                elif new_backend == "auto":
                    self.use_kobold_tts = True
                    self._start_play_worker()
                    self._start_synth_worker()
                    print(
                        f"[LocalVoice] Hot-switch kept KoboldCpp TTS fallback at {self.kobold_tts_url} (Kokoro-ONNX unavailable).",
                        flush=True,
                    )
        new_voice = (cfg.get("kokoro_voice") or "").strip()
        if new_voice and new_voice != self.voice_name:
            self.voice_name = new_voice
            if self.kokoro is not None:
                self.voice_style = self.resolve_voice(self.voice_name)
                threading.Thread(target=self._prewarm_barks_worker, daemon=True).start()

    def interrupt(self, cooldown_s: float = 2.0) -> None:
        self._interrupted_until = time.monotonic() + cooldown_s
        self._interrupt_event.set()
        self._currently_playing = False
        self._stream_active = False
        while not self._synth_queue.empty():
            try:
                self._synth_queue.get_nowait()
            except queue.Empty:
                break
        while not self._play_queue.empty():
            try:
                self._play_queue.get_nowait()
            except queue.Empty:
                break
        if os.name == "nt":
            try:
                ctypes.windll.winmm.PlaySoundW(None, 0, 0x0040)
            except Exception:
                pass
        if self.lip_driver is not None:
            self.lip_driver.stop_lipsync(immediate=True)

    def is_speaking(self, cooldown_s: float = 0.45) -> bool:
        """Returns True while Lucy is speaking or within `cooldown_s` afterward to prevent microphone echo."""
        if (
            self._stream_active
            or self._currently_synthesizing
            or self._currently_playing
            or not self._synth_queue.empty()
            or not self._play_queue.empty()
        ):
            return True
        return (time.monotonic() - self._last_spoke_at) < cooldown_s

    def fuz_deny_reason(self, distance_m: float = 2.0) -> str:
        if self.lip_driver is None:
            return "no_lip_driver"
        return self.lip_driver.fuz_deny_reason(distance_m=distance_m)

    def can_use_ingame_fuz_audio(self, distance_m: float = 2.0) -> bool:
        """Returns True if True 3D In-Game `.fuz` playback (`xWMAEncode.exe` + `.lip`) is active and ready."""
        if self.lip_driver is None:
            return False
        return self.lip_driver.can_use_ingame_fuz_audio(distance_m=distance_m)

    def _strict_3d_only_active(self) -> bool:
        """True when 3D FUZ mode is enabled, xWMAEncode is available, and 2D voice fallback is turned OFF."""
        return bool(
            personas.ingame_fuz_audio_enabled()
            and not personas.allow_2d_voice_fallback()
            and self.lip_driver is not None
            and self.lip_driver.has_xwma_encoder()
        )

    def _wait_for_menu_exit_for_3d(self, max_wait_s: float = 15.0) -> bool:
        """Holds Strict 3D-Only speech briefly while player finishes looting/trading/Pip-Boy."""
        if self.lip_driver is None or not hasattr(self.lip_driver, "is_in_menu_active"):
            return False
        deadline = time.monotonic() + max(0.05, float(max_wait_s))
        while time.monotonic() < deadline:
            if self._interrupt_event.is_set() or not self._synth_queue.empty():
                return False
            if not self.lip_driver.is_in_menu_active():
                return True
            rem = deadline - time.monotonic()
            if rem <= 0.0:
                break
            time.sleep(min(0.15, rem))
        return not self.lip_driver.is_in_menu_active() and not self._interrupt_event.is_set() and self._synth_queue.empty()

    def _wait_ingame_fuz_playback(self, dur_s: float) -> None:
        """Waits for Fallout 4's in-game `akComp.Say()` to finish playing the staged True `.fuz` (`XWMA` + `.lip`)."""
        if dur_s <= 0.0:
            return
        self._currently_playing = True
        try:
            deadline = time.monotonic() + dur_s + 0.28
            while time.monotonic() < deadline:
                if self._interrupt_event.is_set():
                    break
                time.sleep(0.04)
        finally:
            self._currently_playing = False
            self._last_spoke_at = time.monotonic()

    def _emit_fuz_build_diag(self, trace, clause_idx: int, clause_total: int) -> None:
        if trace is None or self.lip_driver is None:
            return
        bi = getattr(self.lip_driver, "last_build_info", None)
        if not bi or bi.get("_diag_emitted"):
            return
        bi["_diag_emitted"] = True
        lip_cfg = personas.lip_sync_mode() if hasattr(personas, "lip_sync_mode") else "chat_only"
        diag_log.emit(
            "9.FUZ_BUILD",
            (
                f"clause={clause_idx}/{clause_total} build_ms={bi.get('build_ms', 0)} "
                f"lip_mode={bi.get('lip_mode', '?')} lip_cfg={lip_cfg} xwm_ok={bi.get('xwm_ok', False)} "
                f"fuz_bytes={bi.get('fuz_bytes', 0)}"
            ),
            trace=trace,
        )

    @staticmethod
    def _unpack_play_item(item):
        if isinstance(item, tuple):
            n = len(item)
            if n >= 7:
                return item[0], item[1], item[2], item[3], item[4], item[5], item[6]
            if n >= 5:
                return item[0], item[1], item[2], item[3], item[4], 1, 1
            if n == 4:
                return item[0], item[1], item[2], item[3], None, 1, 1
            if n == 3:
                return item[0], item[1], item[2], None, None, 1, 1
            if n == 2:
                return item[0], item[1], False, None, None, 1, 1
        return item, "", False, None, None, 1, 1

    def _execute_clause_playback(
        self,
        wav_bytes: bytes,
        clause_txt: str,
        prefer_fuz: bool,
        prebuilt,
        trace=None,
        clause_idx: int = 1,
        clause_total: int = 1,
        has_more_queued=None,
    ) -> None:
        t_play0 = time.monotonic()
        dur_s = 0.0
        is_true_fuz = False
        if self.lip_driver is not None:
            dur_s, is_true_fuz = self.lip_driver.start_clause_lipsync(
                wav_bytes,
                text=clause_txt,
                prefer_true_fuz=prefer_fuz,
                prebuilt_payload=prebuilt,
                fast_lip=_use_waveform_lip(trace),
            )
            if trace is not None:
                bi = getattr(self.lip_driver, "last_build_info", None) or {}
                if prebuilt is None and bi and bi.get("lip_mode") != "skipped_in_menu":
                    self._emit_fuz_build_diag(trace, clause_idx, clause_total)
                diag_log.emit(
                    "10.FUZ_STAGE",
                    (
                        f"clause={clause_idx}/{clause_total} stage_ms={bi.get('stage_ms', 0)} "
                        f"true_fuz={is_true_fuz} dur_s={dur_s:.2f} staged_ok={bi.get('staged_ok', True)}"
                    ),
                    trace=trace,
                )
        else:
            dur_s = wav_duration_seconds(wav_bytes)
        if is_true_fuz:
            self._play_ingame_fuz_with_2d_fallback(
                dur_s,
                wav_bytes,
                has_more_queued=has_more_queued,
                trace=trace,
                clause_idx=clause_idx,
                clause_total=clause_total,
            )
        else:
            if self._strict_3d_only_active():
                if trace is not None:
                    diag_log.emit(
                        "11.PLAY_START",
                        (
                            f"mode=SKIPPED_STRICT_3D reason=2d_fallback_disabled "
                            f"dur_s={dur_s:.2f} clause={clause_idx}/{clause_total}"
                        ),
                        trace=trace,
                    )
            else:
                if trace is not None:
                    diag_log.emit(
                        "11.PLAY_START",
                        (
                            f"mode=2D_DIRECT ack_ok=None ack_wait_ms=0 slot=None ack_seq=None "
                            f"dur_s={dur_s:.2f} clause={clause_idx}/{clause_total}"
                        ),
                        trace=trace,
                    )
                bi_2d = (getattr(self.lip_driver, "last_build_info", None) or {}) if self.lip_driver is not None else {}
                if bi_2d.get("staged_ok", True):
                    self._sleep_for_lipsync_lead_in()
                self._play_wav_interruptible(wav_bytes)
        if trace is not None:
            play_ms = int(round((time.monotonic() - t_play0) * 1000.0))
            diag_log.emit(
                "12.PLAY_DONE",
                f"play_ms={play_ms} dur_s={dur_s:.2f} clause={clause_idx}/{clause_total}",
                trace=trace,
            )

    def _play_ingame_fuz_with_2d_fallback(
        self,
        dur_s: float,
        wav_bytes: bytes,
        has_more_queued=None,
        trace=None,
        clause_idx: int = 1,
        clause_total: int = 1,
    ) -> None:
        """Waits briefly for `[LUCY_SAY_ACK]` from Papyrus; if a dialogue/menu blocks 3D Say, disarms `.fuz` and plays 2D (or retries/skips in strict 3D mode)."""
        if dur_s <= 0.0:
            return
        t0 = time.monotonic()
        self._currently_playing = True
        ack_ok = False
        next_slot: int | None = None
        try:
            ack_timeout = 2.80 if clause_idx > 1 else 2.50
            if self.lip_driver is not None:
                ack_ok, next_slot = self.lip_driver.wait_for_say_ack_slot(ack_timeout, self._interrupt_event)
            t_ack = time.monotonic()
            ack_info = getattr(self.lip_driver, "last_ack_info", None) or {}
            ack_wait_ms = ack_info.get("wait_ms", int(round((t_ack - t0) * 1000.0)))
            ack_seq = ack_info.get("seq")
            if self._interrupt_event.is_set():
                return
            play_mode_lbl = "3D_FUZ"
            all_disarmed = True
            if not ack_ok:
                all_disarmed = bool(self.lip_driver.stop_lipsync(immediate=True)) if self.lip_driver is not None else True
                late_ok = False
                late_slot: int | None = None
                if (
                    self.lip_driver is not None
                    and getattr(self.lip_driver, "_supports_say_ack", False)
                    and getattr(self.lip_driver, "_ack_log_offsets", None)
                    and not self._interrupt_event.is_set()
                ):
                    late_ok, late_slot = self.lip_driver.wait_for_say_ack_slot(0.55, self._interrupt_event)
                if self._interrupt_event.is_set():
                    return
                t_after_check = time.monotonic()
                total_wait_ms = int(round((t_after_check - t0) * 1000.0))
                retried = False
                if not (late_ok or not all_disarmed):
                    if self._strict_3d_only_active():
                        restaged = False
                        _vb_pre = (
                            self.lip_driver.recent_voice_block_reason()
                            if (self.lip_driver is not None and hasattr(self.lip_driver, "recent_voice_block_reason"))
                            else ""
                        )
                        if (
                            _vb_pre in ("vanilla_talking", "in_menu")
                            and self.lip_driver is not None
                            and hasattr(self.lip_driver, "restage_last_fuz_payload")
                            and not self._interrupt_event.is_set()
                            and self._synth_queue.empty()
                        ):
                            if _vb_pre == "in_menu" and hasattr(self, "_wait_for_menu_exit_for_3d"):
                                self._wait_for_menu_exit_for_3d(max_wait_s=5.0)
                            if not (hasattr(self.lip_driver, "is_in_menu_active") and self.lip_driver.is_in_menu_active()):
                                _wait_end = time.monotonic() + 0.35
                                while time.monotonic() < _wait_end:
                                    if self._interrupt_event.is_set():
                                        break
                                    time.sleep(min(0.05, max(0.005, _wait_end - time.monotonic())))
                                if (
                                    not self._interrupt_event.is_set()
                                    and not (hasattr(self.lip_driver, "is_in_menu_active") and self.lip_driver.is_in_menu_active())
                                    and self._synth_queue.empty()
                                ):
                                    restaged = bool(self.lip_driver.restage_last_fuz_payload())
                        if restaged:
                            retried = True
                            if trace is not None:
                                diag_log.emit("10B.FUZ_RETRY", f"attempt=2 dur_s={dur_s:.2f} clause={clause_idx}/{clause_total}", trace=trace)
                            t_retry0 = time.monotonic()
                            r_ok, r_slot = self.lip_driver.wait_for_say_ack_slot(2.20, self._interrupt_event)
                            if self._interrupt_event.is_set():
                                return
                            r_all_disarmed = True
                            if not r_ok:
                                r_all_disarmed = bool(self.lip_driver.stop_lipsync(immediate=True))
                                if (
                                    getattr(self.lip_driver, "_supports_say_ack", False)
                                    and getattr(self.lip_driver, "_ack_log_offsets", None)
                                    and not self._interrupt_event.is_set()
                                ):
                                    r_ok, r_slot = self.lip_driver.wait_for_say_ack_slot(0.40, self._interrupt_event)
                            if self._interrupt_event.is_set():
                                return
                            if r_ok or not r_all_disarmed:
                                late_ok = r_ok
                                late_slot = r_slot
                                all_disarmed = r_all_disarmed
                                t_after_check = time.monotonic()
                                total_wait_ms = int(round((t_after_check - t_retry0) * 1000.0))
                        if not (late_ok or not all_disarmed):
                            if trace is not None:
                                _rtag = " retry=1" if retried else ""
                                _vb = (
                                    self.lip_driver.recent_voice_block_reason()
                                    if (self.lip_driver is not None and hasattr(self.lip_driver, "recent_voice_block_reason"))
                                    else ""
                                )
                                _vb_tag = f" voice_block={_vb}" if _vb else ""
                                diag_log.emit(
                                    "11.PLAY_START",
                                    (
                                        f"mode=SKIPPED_STRICT_3D ack_ok=False all_disarmed=True ack_wait_ms={total_wait_ms} "
                                        f"slot=None ack_seq=None reason=2d_fallback_disabled{_rtag}{_vb_tag} dur_s={dur_s:.2f} clause={clause_idx}/{clause_total}"
                                    ),
                                    trace=trace,
                                )
                            return
                        else:
                            next_slot = late_slot
                            t_ack = t_after_check
                            ack_wait_ms = total_wait_ms
                            ack_info = getattr(self.lip_driver, "last_ack_info", None) or {}
                            ack_seq = ack_info.get("seq")
                            ack_ok = late_ok
                            play_mode_lbl = "3D_FUZ_RETRY" if late_ok else "3D_FUZ_LOCKED"
                    else:
                        if trace is not None:
                            _vb = (
                                self.lip_driver.recent_voice_block_reason()
                                if (self.lip_driver is not None and hasattr(self.lip_driver, "recent_voice_block_reason"))
                                else ""
                            )
                            _vb_tag = f" voice_block={_vb}" if _vb else ""
                            diag_log.emit(
                                "11.PLAY_START",
                                (
                                    f"mode=2D_FALLBACK ack_ok=False all_disarmed=True ack_wait_ms={total_wait_ms} "
                                    f"slot=None ack_seq=None{_vb_tag} dur_s={dur_s:.2f} clause={clause_idx}/{clause_total}"
                                ),
                                trace=trace,
                            )
                        self._watch_late_ack_in_2d = True
                        self._watch_late_ack_ctx = (t0, dur_s, trace, clause_idx, clause_total)
                        try:
                            self._play_wav_interruptible(wav_bytes)
                        finally:
                            self._watch_late_ack_in_2d = False
                            self._watch_late_ack_ctx = None
                        return
                if not retried:
                    next_slot = late_slot
                    t_ack = t_after_check
                    ack_wait_ms = total_wait_ms
                    ack_info = getattr(self.lip_driver, "last_ack_info", None) or {}
                    ack_seq = ack_info.get("seq")
                    ack_ok = late_ok
                    play_mode_lbl = "3D_FUZ_LATE" if late_ok else "3D_FUZ_LOCKED"
            playing_slot = ((next_slot - 1) % 4) if next_slot is not None else None
            if trace is not None:
                disarm_note = "" if play_mode_lbl == "3D_FUZ" else f" all_disarmed={all_disarmed}"
                _drv_val = ack_info.get("drv")
                _drv_tag = f" drv={_drv_val}" if _drv_val is not None else ""
                diag_log.emit(
                    "11.PLAY_START",
                    (
                        f"mode={play_mode_lbl} ack_ok={ack_ok}{disarm_note} ack_wait_ms={ack_wait_ms} "
                        f"slot={playing_slot} ack_seq={ack_seq}{_drv_tag} dur_s={dur_s:.2f} clause={clause_idx}/{clause_total}"
                    ),
                    trace=trace,
                )
            if playing_slot is not None and self.lip_driver is not None:
                self.lip_driver.disarm_inactive_slots(playing_slot)
            if self.lip_driver is not None and getattr(self.lip_driver, "_supports_say_ack", False):
                t_say_est = max(t0, t_ack - 0.28)
            else:
                t_say_est = t0 + 0.08
            while True:
                if self._interrupt_event.is_set():
                    break
                tail_margin = 0.16
                deadline = t_say_est + dur_s + tail_margin
                rem = deadline - time.monotonic()
                if rem <= 0.0:
                    break
                time.sleep(min(0.02, rem))
        finally:
            self._currently_playing = False
            self._last_spoke_at = time.monotonic()

    def _sleep_for_lipsync_lead_in(self) -> None:
        if self.lip_driver is None or not self.lip_driver.is_ingame_active():
            return
        offset_s = max(0.0, min(0.50, personas.lip_sync_offset_ms() / 1000.0))
        if offset_s <= 0.005:
            return
        deadline = time.monotonic() + offset_s
        while time.monotonic() < deadline:
            if self._interrupt_event.is_set():
                return
            time.sleep(min(0.02, max(0.002, deadline - time.monotonic())))

    @staticmethod
    def _start_async_memory_playback(wav_bytes: bytes) -> tuple[bool, object]:
        """Starts Win32 async memory WAV playback using a pinned buffer via winmm.PlaySoundW."""
        if os.name != "nt" or not wav_bytes:
            return False, None
        try:
            buf = ctypes.create_string_buffer(wav_bytes, len(wav_bytes))
            fn = ctypes.windll.winmm.PlaySoundW
            fn.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint]
            fn.restype = ctypes.c_int
            ok = bool(fn(buf, None, 0x0004 | 0x0001 | 0x0002))
            if ok:
                return True, buf
        except Exception:
            pass
        return False, None

    @staticmethod
    def _stop_2d_playback() -> None:
        try:
            winsound.PlaySound(None, winsound.SND_PURGE)
        except Exception:
            if os.name == "nt":
                try:
                    fn = ctypes.windll.winmm.PlaySoundW
                    fn.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint]
                    fn.restype = ctypes.c_int
                    fn(None, None, 0x0040)
                except Exception:
                    pass

    def _play_wav_interruptible(self, wav_bytes: bytes) -> None:
        if not wav_bytes:
            return
        self._currently_playing = True
        watch_late = bool(
            self._watch_late_ack_in_2d
            and self.lip_driver is not None
            and getattr(self.lip_driver, "_supports_say_ack", False)
            and getattr(self.lip_driver, "_ack_log_offsets", None)
            and hasattr(self.lip_driver, "poll_say_ack_now")
        )
        if not watch_late:
            try:
                winsound.PlaySound(wav_bytes, winsound.SND_MEMORY | winsound.SND_NODEFAULT)
            finally:
                self._currently_playing = False
                self._last_spoke_at = time.monotonic()
            return

        started, pinned_buf = self._start_async_memory_playback(wav_bytes)
        if not started:
            try:
                winsound.PlaySound(wav_bytes, winsound.SND_MEMORY | winsound.SND_NODEFAULT)
            finally:
                self._currently_playing = False
                self._last_spoke_at = time.monotonic()
            return

        wav_dur = max(0.20, wav_duration_seconds(wav_bytes))
        self._active_wav_buf = pinned_buf
        t_start = time.monotonic()
        deadline_2d = t_start + wav_dur + 0.10
        try:
            while True:
                if self._interrupt_event.is_set():
                    self._stop_2d_playback()
                    break
                if (time.monotonic() - t_start) <= 0.90:
                    late_ok, late_slot = self.lip_driver.poll_say_ack_now()
                else:
                    late_ok, late_slot = False, None
                if late_ok:
                    self._stop_2d_playback()
                    playing_slot = ((late_slot - 1) % 4) if late_slot is not None else None
                    if playing_slot is not None:
                        self.lip_driver.disarm_inactive_slots(playing_slot)
                    ctx = self._watch_late_ack_ctx
                    if ctx is not None:
                        t_stage0, ctx_dur, ctx_trace, c_idx, c_tot = ctx
                        if ctx_trace is not None:
                            ack_info = getattr(self.lip_driver, "last_ack_info", None) or {}
                            ack_seq = ack_info.get("seq")
                            abort_ms = int(round((time.monotonic() - t_stage0) * 1000.0))
                            diag_log.emit(
                                "11B.LATE_ACK_ABORT_2D",
                                (
                                    f"abort_ms={abort_ms} slot={playing_slot} ack_seq={ack_seq} "
                                    f"dur_s={ctx_dur:.2f} clause={c_idx}/{c_tot}"
                                ),
                                trace=ctx_trace,
                            )
                    deadline_3d = time.monotonic() + max(0.0, wav_dur - 0.15)
                    while time.monotonic() < deadline_3d:
                        if self._interrupt_event.is_set():
                            break
                        rem_3d = deadline_3d - time.monotonic()
                        if rem_3d <= 0.0:
                            break
                        time.sleep(min(0.025, rem_3d))
                    break
                rem_2d = deadline_2d - time.monotonic()
                if rem_2d <= 0.0:
                    break
                time.sleep(min(0.025, rem_2d))
        finally:
            self._stop_2d_playback()
            self._active_wav_buf = None
            self._currently_playing = False
            self._last_spoke_at = time.monotonic()

    def _auto_download_kokoro_models(self, only_int8: bool = False) -> None:
        USER_CACHE_MODELS_DIR.mkdir(parents=True, exist_ok=True)
        try:
            LOCAL_MODELS_DIR.mkdir(parents=True, exist_ok=True)
        except OSError:
            pass
        for fname, url in KOKORO_AUTO_FILES:
            if only_int8 and fname != "kokoro-v1.0.int8.onnx":
                continue
            dst = USER_CACHE_MODELS_DIR / fname
            local_dst = LOCAL_MODELS_DIR / fname
            if (dst.exists() and dst.stat().st_size > 1_000_000) or (
                local_dst.exists() and local_dst.stat().st_size > 1_000_000
            ):
                continue
            tmp_dst = USER_CACHE_MODELS_DIR / f"{fname}.part"
            print(
                f"[LocalVoice] First-time setup: downloading {fname} from official kokoro-onnx release...",
                flush=True,
            )
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=180.0) as resp:
                    total = int(resp.headers.get("Content-Length") or 0)
                    downloaded = 0
                    last_pct = -10
                    with tmp_dst.open("wb") as wf:
                        while True:
                            chunk = resp.read(1024 * 512)
                            if not chunk:
                                break
                            wf.write(chunk)
                            downloaded += len(chunk)
                            if total > 0:
                                pct = int(downloaded * 100 / total)
                                if pct >= last_pct + 20:
                                    last_pct = pct
                                    mb_done = downloaded / (1024 * 1024)
                                    mb_tot = total / (1024 * 1024)
                                    print(
                                        f"  -> {fname}: {pct}% ({mb_done:.1f} / {mb_tot:.1f} MB)",
                                        flush=True,
                                    )
                if tmp_dst.exists() and tmp_dst.stat().st_size > 1_000_000:
                    tmp_dst.replace(dst)
                    print(f"[LocalVoice] Saved {dst.name} ({dst.stat().st_size // (1024 * 1024)} MB).", flush=True)
            except Exception as e:
                print(f"[LocalVoice] Auto-download warning for {fname}: {e}", flush=True)

    def _search_existing_model_files(self) -> tuple[Path | None, Path | None]:
        candidate_dirs = [
            LOCAL_MODELS_DIR,
            HERE / "models",
            HERE,
            HERE.parent,
            HERE.parent / "models" / "kokoro",
            HERE.parent / "models",
            Path.cwd(),
            Path.cwd() / "models" / "kokoro",
            USER_CACHE_MODELS_DIR,
            SHARED_PIPER_CACHE_DIR,
            FALLBACK_MODELS_DIR,
        ]
        found_voices: Path | None = None
        for base in candidate_dirs:
            if base.exists():
                v = base / "voices-v1.0.bin"
                if v.is_file():
                    found_voices = v
                    break

        model_priority = (
            "kokoro-v1.0.int8.onnx",
            "model_quantized.onnx",
            "kokoro-v1.0.onnx",
            "kokoro-v1.0.fp16.onnx",
            "kokoro-v0_19.onnx",
            "model.onnx",
        )
        found_model: Path | None = None
        for m_name in model_priority:
            for base in candidate_dirs:
                if not base.exists():
                    continue
                m = base / m_name
                if m.is_file():
                    v_local = base / "voices-v1.0.bin"
                    v_use = v_local if v_local.is_file() else found_voices
                    if v_use is not None:
                        return m, v_use
                    if found_model is None:
                        found_model = m
            if found_model is not None and found_voices is not None:
                return found_model, found_voices
        # Check any subdirectory inside the mod folder in case the user placed them in a custom subfolder
        try:
            for v_cand in HERE.parent.rglob("voices-v1.0.bin"):
                if v_cand.is_file():
                    found_voices = v_cand
                    for m_name in ("kokoro-v1.0.int8.onnx", "kokoro-v1.0.onnx"):
                        m_cand = v_cand.parent / m_name
                        if m_cand.is_file():
                            return m_cand, v_cand
            if found_model is None:
                for m_cand in HERE.parent.rglob("kokoro-v1.0*.onnx"):
                    if m_cand.is_file():
                        found_model = m_cand
                        break
        except Exception:
            pass
        if found_model and found_voices:
            return found_model, found_voices
        return None, None

    def _find_model_files(self) -> tuple[Path | None, Path | None]:
        if self.tts_backend == "koboldcpp":
            return None, None
        m, v = self._search_existing_model_files()
        if m and v:
            if m.name.lower() == "kokoro-v1.0.onnx" and os.environ.get("LUCY_ALLOW_FP32_KOKORO", "") != "1":
                print(
                    "[LocalVoice] Detected FP32 kokoro-v1.0.onnx (310 MB); fetching faster CPU INT8 model (kokoro-v1.0.int8.onnx, 88 MB)...",
                    flush=True,
                )
                self._auto_download_kokoro_models(only_int8=True)
                m2, v2 = self._search_existing_model_files()
                if m2 and v2:
                    return m2, v2
            return m, v
        self._auto_download_kokoro_models()
        return self._search_existing_model_files()

    def _kobold_voice_candidates(self) -> list[str | None]:
        """Builds an ordered candidate list for KoboldCpp (works with PocketTTS, Qwen3-TTS & Kokoro)."""
        if self._working_kobold_voice is not None:
            return [self._working_kobold_voice]
        raw = (self.kobold_tts_voice or self.voice_name or "").strip()
        cands: list[str | None] = []
        if raw and raw != "lucy_blend":
            cands.append(raw)
            if raw.lower().endswith(".wav"):
                stem = raw[:-4]
                cands.extend([f"{stem}.WAV", f"{stem}.wav", stem])
            else:
                cands.extend([f"{raw}.WAV", f"{raw}.wav"])
        cands.extend(
            [
                "lucy_blend.wav",
                "lucy_blend.WAV",
                "lucy_blend",
                "lucy.wav",
                "lucy.WAV",
                "lucy",
                "af_bella",
                "af_heart",
                "alba",
                None,
                "",
            ]
        )
        dedup: list[str | None] = []
        for c in cands:
            if c not in dedup:
                dedup.append(c)
        return dedup

    def _probe_kobold_tts_health(self, timeout_s: float = 0.5) -> dict | None:
        """Queries KoboldCpp `/api/extra/version` to inspect health, version & TTS support."""
        tts_base = (self.kobold_tts_url or self.koboldcpp_url).rstrip("/")
        try:
            req = urllib.request.Request(f"{tts_base}/api/extra/version", method="GET")
            with urllib.request.urlopen(req, timeout=timeout_s) as resp:
                if resp.status == 200:
                    caps = json.loads(resp.read().decode("utf-8", errors="replace"))
                    if isinstance(caps, dict):
                        self._kobold_caps = caps
                        self._kobold_version = str(caps.get("version") or "").strip()
                        return caps
        except Exception:
            pass
        self._kobold_caps = None
        return None

    def prewarm_kobold_tts_after_llm(self) -> None:
        """Safely probes KoboldCpp after LLM warmup finishes so LLM + TTS requests never collide."""
        try:
            if not self.use_kobold_tts or self._interrupt_event.is_set():
                return
            caps = self._probe_kobold_tts_health(timeout_s=0.6)
            if caps is None:
                print(
                    f"[LocalVoice] KoboldCpp TTS unreachable at {self.kobold_tts_url} after LLM warmup (skipping initial TTS prewarm).",
                    flush=True,
                )
                return
            ver = str(caps.get("version") or "unknown").strip()
            self._kobold_version = ver
            has_llm = caps.get("llm")
            has_tts = caps.get("tts")
            par_reqs = caps.get("parallelrequests")
            print(
                f"[LocalVoice] KoboldCpp probe OK: version={ver} llm={has_llm} tts={has_tts} parallelrequests={par_reqs}",
                flush=True,
            )
            if has_tts is False:
                print(
                    "[LocalVoice] Warning: KoboldCpp reports tts=False (no TTS model loaded in KoboldCpp). "
                    "Load a TTS model or set tts_backend = kokoro_onnx in companion.ini.",
                    flush=True,
                )
                return
            if ver.startswith("1.125.1"):
                print(
                    f"[LocalVoice] WARNING: KoboldCpp v{ver} detected. Upstream KoboldCpp v1.125.1 has a known "
                    "GGML_ASSERT crash (ggml.c:3823) in Audio.cpp pocket_tts TTS. "
                    "Skipping startup TTS prewarm to avoid crashing koboldcpp.exe — "
                    "downgrade KoboldCpp to v1.124.2 or set tts_backend = kokoro_onnx in companion.ini.",
                    flush=True,
                )
                diag_log.emit(
                    "TTS_WARN",
                    f"koboldcpp_v={ver} upstream=ggml_c_3823_pocket_tts_crash action=skip_prewarm",
                    event="startup",
                )
                return
            if self._working_kobold_voice is None:
                self._synth_koboldcpp_wav("Hey.", gain=self.volume, max_total_s=8.0)
        except Exception:
            pass

    def _prewarm_kobold_tts_worker(self) -> None:
        """Backwards-compatible alias that runs safe KoboldCpp TTS probe + prewarm."""
        self.prewarm_kobold_tts_after_llm()

    def _synth_koboldcpp_wav(
        self,
        text: str,
        gain: float = 1.0,
        max_total_s: float = 12.0,
        trace=None,
    ) -> bytes | None:
        """Synthesizes a clause into WAV bytes via KoboldCpp audio.cpp / Qwen3-TTS / PocketTTS with strict deadlines."""
        tts_base = (self.kobold_tts_url or self.koboldcpp_url).rstrip("/")
        t0 = time.monotonic()
        is_chat_tr = bool(trace is not None and getattr(trace, "event", "") == "player_chat")

        def _emit_tts_err(err_msg: str, tried_cnt: int = 0) -> None:
            if trace is not None:
                elapsed_ms = int(round((time.monotonic() - t0) * 1000.0))
                diag_log.emit(
                    "8B.TTS_ERR",
                    f"backend=koboldcpp elapsed_ms={elapsed_ms} tried={tried_cnt} err={err_msg}",
                    trace=trace,
                )

        if t0 < self._kobold_tts_down_until:
            recovered = False
            if is_chat_tr:
                caps = self._probe_kobold_tts_health(timeout_s=0.45)
                if caps and caps.get("tts", True) and not self._kobold_version.startswith("1.125.1"):
                    self._kobold_tts_down_until = 0.0
                    self._kobold_tts_consec_fails = 0
                    recovered = True
            if not recovered:
                _emit_tts_err("circuit_breaker_open", 0)
                return None
        elif self._kobold_tts_consec_fails > 0:
            caps = self._probe_kobold_tts_health(timeout_s=0.45)
            if caps is None or caps.get("tts") is False or self._kobold_version.startswith("1.125.1"):
                self._kobold_tts_down_until = time.monotonic() + 8.0
                _emit_tts_err("kobold_unreachable_or_no_tts", 0)
                return None

        deadline = t0 + max(2.0, float(max_total_s))
        per_req_cap = 5.5 if float(max_total_s) <= 6.5 else min(12.0, float(max_total_s))
        tried = 0
        last_err = ""
        fatal_drop = False
        timed_out = False
        with self._kobold_tts_lock:
            attempts = 2 if self._working_kobold_voice is not None else 1
            for attempt in range(attempts):
                if self._interrupt_event.is_set() or time.monotonic() >= deadline:
                    break
                timed_out = False
                for v_cand in self._kobold_voice_candidates():
                    if self._interrupt_event.is_set() or time.monotonic() >= deadline:
                        break
                    p_extra = {"input": text} if v_cand is None else {"input": text, "voice": v_cand}
                    p_oai = (
                        {"input": text, "response_format": "wav"}
                        if v_cand is None
                        else {"input": text, "voice": v_cand, "response_format": "wav"}
                    )
                    work_ep = getattr(self, "_working_kobold_ep", None)
                    ep_extra = (f"{tts_base}/api/extra/tts", p_extra, "extra")
                    ep_oai = (f"{tts_base}/v1/audio/speech", p_oai, "oai")
                    if self._working_kobold_voice is not None and work_ep in ("extra", "oai") and attempt == 0:
                        endpoints = (ep_extra, ep_oai) if work_ep == "extra" else (ep_oai, ep_extra)
                        allow_alt = False
                    else:
                        endpoints = (ep_oai, ep_extra) if work_ep == "oai" else (ep_extra, ep_oai)
                        allow_alt = True
                    for ep_idx, (endpoint, payload, ep_name) in enumerate(endpoints):
                        if ep_idx > 0 and not allow_alt:
                            break
                        rem = deadline - time.monotonic()
                        if self._interrupt_event.is_set() or rem <= 0.05:
                            break
                        req_timeout = min(per_req_cap, max(1.0, rem))
                        tried += 1
                        try:
                            req = urllib.request.Request(
                                endpoint,
                                data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                                headers={"Content-Type": "application/json"},
                                method="POST",
                            )
                            with urllib.request.urlopen(req, timeout=req_timeout) as resp:
                                wav_bytes = resp.read()
                                if wav_bytes and wav_bytes.startswith(b"RIFF"):
                                    if self._working_kobold_voice is None:
                                        self._working_kobold_voice = v_cand if v_cand is not None else ""
                                        self._working_kobold_ep = ep_name
                                    self._kobold_tts_consec_fails = 0
                                    self._kobold_tts_down_until = 0.0
                                    self._fallback_kokoro_active = False
                                    return _scale_wav_bytes(wav_bytes, gain)
                                last_err = "empty_non_riff"
                        except urllib.error.HTTPError as he:
                            last_err = f"HTTP {he.code}"
                            if he.code in (404, 405, 501):
                                allow_alt = True
                                continue
                            continue
                        except Exception as e:
                            last_err = f"{type(e).__name__}: {e}"
                            if _is_kobold_tts_crash_or_drop(e):
                                fatal_drop = True
                                timed_out = True
                                break
                            if _is_kobold_tts_timeout(e):
                                timed_out = True
                                break
                            continue
                    if timed_out:
                        break
                if timed_out:
                    break
                if attempt + 1 < attempts and (deadline - time.monotonic()) > 0.25:
                    time.sleep(0.10)
        if fatal_drop:
            self._kobold_tts_consec_fails += 1
            self._kobold_tts_down_until = time.monotonic() + 8.0
            now_w = time.monotonic()
            if (now_w - self._kobold_tts_last_warn) >= 15.0:
                self._kobold_tts_last_warn = now_w
                ver_note = f" (v{self._kobold_version})" if self._kobold_version else ""
                print(
                    f"[LocalVoice] KoboldCpp{ver_note} TTS crashed or closed connection ({last_err}). "
                    "Activated 8s circuit breaker (if using v1.125.1 pocket_tts, downgrade to v1.124.2 or use tts_backend = kokoro_onnx).",
                    flush=True,
                )
        elif timed_out:
            self._kobold_tts_consec_fails += 1
            self._kobold_tts_down_until = time.monotonic() + 4.0
        _emit_tts_err(last_err or "no_wav", tried)
        return None

    def _ensure_kokoro_runtime_deps(self) -> None:
        """Ensures numpy, onnxruntime, and espeakng-loader are available without triggering
        pip's `kokoro-onnx` Python <3.14 dependency backtracking conflict.
        """
        global np
        import subprocess

        missing_pkgs: list[str] = []
        if np is None:
            try:
                import numpy as _np

                np = _np
            except ImportError:
                missing_pkgs.append("numpy")
        if importlib.util.find_spec("onnxruntime") is None:
            missing_pkgs.append("onnxruntime")

        has_sys_espeak = any(
            p.exists()
            for p in (
                Path(r"C:\Program Files\eSpeak NG\libespeak-ng.dll"),
                Path(r"C:\Program Files (x86)\eSpeak NG\libespeak-ng.dll"),
            )
        )
        if not has_sys_espeak and importlib.util.find_spec("espeakng_loader") is None:
            missing_pkgs.append("espeakng-loader")

        if missing_pkgs:
            print(
                f"[LocalVoice] Installing required ONNX voice runtime packages ({', '.join(missing_pkgs)})...",
                flush=True,
            )
            for pkg in missing_pkgs:
                cmd = [sys.executable, "-m", "pip", "install", "--quiet"]
                if pkg == "espeakng-loader":
                    cmd.append("--no-deps")
                cmd.append(pkg)
                res = subprocess.run(cmd, capture_output=True, text=True)
                if res.returncode != 0 and pkg == "onnxruntime":
                    subprocess.run(
                        [sys.executable, "-m", "pip", "install", "--quiet", "onnxruntime-directml"],
                        capture_output=True,
                        text=True,
                    )
            importlib.invalidate_caches()
            if np is None:
                import numpy as _np

                np = _np

        # Optionally install kokoro-onnx with --ignore-requires-python --no-deps on Python <3.14
        if sys.version_info < (3, 14) and importlib.util.find_spec("kokoro_onnx") is None:
            subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "pip",
                    "install",
                    "--quiet",
                    "--ignore-requires-python",
                    "--no-deps",
                    "kokoro-onnx",
                ],
                capture_output=True,
                text=True,
            )
            importlib.invalidate_caches()

    def _load_kokoro_engine(self, allow_download: bool = True, play_greeting: bool = False) -> bool:
        """Loads local Kokoro-ONNX engine (native package or built-in DirectEngine)."""
        self._kokoro_init_attempted = True
        if self.kokoro is not None:
            self._start_play_worker()
            self._start_synth_worker()
            return True
        model_path, voices_path = (
            self._find_model_files() if allow_download else self._search_existing_model_files()
        )
        if not (model_path and voices_path):
            return False
        print(
            f"[LocalVoice] Found local Kokoro model files: {model_path.name} & {voices_path.name} ({model_path.parent})",
            flush=True,
        )
        try:
            self._ensure_kokoro_runtime_deps()
            try:
                if sys.version_info >= (3, 14):
                    raise RuntimeError("Prefer built-in DirectKokoroEngine on Python 3.14+")
                from kokoro_onnx import Kokoro

                self.kokoro = Kokoro(str(model_path), str(voices_path))
                self.voice_style = self.resolve_voice(self.voice_name)
                self.kokoro.create("Okey-dokey.", voice=self.voice_style, speed=1.05, lang=self.lang)
                engine_label = "Kokoro-ONNX"
            except Exception:
                self.kokoro = _DirectKokoroEngine(str(model_path), str(voices_path))
                self.voice_style = self.resolve_voice(self.voice_name)
                self.kokoro.create("Okey-dokey.", voice=self.voice_style, speed=1.05, lang=self.lang)
                engine_label = "Kokoro-ONNX (Direct Engine)"

            self._start_play_worker()
            self._start_synth_worker()
            threading.Thread(target=self._prewarm_barks_worker, daemon=True).start()
            print(
                f"[LocalVoice] {engine_label} synchronous streaming ready (voice='{self.voice_name}', lang='{self.lang}').",
                flush=True,
            )
            if play_greeting and personas.use_prerecorded_barks():
                self.play_bark_fast("Okey-dokey, let's get to it!", distance_m=2.0)
            return True
        except Exception as e:
            self.kokoro = None
            print(
                f"[LocalVoice] Kokoro runtime warning on Python {sys.version.split()[0]} ({sys.executable}): {e}",
                flush=True,
            )
            return False

    def _init_voice_engine(self) -> None:
        if self.tts_backend == "koboldcpp":
            self.use_kobold_tts = True
            self.kokoro = None
            self._start_synth_worker()
            v_desc = self.kobold_tts_voice or "auto (active KoboldCpp voice)"
            print(
                f"[LocalVoice] KoboldCpp (audio.cpp / Qwen3-TTS / PocketTTS) HTTP TTS ready at {self.kobold_tts_url} (voice='{v_desc}').",
                flush=True,
            )
            return

        if self._load_kokoro_engine(allow_download=True, play_greeting=True):
            return

        # Automatic fallback to KoboldCpp audio.cpp TTS when tts_backend == "auto"
        if self.tts_backend == "auto":
            self.use_kobold_tts = True
            self._start_synth_worker()
            model_path, voices_path = self._search_existing_model_files()
            if model_path and voices_path:
                print(
                    f"[LocalVoice] Auto-enabled KoboldCpp (audio.cpp) TTS fallback at {self.kobold_tts_url} "
                    f"because Python {sys.version.split()[0]} could not load onnxruntime.",
                    flush=True,
                )
            else:
                print(
                    f"[LocalVoice] Local Kokoro-ONNX files not found; auto-enabled KoboldCpp (audio.cpp) TTS fallback at {self.kobold_tts_url} "
                    f"(or place kokoro-v1.0.int8.onnx & voices-v1.0.bin in {LOCAL_MODELS_DIR}).",
                    flush=True,
                )
        else:
            print("[LocalVoice] Running in pre-cached barks + HUD mode.", flush=True)

    def resolve_voice(self, name: str):
        """Returns either a custom blended style vector ('lucy_blend') or a standard Kokoro voice style."""
        if not self.kokoro:
            return name
        if name == "lucy_blend" and np is not None:
            return (
                0.60 * self.kokoro.get_voice_style("af_heart")
                + 0.25 * self.kokoro.get_voice_style("af_bella")
                + 0.15 * self.kokoro.get_voice_style("bf_emma")
            ).astype(np.float32)
        if name in self.kokoro.get_voices():
            return self.kokoro.get_voice_style(name)
        return self.kokoro.get_voice_style("af_heart")

    def _synthesize_single_clause(self, clause: str, gain: float, trace=None) -> bytes | None:
        clean_clause = _sanitize_text_for_tts(clause, lang=self.lang)
        if not clean_clause:
            return None
        if self.use_kobold_tts:
            max_tot = 5.5 if _use_fast_lip(trace) else 12.0
            silent_peak_thresh = max(16, int(round(80 * min(1.0, max(0.15, gain)))))
            wav = self._synth_koboldcpp_wav(clean_clause, gain=gain, max_total_s=max_tot, trace=trace)
            if wav is not None:
                peak, rms = _wav_pcm_stats(wav)
                if peak < silent_peak_thresh:
                    if trace is not None:
                        diag_log.emit(
                            "8B.TTS_SILENT",
                            f"backend=koboldcpp peak={peak} rms={rms:.4f} text={clean_clause!r}",
                            trace=trace,
                        )
                    retry_txt = re.sub(r"[^0-9A-Za-zÀ-ÿ'\s]", " ", clean_clause)
                    retry_txt = re.sub(r"\s+", " ", retry_txt).strip()
                    wav = None
                    if retry_txt:
                        wav2 = self._synth_koboldcpp_wav(retry_txt, gain=gain, max_total_s=max_tot, trace=trace)
                        if wav2 is not None:
                            peak2, _ = _wav_pcm_stats(wav2)
                            if peak2 >= silent_peak_thresh:
                                wav = wav2
                if wav is not None:
                    return wav
            if not self._interrupt_event.is_set():
                if self.kokoro is None and not self._kokoro_init_attempted:
                    self._load_kokoro_engine(allow_download=False, play_greeting=False)
                if self.kokoro is not None:
                    with self._kokoro_lock:
                        samples, sr = self.kokoro.create(clean_clause, voice=self.voice_style, speed=1.04, lang=self.lang)
                    if self._kobold_tts_consec_fails >= 1 and not self._fallback_kokoro_active:
                        self._fallback_kokoro_active = True
                        print(
                            "[LocalVoice] KoboldCpp TTS failed/disconnected; temporarily failing over to local Kokoro-ONNX until KoboldCpp recovers.",
                            flush=True,
                        )
                    reason = "koboldcpp_tts_error" if self._kobold_tts_consec_fails >= 1 else "koboldcpp_silent_wav"
                    if trace is not None:
                        diag_log.emit("8C.TTS_FALLBACK", f"backend=kokoro_onnx reason={reason}", trace=trace)
                    return _float_to_wav(samples, sr, gain=gain)
            return None
        if self.kokoro is not None:
            with self._kokoro_lock:
                samples, sr = self.kokoro.create(clean_clause, voice=self.voice_style, speed=1.04, lang=self.lang)
            return _float_to_wav(samples, sr, gain=gain)
        return None

    def _custom_bark_cache_path(self, text: str, p_name: str) -> Path:
        cdir = Path.home() / ".lucy_ai_bridge" / "custom_barks_en"
        cdir.mkdir(parents=True, exist_ok=True)
        v_id = self.kobold_tts_voice if self.use_kobold_tts else self.voice_name
        key = f"{self.tts_backend}|{self.use_kobold_tts}|{v_id}|{p_name.strip().lower()}|{self.volume:.2f}|{text}"
        digest = hashlib.sha1(key.encode("utf-8")).hexdigest()[:16]
        return cdir / f"{digest}.wav"

    def play_bark_fast(self, text: str, distance_m: float = 2.0, trace=None) -> float:
        """Plays a pre-cached iconic bark from disk in 0.00s latency (or streams it if not cached yet)."""
        self._sync_from_ini()
        if not self.enabled or not text or distance_m > 45.0:
            return 0.0
        self._interrupt_event.clear()
        if not self.can_use_ingame_fuz_audio(distance_m) and self._strict_3d_only_active():
            if trace is not None:
                _deny = self.fuz_deny_reason(distance_m) or "2d_fallback_disabled"
                diag_log.emit("11.PLAY_START", f"mode=SKIPPED_STRICT_3D reason={_deny}", trace=trace)
            return 0.0
        p_name = personas.player_name()
        has_custom_name = p_name.strip().lower() not in ("", "vault dweller", "blue", "morador del refugio", "azul")
        if has_custom_name:
            text = re.sub(r"\bVault Dweller\b", p_name, text)
        if not self.use_kobold_tts and personas.use_prerecorded_barks() and not has_custom_name:
            try:
                from barks import bark_cache_path

                cache_f = bark_cache_path(text, self.voice_name)
                if cache_f.exists():
                    wav_bytes = cache_f.read_bytes()
                    prefer_fuz = self.can_use_ingame_fuz_audio(distance_m)
                    _boost = 1.0
                    if prefer_fuz:
                        wav_bytes, _boost = _boost_wav_for_3d_distance(wav_bytes, distance_m, self.volume)
                    if trace is not None:
                        _pk, _rms = _wav_pcm_stats(wav_bytes)
                        _btag = f" dist={distance_m:.1f}m boost={_boost:.2f}x" if prefer_fuz else ""
                        diag_log.emit(
                            "8.TTS_DONE",
                            f"backend=bark_cache_hit synth_ms=0 wav_dur_s={wav_duration_seconds(wav_bytes):.2f} peak={_pk} rms={_rms:.4f}{_btag} text={text!r}",
                            trace=trace,
                        )
                    try:
                        self._play_queue.put_nowait((wav_bytes, text, prefer_fuz, None, trace, 1, 1))
                    except queue.Full:
                        pass
                    return 0.0
                elif self.kokoro is not None:
                    t_b0 = time.perf_counter()
                    if trace is not None:
                        diag_log.emit("7.TTS_START", f"backend=kokoro_bark_miss chars={len(text)} text={text!r}", trace=trace)
                    with self._kokoro_lock:
                        samples, sr = self.kokoro.create(text, voice=self.voice_style, speed=1.04, lang=self.lang)
                    wav_bytes = _float_to_wav(samples, sr, gain=self.volume)
                    try:
                        cache_f.write_bytes(wav_bytes)
                    except OSError:
                        pass
                    prefer_fuz = self.can_use_ingame_fuz_audio(distance_m)
                    _boost = 1.0
                    if prefer_fuz:
                        wav_bytes, _boost = _boost_wav_for_3d_distance(wav_bytes, distance_m, self.volume)
                    if trace is not None:
                        _pk, _rms = _wav_pcm_stats(wav_bytes)
                        _btag = f" dist={distance_m:.1f}m boost={_boost:.2f}x" if prefer_fuz else ""
                        diag_log.emit(
                            "8.TTS_DONE",
                            f"backend=kokoro_bark_miss synth_ms={int(round((time.perf_counter() - t_b0) * 1000.0))} wav_dur_s={wav_duration_seconds(wav_bytes):.2f} peak={_pk} rms={_rms:.4f}{_btag}",
                            trace=trace,
                        )
                    try:
                        self._play_queue.put_nowait((wav_bytes, text, prefer_fuz, None, trace, 1, 1))
                    except queue.Full:
                        pass
                    return 0.05
            except Exception:
                pass
        if personas.use_prerecorded_barks() and (self.use_kobold_tts or has_custom_name) and (self.kokoro is not None or self.use_kobold_tts):
            try:
                cache_f = self._custom_bark_cache_path(text, p_name)
                prefer_fuz = self.can_use_ingame_fuz_audio(distance_m)
                if cache_f.is_file():
                    wav_bytes = cache_f.read_bytes()
                    if wav_bytes.startswith(b"RIFF"):
                        _boost = 1.0
                        if prefer_fuz:
                            wav_bytes, _boost = _boost_wav_for_3d_distance(wav_bytes, distance_m, self.volume)
                        if trace is not None:
                            _pk, _rms = _wav_pcm_stats(wav_bytes)
                            _btag = f" dist={distance_m:.1f}m boost={_boost:.2f}x" if prefer_fuz else ""
                            diag_log.emit(
                                "8.TTS_DONE",
                                f"backend=custom_bark_cache_hit synth_ms=0 wav_dur_s={wav_duration_seconds(wav_bytes):.2f} peak={_pk} rms={_rms:.4f}{_btag} text={text!r}",
                                trace=trace,
                            )
                        prebuilt = None
                        if self.lip_driver is not None:
                            _, fuz_b, has_emb = self.lip_driver.prepare_clause_payload(
                                wav_bytes, text=text, prefer_true_fuz=prefer_fuz, fast_lip=_use_waveform_lip(trace)
                            )
                            if fuz_b:
                                prebuilt = (fuz_b, has_emb)
                            self._emit_fuz_build_diag(trace, 1, 1)
                        try:
                            self._play_queue.put_nowait((wav_bytes, text, prefer_fuz, prebuilt, trace, 1, 1))
                        except queue.Full:
                            pass
                        return 0.0

                def _synth_and_cache_custom_bark() -> None:
                    self._set_synth_active(1)
                    try:
                        t_cb0 = time.perf_counter()
                        if trace is not None:
                            diag_log.emit(
                                "7.TTS_START",
                                f"backend={'kobold_bark' if self.use_kobold_tts else 'kokoro_custom_bark'} chars={len(text)} text={text!r}",
                                trace=trace,
                            )
                        wav_b = self._synthesize_single_clause(text, gain=self.volume, trace=trace)
                        if not wav_b or not wav_b.startswith(b"RIFF") or self._interrupt_event.is_set():
                            return
                        try:
                            cache_f.write_bytes(wav_b)
                        except OSError:
                            pass
                        _boost = 1.0
                        if prefer_fuz:
                            wav_b, _boost = _boost_wav_for_3d_distance(wav_b, distance_m, self.volume)
                        if trace is not None:
                            _pk, _rms = _wav_pcm_stats(wav_b)
                            _btag = f" dist={distance_m:.1f}m boost={_boost:.2f}x" if prefer_fuz else ""
                            diag_log.emit(
                                "8.TTS_DONE",
                                f"synth_ms={int(round((time.perf_counter() - t_cb0) * 1000.0))} wav_dur_s={wav_duration_seconds(wav_b):.2f} peak={_pk} rms={_rms:.4f}{_btag}",
                                trace=trace,
                            )
                        pb = None
                        if self.lip_driver is not None:
                            _, fb, he = self.lip_driver.prepare_clause_payload(
                                wav_b, text=text, prefer_true_fuz=prefer_fuz, fast_lip=_use_waveform_lip(trace)
                            )
                            if fb:
                                pb = (fb, he)
                            self._emit_fuz_build_diag(trace, 1, 1)
                        self._play_queue.put((wav_b, text, prefer_fuz, pb, trace, 1, 1))
                    except Exception:
                        pass
                    finally:
                        self._set_synth_active(-1)

                if trace is not None:
                    diag_log.emit("6.TTS_QUEUE", f"kind=custom_bark_async chars={len(text)}", trace=trace)
                threading.Thread(target=_synth_and_cache_custom_bark, daemon=True).start()
                return 0.15
            except Exception:
                pass
        if not self.kokoro and not self.use_kobold_tts:
            return 0.0
        self.speak(text, distance_m=distance_m, block=False, trace=trace)
        return 0.18

    def stage_ingame_bark_lipsync(self, text: str) -> None:
        """Stages waveform-synchronized `.fuz` lip-sync when Fallout 4 plays a pre-cached in-game bark."""
        if self.lip_driver is None or not text:
            return
        try:
            from barks import bark_cache_path
            from lip_sync import stage_lipsync_for_duration

            cf = bark_cache_path(text, self.voice_name)
            wav_bytes = cf.read_bytes() if cf.exists() else None
            if wav_bytes:
                dur_s, _ = self.lip_driver.start_clause_lipsync(wav_bytes, text=text, prefer_true_fuz=False)
            else:
                dur_s = max(2.2, min(6.5, len(text.split()) * 0.36))
                stage_lipsync_for_duration(dur_s, spoken_text=text)

            def _clear_later(d: float) -> None:
                time.sleep(max(0.8, d))
                if (
                    self.lip_driver is not None
                    and not self._stream_active
                    and not self._currently_playing
                    and not self._currently_synthesizing
                    and self._play_queue.empty()
                    and self._synth_queue.empty()
                ):
                    self.lip_driver.stop_lipsync()

            threading.Thread(target=_clear_later, args=(dur_s,), daemon=True).start()
        except Exception:
            pass

    def _prewarm_barks_worker(self) -> None:
        """Pre-synthesizes and caches all iconic Lucy barks on disk for 0.00s instant playback."""
        if not self.kokoro:
            return
        try:
            from barks import BARKS_EN, bark_cache_path

            built = 0
            for lines in BARKS_EN.values():
                for line in lines:
                    cf = bark_cache_path(line, self.voice_name)
                    if not cf.exists():
                        with self._kokoro_lock:
                            samples, sr = self.kokoro.create(line, voice=self.voice_style, speed=1.04, lang=self.lang)
                        wav_bytes = _float_to_wav(samples, sr, gain=self.volume)
                        cf.write_bytes(wav_bytes)
                        built += 1
            if built > 0:
                print(f"[LocalVoice-EN] Pre-cached {built} iconic voice barks (0.00s latency).", flush=True)
        except Exception as e:
            print(f"[LocalVoice-EN] Bark prewarm note: {e}", flush=True)

    def speak_clause(self, clause: str, distance_m: float = 2.0, trace=None) -> None:
        """Immediately queues a single clause for synthesis and playback (used by token streaming)."""
        self._sync_from_ini()
        if not self.enabled or (not self.kokoro and not self.use_kobold_tts) or not clause or distance_m > 45.0:
            return
        if time.monotonic() >= self._interrupted_until:
            self._interrupt_event.clear()
        clause = clause.strip()
        if not clause:
            return
        if trace is not None:
            diag_log.emit(
                "6.TTS_QUEUE",
                f"kind=clause_stream chars={len(clause)} qsize={self._synth_queue.qsize()} text={clause!r}",
                trace=trace,
            )
        try:
            self._synth_queue.put_nowait(([clause], distance_m, trace))
        except queue.Full:
            pass

    def speak(self, text: str, distance_m: float = 2.0, block: bool = False, trace=None) -> float:
        """Streams `text` clause-by-clause. Returns time-to-first-audio (ms) if `block=True`."""
        self._sync_from_ini()
        if not self.enabled or (not self.kokoro and not self.use_kobold_tts) or not text or distance_m > 45.0:
            return 0.0
        if time.monotonic() >= self._interrupted_until:
            self._interrupt_event.clear()
        clauses = split_into_clauses(text)
        clauses = [c for c in clauses if c]
        if not clauses:
            return 0.0

        if not block:
            if trace is not None:
                diag_log.emit(
                    "6.TTS_QUEUE",
                    f"kind=full_reply clauses={len(clauses)} chars={len(text)} qsize={self._synth_queue.qsize()}",
                    trace=trace,
                )
            try:
                self._synth_queue.put_nowait((clauses, distance_m, trace))
            except queue.Full:
                pass
            return 0.0

        # Synchronous blocking mode with TTFA measurement (great for testing/demos)
        prefer_fuz = self.can_use_ingame_fuz_audio(distance_m)
        if not prefer_fuz and self._strict_3d_only_active():
            _deny = self.fuz_deny_reason(distance_m) or "2d_fallback_disabled"
            if _deny == "in_menu":
                wait_cap = 5.0 if _use_fast_lip(trace) else 15.0
                if trace is not None:
                    diag_log.emit("6B.WAIT_MENU_EXIT", f"max_wait_s={wait_cap:.1f}", trace=trace)
                if self._wait_for_menu_exit_for_3d(max_wait_s=wait_cap):
                    prefer_fuz = self.can_use_ingame_fuz_audio(distance_m)
                    _deny = "" if prefer_fuz else (self.fuz_deny_reason(distance_m) or "2d_fallback_disabled")
                else:
                    _deny = "in_menu_timeout"
            if not prefer_fuz:
                if trace is not None:
                    diag_log.emit("11.PLAY_START", f"mode=SKIPPED_STRICT_3D reason={_deny}", trace=trace)
                return 0.0
        _short_fuz_reply = prefer_fuz and len(clauses) > 1 and sum(len(c.strip()) for c in clauses) <= 65
        if (_use_fast_lip(trace) or _short_fuz_reply or (prefer_fuz and not personas.fuz_clause_streaming_enabled())) and len(clauses) > 1:
            clauses = [" ".join(c.strip() for c in clauses if c.strip())]
        dist_factor = 1.0 if (prefer_fuz or distance_m <= 8.0) else max(0.25, 1.0 - 0.75 * (distance_m - 8.0) / 32.0)
        gain = self.volume * dist_factor
        local_q: queue.Queue = queue.Queue()
        producer_done = [False]
        ttfa_ms = 0.0
        t0 = time.perf_counter()
        n_total = len(clauses)

        def producer():
            nonlocal ttfa_ms
            try:
                for idx, clause in enumerate(clauses):
                    if self._interrupt_event.is_set():
                        break
                    t_s0 = time.perf_counter()
                    if trace is not None:
                        diag_log.emit(
                            "7.TTS_START",
                            f"backend={'koboldcpp' if self.use_kobold_tts else 'kokoro'} clause={idx + 1}/{n_total} chars={len(clause)} text={clause!r}",
                            trace=trace,
                        )
                    wav_bytes = self._synthesize_single_clause(clause, gain=gain, trace=trace)
                    if wav_bytes and not self._interrupt_event.is_set():
                        _boost = 1.0
                        if prefer_fuz:
                            wav_bytes, _boost = _boost_wav_for_3d_distance(wav_bytes, distance_m, self.volume)
                        if trace is not None:
                            _pk, _rms = _wav_pcm_stats(wav_bytes)
                            _btag = f" dist={distance_m:.1f}m boost={_boost:.2f}x" if prefer_fuz else ""
                            diag_log.emit(
                                "8.TTS_DONE",
                                f"clause={idx + 1}/{n_total} synth_ms={int(round((time.perf_counter() - t_s0) * 1000.0))} wav_dur_s={wav_duration_seconds(wav_bytes):.2f} peak={_pk} rms={_rms:.4f}{_btag}",
                                trace=trace,
                            )
                        prebuilt = None
                        if self.lip_driver is not None:
                            _, fuz_b, has_emb = self.lip_driver.prepare_clause_payload(
                                wav_bytes, text=clause, prefer_true_fuz=prefer_fuz, fast_lip=_use_waveform_lip(trace)
                            )
                            if fuz_b:
                                prebuilt = (fuz_b, has_emb)
                            self._emit_fuz_build_diag(trace, idx + 1, n_total)
                        if idx == 0:
                            ttfa_ms = (time.perf_counter() - t0) * 1000.0
                        local_q.put((wav_bytes, clause, prefer_fuz, prebuilt, trace, idx + 1, n_total))
            finally:
                producer_done[0] = True
                local_q.put(None)

        threading.Thread(target=producer, daemon=True).start()
        try:
            while True:
                item = local_q.get()
                if item is None:
                    break
                wav, c_txt, pfuz, prebuilt, tr, c_idx, c_tot = self._unpack_play_item(item)
                self._execute_clause_playback(
                    wav,
                    c_txt,
                    pfuz,
                    prebuilt,
                    trace=tr,
                    clause_idx=c_idx,
                    clause_total=c_tot,
                    has_more_queued=lambda: (not local_q.empty()) or (not producer_done[0]),
                )
        finally:
            if self.lip_driver is not None:
                self.lip_driver.stop_lipsync()
        return ttfa_ms

    def _synth_worker(self) -> None:
        while True:
            q_item = self._synth_queue.get()
            if isinstance(q_item, tuple) and len(q_item) >= 3:
                clauses, distance_m, trace = q_item[0], q_item[1], q_item[2]
            else:
                clauses, distance_m = q_item
                trace = None
            self._set_synth_active(1)
            try:
                prefer_fuz = self.can_use_ingame_fuz_audio(distance_m)
                if not prefer_fuz and self._strict_3d_only_active():
                    _deny = self.fuz_deny_reason(distance_m) or "2d_fallback_disabled"
                    if _deny == "in_menu":
                        wait_cap = 5.0 if _use_fast_lip(trace) else 15.0
                        if trace is not None:
                            diag_log.emit("6B.WAIT_MENU_EXIT", f"max_wait_s={wait_cap:.1f}", trace=trace)
                        if self._wait_for_menu_exit_for_3d(max_wait_s=wait_cap):
                            prefer_fuz = self.can_use_ingame_fuz_audio(distance_m)
                            _deny = "" if prefer_fuz else (self.fuz_deny_reason(distance_m) or "2d_fallback_disabled")
                        else:
                            _deny = "in_menu_timeout"
                    if not prefer_fuz:
                        if trace is not None:
                            diag_log.emit("11.PLAY_START", f"mode=SKIPPED_STRICT_3D reason={_deny}", trace=trace)
                        continue
                _short_fuz_reply = prefer_fuz and len(clauses) > 1 and sum(len(c.strip()) for c in clauses) <= 65
                if (_use_fast_lip(trace) or _short_fuz_reply or (prefer_fuz and not personas.fuz_clause_streaming_enabled())) and len(clauses) > 1:
                    clauses = [" ".join(c.strip() for c in clauses if c.strip())]
                dist_factor = 1.0 if (prefer_fuz or distance_m <= 8.0) else max(0.25, 1.0 - 0.75 * (distance_m - 8.0) / 32.0)
                gain = self.volume * dist_factor
                n_total = len(clauses)
                for idx, clause in enumerate(clauses):
                    if self._interrupt_event.is_set():
                        break
                    if (
                        trace is not None
                        and getattr(trace, "event", "") in ("combat_kill", "combat_taunt", "combat_start")
                        and (time.monotonic() - trace.t0_mono) > 10.0
                    ):
                        diag_log.emit("DROP_STALE", f"stage=synth_worker_clause idx={idx + 1}/{n_total}", trace=trace)
                        break
                    try:
                        t_s0 = time.perf_counter()
                        if trace is not None:
                            diag_log.emit(
                                "7.TTS_START",
                                f"backend={'koboldcpp' if self.use_kobold_tts else 'kokoro'} clause={idx + 1}/{n_total} chars={len(clause)} text={clause!r}",
                                trace=trace,
                            )
                        wav_bytes = self._synthesize_single_clause(clause, gain=gain, trace=trace)
                        if wav_bytes and not self._interrupt_event.is_set():
                            _boost = 1.0
                            if prefer_fuz:
                                wav_bytes, _boost = _boost_wav_for_3d_distance(wav_bytes, distance_m, self.volume)
                            if trace is not None:
                                _pk, _rms = _wav_pcm_stats(wav_bytes)
                                _btag = f" dist={distance_m:.1f}m boost={_boost:.2f}x" if prefer_fuz else ""
                                diag_log.emit(
                                    "8.TTS_DONE",
                                    f"clause={idx + 1}/{n_total} synth_ms={int(round((time.perf_counter() - t_s0) * 1000.0))} wav_dur_s={wav_duration_seconds(wav_bytes):.2f} peak={_pk} rms={_rms:.4f}{_btag}",
                                    trace=trace,
                                )
                            prebuilt = None
                            if self.lip_driver is not None:
                                _, fuz_b, has_emb = self.lip_driver.prepare_clause_payload(
                                    wav_bytes, text=clause, prefer_true_fuz=prefer_fuz, fast_lip=_use_waveform_lip(trace)
                                )
                                if fuz_b:
                                    prebuilt = (fuz_b, has_emb)
                                self._emit_fuz_build_diag(trace, idx + 1, n_total)
                            self._play_queue.put((wav_bytes, clause, prefer_fuz, prebuilt, trace, idx + 1, n_total))
                        elif not wav_bytes:
                            if (idx == 0 and _use_fast_lip(trace)) or (
                                self.use_kobold_tts and time.monotonic() < self._kobold_tts_down_until
                            ):
                                break
                    except Exception as e:
                        print(f"[LocalVoice] Clause synth error: {e}", flush=True)
            finally:
                self._set_synth_active(-1)
                if (
                    self.lip_driver is not None
                    and not self._stream_active
                    and not self._currently_synthesizing
                    and not self._currently_playing
                    and self._play_queue.empty()
                    and self._synth_queue.empty()
                ):
                    self.lip_driver.stop_lipsync()

    def _play_worker(self) -> None:
        while True:
            item = self._play_queue.get()
            wav_bytes, clause_txt, prefer_fuz, prebuilt, trace, c_idx, c_tot = self._unpack_play_item(item)
            try:
                self._execute_clause_playback(
                    wav_bytes,
                    clause_txt,
                    prefer_fuz,
                    prebuilt,
                    trace=trace,
                    clause_idx=c_idx,
                    clause_total=c_tot,
                    has_more_queued=lambda: (not self._synth_queue.empty()) or self._currently_synthesizing,
                )
            except Exception as e:
                print(f"[LocalVoice] Audio playback error: {e}", flush=True)
            finally:
                if (
                    self.lip_driver is not None
                    and not self._stream_active
                    and not self._currently_synthesizing
                    and self._play_queue.empty()
                    and self._synth_queue.empty()
                ):
                    self.lip_driver.stop_lipsync()
