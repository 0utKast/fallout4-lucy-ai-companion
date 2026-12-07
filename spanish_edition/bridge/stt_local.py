"""Motor 100% Local de Reconocimiento de Voz (STT) en Tiempo Real y Captura de Micrófono para Fallout 4 [Edición Español].

- Captura de micrófono nativa en Windows mediante `winmm.dll` (`ctypes` puro, 16 kHz mono PCM 16-bit, cero dependencias externas de PortAudio/PyAudio y compatible con Python 3.10 a 3.14+).
- Incluye búfer circular pre-roll de 250 ms en RAM para que jamás se corte la primera sílaba al pulsar la tecla de hablar (Push-to-Talk).
- Transcripción neuronal local ultrarrápida (~350-450 ms) en CPU (`INT8`, 0 MB VRAM) mediante `faster-whisper` (`Systran/faster-whisper-base` con descarga automática multimirror desde ModelScope/HuggingFace) y soporte alternativo para `KoboldCpp` (`/api/extra/transcribe`).
- Soporta Modo Pulsar para Hablar (Push-to-Talk: mantener `L3`, `F7` o `MOUSE4` sin perder el control del juego) y Modo Manos Libres (VAD con silenciamiento automático mientras Lucy habla).
"""

from collections import deque
import ctypes
from ctypes import wintypes
import importlib.util
import io
import json
import math
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import threading
import time
from typing import Callable
import urllib.request

try:
    import numpy as np
except ImportError:
    np = None

import personas

HERE = Path(__file__).resolve().parent
LOCAL_STT_MODELS_DIR = HERE / "models" / "stt"
USER_CACHE_STT_DIR = Path.home() / ".lucy_ai_bridge" / "models"

SAMPLE_RATE = 16000
CHUNK_SAMPLES = 1600  # 100 ms por bloque a 16 kHz (múltiplo exacto de tramas USB de 10 ms = 160 muestras)
CHUNK_BYTES = CHUNK_SAMPLES * 2
NUM_WAVEIN_BUFFERS = 8
PREROLL_CHUNKS = 3  # ~300 ms de pre-roll antes de pulsar la tecla

# Mapa de nombres de teclas para Push-to-Talk (Códigos Virtual-Key de Windows)
VK_MAP: dict[str, int] = {
    "B": 0x42,
    "V": 0x56,
    "N": 0x4E,
    "H": 0x48,
    "Y": 0x59,
    "U": 0x55,
    "K": 0x4B,
    "F6": 0x75,
    "F7": 0x76,
    "F9": 0x78,
    "F10": 0x79,
    "CAPS": 0x14,
    "CAPSLOCK": 0x14,
    "MOUSE4": 0x05,  # XBUTTON1 (botón lateral atrás del ratón)
    "MOUSE5": 0x06,  # XBUTTON2 (botón lateral adelante del ratón)
    "MMB": 0x04,     # Botón central del ratón
}

# Mapa de botones de mando Xbox (XInput nativo de Windows)
XBOX_BTN_MAP: dict[str, int] = {
    "L3": 0x0040,           # Pulsar stick izquierdo hacia dentro (XINPUT_GAMEPAD_LEFT_THUMB)
    "LS": 0x0040,
    "XBOX_LS": 0x0040,
    "XBOX_L3": 0x0040,
    "R3": 0x0080,           # Pulsar stick derecho hacia dentro (XINPUT_GAMEPAD_RIGHT_THUMB)
    "RS": 0x0080,
    "XBOX_RS": 0x0080,
    "XBOX_R3": 0x0080,
    "VIEW": 0x0020,         # Botón Vista / Select / Back (dos cuadraditos)
    "BACK": 0x0020,
    "SELECT": 0x0020,
    "XBOX_BACK": 0x0020,
    "XBOX_VIEW": 0x0020,
    "START": 0x0010,        # Botón Menú / Start
    "MENU": 0x0010,
    "XBOX_START": 0x0010,
    "LB": 0x0100,           # Botón superior izquierdo (Left Bumper)
    "L1": 0x0100,
    "XBOX_LB": 0x0100,
    "RB": 0x0200,           # Botón superior derecho (Right Bumper)
    "R1": 0x0200,
    "XBOX_RB": 0x0200,
    "DPAD_UP": 0x0001,      # Cruceta Arriba
    "XBOX_DPAD_UP": 0x0001,
    "DPAD_DOWN": 0x0002,    # Cruceta Abajo
    "XBOX_DPAD_DOWN": 0x0002,
    "DPAD_LEFT": 0x0004,    # Cruceta Izquierda
    "XBOX_DPAD_LEFT": 0x0004,
    "DPAD_RIGHT": 0x0008,   # Cruceta Derecha
    "XBOX_DPAD_RIGHT": 0x0008,
    "XBOX_A": 0x1000,
    "XBOX_B": 0x2000,
    "XBOX_X": 0x4000,
    "XBOX_Y": 0x8000,
}


class _XINPUT_GAMEPAD(ctypes.Structure):
    _fields_ = [
        ("wButtons", wintypes.WORD),
        ("bLeftTrigger", ctypes.c_ubyte),
        ("bRightTrigger", ctypes.c_ubyte),
        ("sThumbLX", ctypes.c_short),
        ("sThumbLY", ctypes.c_short),
        ("sThumbRX", ctypes.c_short),
        ("sThumbRY", ctypes.c_short),
    ]


class _XINPUT_STATE(ctypes.Structure):
    _fields_ = [
        ("dwPacketNumber", wintypes.DWORD),
        ("Gamepad", _XINPUT_GAMEPAD),
    ]


def _load_xinput_dll():
    for dll_name in ("xinput1_4", "xinput1_3", "xinput9_1_0"):
        try:
            return getattr(ctypes.windll, dll_name)
        except Exception:
            continue
    return None

# Frases fantasma típicas de Whisper ante silencios o ruidos de micrófono que deben ignorarse
WHISPER_HALLUCINATIONS_ES = {
    "subtitulos realizados por la comunidad de amara.org",
    "subtitulos por la comunidad de amara.org",
    "subtitulado por la comunidad de amara.org",
    "gracias por ver el video",
    "gracias por ver",
    "suscribete al canal",
    "hasta el proximo video",
    "thank you for watching",
    "thanks for watching",
    "you",
    ".",
    "...",
}

INITIAL_PROMPT_ES = (
    "Conversación en español con Lucy MacLean del Refugio 33 en Fallout 4. "
    "Términos: Lucy, Refugio 33, Refugio 111, Refugio 31, Refugio 32, Commonwealth, "
    "Sanctuary, Diamond City, Goodneighbor, Prydwen, Hermandad del Acero, Instituto, "
    "Minutemen, Ferrocarril, Hank MacLean, Norm, Maximus, Cooper Howard, Necrófago, "
    "Pip-Boy, Estimulante, RadAway, Servoarmadura, Regla de Oro, Oki-doki."
)


class _WAVEFORMATEX(ctypes.Structure):
    _pack_ = 1
    _fields_ = [
        ("wFormatTag", wintypes.WORD),
        ("nChannels", wintypes.WORD),
        ("nSamplesPerSec", wintypes.DWORD),
        ("nAvgBytesPerSec", wintypes.DWORD),
        ("nBlockAlign", wintypes.WORD),
        ("wBitsPerSample", wintypes.WORD),
        ("cbSize", wintypes.WORD),
    ]


class _WAVEHDR(ctypes.Structure):
    _fields_ = [
        ("lpData", ctypes.c_void_p),
        ("dwBufferLength", wintypes.DWORD),
        ("dwBytesRecorded", wintypes.DWORD),
        ("dwUser", ctypes.c_size_t),
        ("dwFlags", wintypes.DWORD),
        ("dwLoops", wintypes.DWORD),
        ("lpNext", ctypes.c_void_p),
        ("reserved", ctypes.c_size_t),
    ]


WHDR_DONE = 0x00000001
WHDR_PREPARED = 0x00000002
WAVE_MAPPER = 0xFFFFFFFF


class _WAVEINCAPSW(ctypes.Structure):
    _pack_ = 1
    _fields_ = [
        ("wMid", wintypes.WORD),
        ("wPid", wintypes.WORD),
        ("vDriverVersion", wintypes.UINT),
        ("szPname", wintypes.WCHAR * 32),
        ("dwFormats", wintypes.DWORD),
        ("wChannels", wintypes.WORD),
        ("wReserved1", wintypes.WORD),
    ]


VIRTUAL_MIC_KEYWORDS = (
    "steam streaming",
    "oculus virtual",
    "virtual desktop",
    "vb-audio",
    "cable output",
    "stereo mix",
    "mezcla estereo",
)


def _pipboy_beep(freq_hz: int = 880, dur_ms: int = 30) -> None:
    def _run():
        try:
            import winsound
            winsound.Beep(freq_hz, dur_ms)
        except Exception:
            pass
    threading.Thread(target=_run, daemon=True).start()


class WinMMWaveInStream:
    """Flujo continuo de captura de micrófono a 16 kHz mono mediante `winmm.dll` (cero librerías externas)."""

    def __init__(self, device_id: int = -1):
        self.winmm = ctypes.windll.winmm
        self.requested_device_id = device_id
        self.device_id = WAVE_MAPPER if device_id < 0 else int(device_id)
        self.device_name = "Predeterminado de Windows"
        self.is_virtual_mic = False
        self.h_wavein = ctypes.c_void_p()
        self._buffers: list[ctypes.Array] = []
        self._headers: list[_WAVEHDR] = []
        self._abandoned: list = []
        self._open = False
        self._received_any = False

    def _get_dev_name(self, dev_id: int) -> str:
        caps = _WAVEINCAPSW()
        uid = WAVE_MAPPER if dev_id < 0 else dev_id
        if self.winmm.waveInGetDevCapsW(ctypes.c_uint(uid), ctypes.byref(caps), ctypes.sizeof(caps)) == 0:
            return caps.szPname
        return f"Dispositivo {dev_id}"

    @staticmethod
    def _is_virtual_name(name: str) -> bool:
        low = name.lower()
        return any(k in low for k in VIRTUAL_MIC_KEYWORDS)

    def _select_best_device(self) -> tuple[int, str, bool]:
        num_devs = int(self.winmm.waveInGetNumDevs())
        if num_devs <= 0:
            return WAVE_MAPPER, "Sin micrófono", True
        if self.requested_device_id >= 0 and self.requested_device_id < num_devs:
            nm = self._get_dev_name(self.requested_device_id)
            return self.requested_device_id, nm, self._is_virtual_name(nm)

        physical_devs: list[tuple[int, str]] = []
        virtual_devs: list[tuple[int, str]] = []
        for idx in range(num_devs):
            nm = self._get_dev_name(idx)
            if self._is_virtual_name(nm):
                virtual_devs.append((idx, nm))
            else:
                physical_devs.append((idx, nm))

        if physical_devs:
            # Preferir micrófonos físicos reales (Razer Seiren, BT-01, Webcam, USB, Realtek) frente a Steam Streaming / Oculus Virtual
            return physical_devs[0][0], physical_devs[0][1], False
        if virtual_devs:
            return virtual_devs[0][0], virtual_devs[0][1], True
        nm0 = self._get_dev_name(0)
        return 0, nm0, self._is_virtual_name(nm0)

    def maybe_upgrade_to_physical_mic(self) -> bool:
        """Si actualmente solo había un micrófono virtual (Steam/Oculus) o estaba cerrado, comprueba si el usuario acaba de encender su micrófono físico."""
        if self._open and not self.is_virtual_mic:
            return True
        best_id, best_name, is_virt = self._select_best_device()
        if not is_virt and (not self._open or self.is_virtual_mic):
            if self._open:
                self.close()
            self.device_id = best_id
            if self.open():
                print(f"[LocalSTT-ES] Micrófono físico detectado y activado automáticamente: {self.device_name}", flush=True)
                return True
        elif not self._open:
            return self.open()
        return self._open

    def open(self) -> bool:
        if self._open:
            return True
        num_devs = int(self.winmm.waveInGetNumDevs())
        if num_devs <= 0:
            return False

        best_id, best_name, is_virt = self._select_best_device()
        self.device_id = best_id
        self.device_name = best_name
        self.is_virtual_mic = is_virt

        wfx = _WAVEFORMATEX(
            1,  # WAVE_FORMAT_PCM
            1,  # Mono
            SAMPLE_RATE,
            SAMPLE_RATE * 2,
            2,
            16,
            0,
        )
        h = ctypes.c_void_p()
        res = self.winmm.waveInOpen(
            ctypes.byref(h),
            ctypes.c_uint(self.device_id),
            ctypes.byref(wfx),
            0,
            0,
            0,
        )
        if res != 0 or not h.value:
            return False

        self.h_wavein = h
        self._buffers.clear()
        self._headers.clear()
        self._received_any = False
        hdr_sz = ctypes.sizeof(_WAVEHDR)
        for _ in range(NUM_WAVEIN_BUFFERS):
            buf = (ctypes.c_char * CHUNK_BYTES)()
            hdr = _WAVEHDR()
            hdr.lpData = ctypes.cast(buf, ctypes.c_void_p)
            hdr.dwBufferLength = CHUNK_BYTES
            hdr.dwFlags = 0
            self.winmm.waveInPrepareHeader(self.h_wavein, ctypes.byref(hdr), hdr_sz)
            self.winmm.waveInAddBuffer(self.h_wavein, ctypes.byref(hdr), hdr_sz)
            self._buffers.append(buf)
            self._headers.append(hdr)

        res_start = self.winmm.waveInStart(self.h_wavein)
        if res_start != 0:
            self.close()
            return False

        self._open = True
        self._last_chunk_at = time.monotonic()
        dev_idx = 0 if self.device_id == WAVE_MAPPER else self.device_id
        self.device_name = self._get_dev_name(dev_idx)
        return True

    def read_ready_chunks(self) -> list[bytes]:
        """Devuelve todos los bloques de 100 ms completados y los vuelve a encolar al instante."""
        if not self._open or not self.h_wavein.value:
            return []
        ready: list[bytes] = []
        hdr_sz = ctypes.sizeof(_WAVEHDR)
        now = time.monotonic()
        for i, hdr in enumerate(self._headers):
            if hdr.dwFlags & WHDR_DONE:
                self._received_any = True
                self._last_chunk_at = now
                n_bytes = int(hdr.dwBytesRecorded)
                if n_bytes > 0:
                    ready.append(self._buffers[i].raw[:n_bytes])
                hdr.dwFlags &= ~WHDR_DONE
                hdr.dwBytesRecorded = 0
                self.winmm.waveInAddBuffer(self.h_wavein, ctypes.byref(hdr), hdr_sz)

        # Watchdog USB: si pasan > 1.8s sin que el driver USB devuelva ningún bloque, reabrir limpiamente sin waveInReset
        if not ready and (now - getattr(self, "_last_chunk_at", now)) > 1.8:
            self.close()
            self.open()
        return ready

    def close(self) -> None:
        h_val = self.h_wavein.value
        if not h_val:
            self._open = False
            return
        headers_copy = list(self._headers)
        buffers_copy = list(self._buffers)
        self.h_wavein = ctypes.c_void_p()
        self._buffers.clear()
        self._headers.clear()
        self._open = False
        try:
            self.winmm.waveInStop(ctypes.c_void_p(h_val))
        except Exception:
            pass
        # Conservar referencias sin llamar a waveInReset para evitar el bloqueo de 15s de wdmaud.drv en micrófonos USB Razer
        self._abandoned.append((h_val, headers_copy, buffers_copy))


def _pcm16_to_float32(pcm_bytes: bytes):
    if np is not None:
        return np.frombuffer(pcm_bytes, dtype=np.int16).astype(np.float32) / 32768.0
    return None


def _pcm16_rms(pcm_bytes: bytes) -> float:
    if not pcm_bytes or len(pcm_bytes) < 2:
        return 0.0
    if np is not None:
        arr = np.frombuffer(pcm_bytes, dtype=np.int16).astype(np.float32) / 32768.0
        if arr.size == 0:
            return 0.0
        arr = arr - float(np.mean(arr))
        return float(np.sqrt(np.mean(arr * arr)))
    count = len(pcm_bytes) // 2
    shorts = struct.unpack(f"<{count}h", pcm_bytes[: count * 2])
    mean = sum(shorts) / max(1, count)
    acc = sum(((s - mean) / 32768.0) ** 2 for s in shorts)
    return math.sqrt(acc / max(1, count))


def _pcm16_peak(pcm_bytes: bytes) -> float:
    if not pcm_bytes or len(pcm_bytes) < 2:
        return 0.0
    if np is not None:
        arr = np.frombuffer(pcm_bytes, dtype=np.int16).astype(np.float32) / 32768.0
        if arr.size == 0:
            return 0.0
        arr = arr - float(np.mean(arr))
        return float(np.max(np.abs(arr)))
    count = len(pcm_bytes) // 2
    shorts = struct.unpack(f"<{count}h", pcm_bytes[: count * 2])
    mean = sum(shorts) / max(1, count)
    return max(abs(s - mean) / 32768.0 for s in shorts) if count > 0 else 0.0


class _PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [
        ("dwSize", wintypes.DWORD),
        ("cntUsage", wintypes.DWORD),
        ("th32ProcessID", wintypes.DWORD),
        ("th32DefaultHeapID", ctypes.c_void_p),
        ("th32ModuleID", wintypes.DWORD),
        ("cntThreads", wintypes.DWORD),
        ("th32ParentProcessID", wintypes.DWORD),
        ("pcPriClassBase", ctypes.c_long),
        ("dwFlags", wintypes.DWORD),
        ("szExeFile", wintypes.WCHAR * 260),
    ]


_FO4_PROC_NAMES = frozenset(("fallout4.exe", "fallout4vr.exe"))
_FO4_CLASS_NAMES = frozenset(("fallout4", "fallout4vr"))
_PID_EXE_CACHE: dict[int, str] = {}
_FO4_RUNNING_CACHE: tuple[float, bool] = (0.0, False)


def _is_fallout_process_running() -> bool:
    global _FO4_RUNNING_CACHE
    now = time.monotonic()
    if (now - _FO4_RUNNING_CACHE[0]) < 2.0:
        return _FO4_RUNNING_CACHE[1]
    running = False
    snap = None
    try:
        kernel32 = ctypes.windll.kernel32
        snap = kernel32.CreateToolhelp32Snapshot(0x00000002, 0)
        if snap and snap != wintypes.HANDLE(-1).value:
            pe = _PROCESSENTRY32W()
            pe.dwSize = ctypes.sizeof(_PROCESSENTRY32W)
            ok = kernel32.Process32FirstW(snap, ctypes.byref(pe))
            while ok:
                if (pe.szExeFile or "").lower() in _FO4_PROC_NAMES:
                    running = True
                    break
                ok = kernel32.Process32NextW(snap, ctypes.byref(pe))
    except Exception:
        pass
    finally:
        if snap and snap != wintypes.HANDLE(-1).value:
            try:
                ctypes.windll.kernel32.CloseHandle(snap)
            except Exception:
                pass
    _FO4_RUNNING_CACHE = (now, running)
    return running


def _get_foreground_context() -> tuple[bool, bool]:
    """Devuelve (fallout_en_primer_plano, bridge_en_primer_plano)."""
    try:
        user32 = ctypes.windll.user32
        hwnd = user32.GetForegroundWindow()
        if not hwnd:
            return (False, False)
        cls_buf = ctypes.create_unicode_buffer(64)
        user32.GetClassNameW(hwnd, cls_buf, 64)
        cls_name = (cls_buf.value or "").strip().lower()
        pid = wintypes.DWORD(0)
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        pid_val = int(pid.value)
        is_bridge = pid_val == os.getpid()
        if cls_name in _FO4_CLASS_NAMES:
            return (True, is_bridge)
        exe_name = _PID_EXE_CACHE.get(pid_val)
        if exe_name is None and pid_val > 0:
            exe_name = ""
            hproc = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid_val)
            if hproc:
                try:
                    pbuf = ctypes.create_unicode_buffer(512)
                    sz = wintypes.DWORD(512)
                    if ctypes.windll.kernel32.QueryFullProcessImageNameW(hproc, 0, pbuf, ctypes.byref(sz)):
                        exe_name = os.path.basename(pbuf.value).lower()
                finally:
                    ctypes.windll.kernel32.CloseHandle(hproc)
            if len(_PID_EXE_CACHE) > 128:
                _PID_EXE_CACHE.clear()
            _PID_EXE_CACHE[pid_val] = exe_name
        return (exe_name in _FO4_PROC_NAMES, is_bridge)
    except Exception:
        return (False, False)


def _pcm16_to_wav_bytes(pcm_bytes: bytes, sample_rate: int = SAMPLE_RATE) -> bytes:
    header = b"RIFF" + struct.pack("<I", 36 + len(pcm_bytes)) + b"WAVE"
    header += b"fmt " + struct.pack("<IHHIIHH", 16, 1, 1, sample_rate, sample_rate * 2, 2, 16)
    header += b"data" + struct.pack("<I", len(pcm_bytes))
    return header + pcm_bytes


def _level_bar(rms: float) -> str:
    """Convierte el nivel RMS del micrófono en un indicador visual estilo Pip-Boy."""
    bars = "▁▂▃▄▅▆▇█"
    norm = min(1.0, max(0.0, rms / 0.14))
    idx = min(len(bars) - 1, int(norm * (len(bars) - 1)))
    return bars[: idx + 1].ljust(4, "▁")


def _is_hallucination(text: str) -> bool:
    cleaned = text.strip().lower()
    for ch in ("¡", "!", "¿", "?", ".", ",", "«", "»", '"', "'", "-"):
        cleaned = cleaned.replace(ch, "")
    cleaned = " ".join(cleaned.split())
    if not cleaned or len(cleaned) < 2:
        return True
    for h in WHISPER_HALLUCINATIONS_ES:
        if cleaned == h or (len(h) > 12 and h in cleaned):
            return True
    return False


class LocalSTTEngine:
    """Motor de reconocimiento de voz 100% local en CPU (`faster-whisper` INT8 + fallback `KoboldCpp`)."""

    def __init__(
        self,
        model_size: str = "base",
        language: str = "es",
        stt_backend: str = "auto",
        koboldcpp_url: str = "http://127.0.0.1:5001",
    ):
        self.model_size = (model_size or "base").strip().lower()
        self.language = "es" if language.lower().startswith("es") else "en"
        self.stt_backend = (stt_backend or "auto").strip().lower()
        self.koboldcpp_url = koboldcpp_url.rstrip("/")
        self.whisper_model = None
        self.use_kobold_stt = False
        self.ready = False
        self._lock = threading.Lock()
        self._init_engine()

    def _ensure_faster_whisper_installed(self) -> bool:
        if importlib.util.find_spec("faster_whisper") is not None:
            return True
        if sys.version_info >= (3, 14):
            return False
        print("[LocalSTT-ES] Instalando `faster-whisper` para reconocimiento de voz local en CPU...", flush=True)
        try:
            subprocess.run(
                [sys.executable, "-m", "pip", "install", "--quiet", "faster-whisper"],
                capture_output=True,
                text=True,
                timeout=120,
            )
            importlib.invalidate_caches()
            return importlib.util.find_spec("faster_whisper") is not None
        except Exception:
            return False

    def _find_or_download_whisper_model(self) -> Path | None:
        folder_name = f"faster-whisper-{self.model_size}"
        candidates = [
            LOCAL_STT_MODELS_DIR / folder_name,
            USER_CACHE_STT_DIR / folder_name,
        ]
        for c in candidates:
            if (c / "model.bin").is_file() and (c / "model.bin").stat().st_size > 10_000_000:
                return c

        dst_dir = USER_CACHE_STT_DIR / folder_name
        dst_dir.mkdir(parents=True, exist_ok=True)
        required_files = ["config.json", "tokenizer.json", "vocabulary.txt", "model.bin"]

        mirrors = [
            f"https://www.modelscope.cn/api/v1/models/gpustack/{folder_name}/repo?Revision=master&FilePath=",
            f"https://www.modelscope.cn/api/v1/models/pengzhendong/{folder_name}/repo?Revision=master&FilePath=",
            f"https://huggingface.co/Systran/{folder_name}/resolve/main/",
            f"https://hf-mirror.com/Systran/{folder_name}/resolve/main/",
        ]

        for fname in required_files:
            fp = dst_dir / fname
            min_sz = 10_000_000 if fname == "model.bin" else 100
            if fp.is_file() and fp.stat().st_size >= min_sz:
                continue
            tmp_fp = dst_dir / f"{fname}.part"
            for base_url in mirrors:
                url = f"{base_url}{fname}"
                try:
                    if fname == "model.bin":
                        print(
                            f"[LocalSTT-ES] Descargando modelo de reconocimiento de voz `{folder_name}/{fname}`...",
                            flush=True,
                        )
                    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                    with urllib.request.urlopen(req, timeout=120.0) as resp, tmp_fp.open("wb") as wf:
                        shutil.copyfileobj(resp, wf, length=1024 * 512)
                    if tmp_fp.is_file() and tmp_fp.stat().st_size >= min_sz:
                        tmp_fp.replace(fp)
                        break
                except Exception:
                    continue

        if (dst_dir / "model.bin").is_file() and (dst_dir / "model.bin").stat().st_size > 10_000_000:
            return dst_dir
        return None

    def _init_engine(self) -> None:
        if self.stt_backend == "koboldcpp":
            self.use_kobold_stt = True
            self.ready = True
            print(f"[LocalSTT-ES] Reconocimiento de voz activo vía KoboldCpp ({self.koboldcpp_url}).", flush=True)
            return

        if self._ensure_faster_whisper_installed():
            model_dir = self._find_or_download_whisper_model()
            if model_dir is not None:
                try:
                    from faster_whisper import WhisperModel

                    cpu_threads = min(8, max(4, (os.cpu_count() or 8) // 2))
                    t0 = time.perf_counter()
                    self.whisper_model = WhisperModel(
                        str(model_dir),
                        device="cpu",
                        compute_type="int8",
                        cpu_threads=cpu_threads,
                    )
                    if np is not None:
                        dummy = np.zeros(SAMPLE_RATE, dtype=np.float32)
                        list(self.whisper_model.transcribe(dummy, language=self.language, beam_size=1)[0])
                    dt_ms = (time.perf_counter() - t0) * 1000.0
                    self.ready = True
                    print(
                        f"[LocalSTT-ES] Motor Faster-Whisper ({self.model_size}, INT8 CPU, {cpu_threads} hilos, 0% GPU) "
                        f"listo en {dt_ms:.0f} ms.",
                        flush=True,
                    )
                    return
                except Exception as e:
                    print(f"[LocalSTT-ES] Aviso al inicializar Faster-Whisper: {e}", flush=True)

        if self.stt_backend == "auto":
            self.use_kobold_stt = True
            self.ready = True
            print(
                f"[LocalSTT-ES] Usando endpoint STT de respaldo en KoboldCpp ({self.koboldcpp_url}/api/extra/transcribe).",
                flush=True,
            )

    def transcribe_pcm16(self, pcm_bytes: bytes) -> tuple[str, float]:
        """Transcribe un búfer PCM 16-bit 16 kHz en memoria RAM y devuelve `(texto, latencia_ms)`."""
        if not pcm_bytes or len(pcm_bytes) < int(SAMPLE_RATE * 2 * 0.18):
            return "", 0.0

        t0 = time.perf_counter()
        with self._lock:
            if self.whisper_model is not None and np is not None:
                try:
                    audio_f32 = _pcm16_to_float32(pcm_bytes)
                    if audio_f32.size > 0:
                        audio_f32 = audio_f32 - np.mean(audio_f32)
                    # Filtro paso-alto suave (~125 Hz) para eliminar zumbido de ventilador/USB (260 Hz) sin alterar la voz
                    if audio_f32.size > 128:
                        kernel = np.ones(128, dtype=np.float32) / 128.0
                        audio_f32 = (audio_f32 - np.convolve(audio_f32, kernel, mode="same")).astype(np.float32)
                    peak = float(np.max(np.abs(audio_f32))) if audio_f32.size > 0 else 0.0
                    if peak < 0.0012:
                        return "", 0.0
                    # Normalización automática de ganancia hasta 0.75 para voces bajas o micrófonos con ganancia moderada
                    if peak < 0.70:
                        audio_f32 = np.clip(audio_f32 * min(50.0, 0.75 / peak), -1.0, 1.0)
                    segments, _ = self.whisper_model.transcribe(
                        audio_f32,
                        language=self.language,
                        beam_size=2,
                        best_of=2,
                        temperature=0.0,
                        without_timestamps=True,
                        condition_on_previous_text=False,
                        no_speech_threshold=0.95,
                        log_prob_threshold=None,
                        compression_ratio_threshold=2.8,
                        initial_prompt="Lucy, Refugio 33, Fallout.",
                    )
                    text = " ".join(s.text.strip() for s in segments if s.text.strip()).strip()
                    dt_ms = (time.perf_counter() - t0) * 1000.0
                    if _is_hallucination(text):
                        return "", dt_ms
                    return text, dt_ms
                except Exception as e:
                    print(f"[LocalSTT-ES] Error en transcripción Faster-Whisper: {e}", flush=True)

            if self.use_kobold_stt:
                try:
                    import base64

                    wav_bytes = _pcm16_to_wav_bytes(pcm_bytes, SAMPLE_RATE)
                    b64_wav = base64.b64encode(wav_bytes).decode("ascii")
                    payload = {
                        "prompt": INITIAL_PROMPT_ES,
                        "langcode": self.language,
                        "audio_data": b64_wav,
                    }
                    req = urllib.request.Request(
                        f"{self.koboldcpp_url}/api/extra/transcribe",
                        data=json.dumps(payload).encode("utf-8"),
                        headers={"Content-Type": "application/json"},
                        method="POST",
                    )
                    with urllib.request.urlopen(req, timeout=10.0) as resp:
                        data = json.loads(resp.read().decode("utf-8"))
                        text = (data.get("text") or "").strip()
                        dt_ms = (time.perf_counter() - t0) * 1000.0
                        if _is_hallucination(text):
                            return "", dt_ms
                        return text, dt_ms
                except Exception:
                    pass

        return "", (time.perf_counter() - t0) * 1000.0


class VoiceInputController:
    """Controlador en segundo plano de micrófono para Fallout 4 (Push-to-Talk + Manos Libres VAD)."""

    def __init__(
        self,
        hud,
        voice,
        on_transcribed: Callable[[str], None],
    ):
        cfg = personas.current()
        self.hud = hud
        self.voice = voice
        self.on_transcribed = on_transcribed

        self.enabled = cfg.get("stt_enabled", True)
        self.mode = cfg.get("stt_mode", "ptt")  # "ptt" | "vad" | "off"
        if not self.enabled:
            self.mode = "off"

        self.ptt_keys: list[tuple[str, int]] = []
        self.xbox_ptt_masks: list[tuple[str, int]] = []
        self.ptt_label = "L3 o F7"
        self.vad_threshold = 0.006
        self.ptt_postroll_ms = 120
        self.vad_silence_ms = 480
        self._vad_noise_floor = 0.002
        self._last_cfg_sig: tuple[bool, str, float, int, int] | None = None
        self.reload_bindings(cfg, initial=True)

        self._xinput = _load_xinput_dll()
        self._xinput_port: int | None = None
        self._last_xinput_scan = 0.0
        self._xbox_l3_sprint_hold_since = 0.0
        self._xbox_mode_combo_was_down = False

        self.stt_engine = LocalSTTEngine(
            model_size=cfg.get("stt_model", "base"),
            language=cfg.get("language", "es"),
            stt_backend=cfg.get("stt_backend", "auto"),
            koboldcpp_url=cfg.get("koboldcpp_url", "http://127.0.0.1:5001"),
        )

        self._stream = WinMMWaveInStream()
        self._preroll: deque[bytes] = deque(maxlen=PREROLL_CHUNKS)
        self._active_chunks: list[bytes] = []
        self._recording = False
        self._manual_ptt_held = False
        self._record_started_at = 0.0
        self._last_voice_chunk_at = 0.0
        self._vad_speech_chunks = 0
        self._vad_alt_tab_paused = False
        self._transcribing = False

        if self.hud is not None:
            self.hud.bind_voice_controller(self)

        threading.Thread(target=self._loop, daemon=True).start()

    def reload_bindings(self, cfg: dict | None = None, initial: bool = False) -> bool:
        """Recarga en caliente stt_enabled, stt_ptt_keys y stt_vad_threshold desde companion.ini."""
        if cfg is None:
            cfg = personas.current()
        enabled = bool(cfg.get("stt_enabled", True))
        raw_keys = str(cfg.get("stt_ptt_keys", "L3, F7, MOUSE4") or "L3, F7, MOUSE4")
        try:
            vad_thresh = float(cfg.get("stt_vad_threshold", 0.006))
        except (ValueError, TypeError):
            vad_thresh = 0.006
        ptt_postroll_ms = personas.stt_ptt_postroll_ms()
        vad_silence_ms = personas.stt_vad_silence_ms()

        sig = (enabled, raw_keys.strip().upper(), round(vad_thresh, 5), ptt_postroll_ms, vad_silence_ms)
        if not initial and sig == self._last_cfg_sig:
            return False
        self._last_cfg_sig = sig
        self.ptt_postroll_ms = ptt_postroll_ms
        self.vad_silence_ms = vad_silence_ms
        self.enabled = enabled
        if not self.enabled and self.mode != "off":
            self.mode = "off"

        ptt_keys: list[tuple[str, int]] = []
        xbox_masks: list[tuple[str, int]] = []
        for k_str in raw_keys.split(","):
            k_clean = k_str.strip().upper()
            if not k_clean:
                continue
            if "+" in k_clean:
                parts = [p.strip() for p in k_clean.split("+") if p.strip()]
                if parts and all(p in XBOX_BTN_MAP for p in parts):
                    mask = 0
                    for p in parts:
                        mask |= XBOX_BTN_MAP[p]
                    xbox_masks.append((k_clean, mask))
                    continue
            if k_clean in XBOX_BTN_MAP:
                xbox_masks.append((k_clean, XBOX_BTN_MAP[k_clean]))
            elif k_clean in VK_MAP:
                ptt_keys.append((k_clean, VK_MAP[k_clean]))

        if not ptt_keys and not xbox_masks:
            xbox_masks = [("L3", XBOX_BTN_MAP["L3"])]
            ptt_keys = [("F7", 0x76), ("MOUSE4", 0x05)]

        self.xbox_ptt_masks = xbox_masks
        self.ptt_keys = ptt_keys
        label_parts: list[str] = []
        if xbox_masks:
            label_parts.append(xbox_masks[0][0])
        if ptt_keys:
            label_parts.append(ptt_keys[0][0])
        self.ptt_label = " o ".join(label_parts[:2]) if label_parts else "L3 o F7"
        self.vad_threshold = vad_thresh
        self._vad_noise_floor = min(self._vad_noise_floor, vad_thresh * 0.6)
        if not initial:
            self._update_hud_idle()
        return True

    def set_mode(self, new_mode: str) -> str:
        if new_mode not in ("ptt", "vad", "off"):
            new_mode = "ptt"
        self.mode = new_mode
        self._recording = False
        self._vad_speech_chunks = 0
        self._vad_alt_tab_paused = False
        self._active_chunks.clear()
        self._update_hud_idle()
        try:
            personas.save_user_override("stt_mode", self.mode)
        except Exception:
            pass
        print(f"[LocalSTT-ES] Modo de micrófono cambiado a: {self.mode.upper()}", flush=True)
        return self.mode

    def cycle_mode(self) -> str:
        order = ["ptt", "vad", "off"]
        idx = order.index(self.mode) if self.mode in order else 0
        return self.set_mode(order[(idx + 1) % len(order)])

    def set_manual_ptt(self, held: bool) -> None:
        self._manual_ptt_held = bool(held)

    def _read_xbox_gamepad(self) -> _XINPUT_GAMEPAD | None:
        if self._xinput is None:
            return None
        now = time.monotonic()
        st = _XINPUT_STATE()
        if self._xinput_port is not None:
            res = self._xinput.XInputGetState(self._xinput_port, ctypes.byref(st))
            if res == 0:
                return st.Gamepad
            self._xinput_port = None

        if (now - self._last_xinput_scan) < 1.0:
            return None
        self._last_xinput_scan = now
        for port in range(4):
            res = self._xinput.XInputGetState(port, ctypes.byref(st))
            if res == 0:
                self._xinput_port = port
                print(f"[LocalSTT-ES] Mando Xbox detectado en puerto XInput {port} (Pulsa y mantén L3 para hablar, o VIEW+R3 para cambiar a Manos Libres).", flush=True)
                return st.Gamepad
        return None

    def _check_xbox_mode_shortcut(self, gp: _XINPUT_GAMEPAD | None = None) -> None:
        if gp is None:
            gp = self._read_xbox_gamepad()
        if gp is None:
            self._xbox_mode_combo_was_down = False
            return
        # Atajo en mando Xbox: VIEW (dos cuadraditos, 0x0020) + R3 (stick derecho, 0x0080) cambia entre PTT -> Manos Libres -> OFF
        combo_mask = 0x0020 | 0x0080
        is_down = (gp.wButtons & combo_mask) == combo_mask
        if is_down and not self._xbox_mode_combo_was_down:
            self._xbox_mode_combo_was_down = True
            new_m = self.cycle_mode()
            if self.hud:
                if new_m == "vad":
                    self.hud.show("🎙️ Mando Xbox", "Modo Manos Libres (VAD) activado — Habla directamente sin pulsar botones", duration_s=4.0)
                elif new_m == "ptt":
                    self.hud.show("🎙️ Mando Xbox", f"Modo Pulsar para Hablar activado — Mantén [{self.ptt_label}] para hablar", duration_s=4.0)
                else:
                    self.hud.show("🎙️ Mando Xbox", "Micrófono desactivado (Pulsa VIEW+R3 para reactivar)", duration_s=3.5)
        elif not is_down:
            self._xbox_mode_combo_was_down = False

    def _is_ptt_pressed(self) -> bool:
        if self._manual_ptt_held:
            return True
        fallout_running = _is_fallout_process_running()
        is_fo4_fg, is_bridge_fg = _get_foreground_context()
        if fallout_running and not (is_fo4_fg or is_bridge_fg):
            return False

        # 1. Comprobar mando Xbox (XInput)
        if self.xbox_ptt_masks:
            gp = self._read_xbox_gamepad()
            if gp is not None:
                self._check_xbox_mode_shortcut(gp)
                # No activar PTT si se está pulsando el combo de cambio de modo VIEW+R3
                if (gp.wButtons & (0x0020 | 0x0080)) != (0x0020 | 0x0080):
                    for btn_name, mask in self.xbox_ptt_masks:
                        if (gp.wButtons & mask) == mask:
                            # Si el botón es L3 (0x0040) y el jugador está empujando el stick izquierdo al máximo para esprintar,
                            # esperar 0.25s de pulsación mantenida para no confundir un toque rápido de sprint con hablar.
                            if mask == 0x0040 and math.hypot(gp.sThumbLX, gp.sThumbLY) > 24000:
                                now = time.monotonic()
                                if self._xbox_l3_sprint_hold_since == 0.0:
                                    self._xbox_l3_sprint_hold_since = now
                                    continue
                                elif (now - self._xbox_l3_sprint_hold_since) < 0.25:
                                    continue
                            return True
                        elif mask == 0x0040:
                            self._xbox_l3_sprint_hold_since = 0.0

        # 2. Comprobar teclado y ratón (GetAsyncKeyState)
        try:
            user32 = ctypes.windll.user32
            chat_open = bool(self.hud and self.hud.chat_open)
            for k_name, vk in self.ptt_keys:
                # Las teclas de letra simple (p. ej. 'B') SOLO se activan cuando Fallout 4 está en primer plano (nunca en Alt-Tab o chat F8)
                if len(k_name) == 1 and k_name.isalpha():
                    if chat_open or not is_fo4_fg:
                        continue
                if bool(user32.GetAsyncKeyState(vk) & 0x8000):
                    return True
        except Exception:
            pass
        return False

    def _update_hud_idle(self) -> None:
        if not self.hud:
            return
        if self.mode == "off":
            self.hud.update_mic_indicator("off", f"🎙️ Mic: OFF")
        elif self.mode == "vad":
            self.hud.update_mic_indicator("idle_vad", f"🎙️ Manos Libres (VAD Activo)")
        else:
            self.hud.update_mic_indicator("idle_ptt", f"🎙️ Hablar: Mantén [{self.ptt_label}]")

    def _dispatch_transcription(self, pcm_bytes: bytes) -> None:
        self._transcribing = True
        try:
            peak_rms = _pcm16_rms(pcm_bytes) if pcm_bytes else 0.0
            dur_cap = len(pcm_bytes) / float(SAMPLE_RATE * 2) if pcm_bytes else 0.0
            peak_val = 0.0
            if pcm_bytes and np is not None:
                arr_dbg = np.frombuffer(pcm_bytes, dtype=np.int16).astype(np.float32) / 32768.0
                if arr_dbg.size > 0:
                    peak_val = float(np.max(np.abs(arr_dbg - np.mean(arr_dbg))))
            try:
                log_dir = HERE / "logs"
                log_dir.mkdir(parents=True, exist_ok=True)
                if pcm_bytes:
                    (log_dir / "last_voice_input.wav").write_bytes(_pcm16_to_wav_bytes(pcm_bytes, SAMPLE_RATE))
            except Exception:
                pass
            print(
                f"[LocalSTT-ES] Audio capturado de «{self._stream.device_name}»: "
                f"{dur_cap:.2f}s ({len(pcm_bytes)} bytes, pico={peak_val:.4f}, rms={peak_rms:.4f})",
                flush=True,
            )

            if peak_rms < 0.0005 and self._stream.is_virtual_mic:
                msg_virt = (
                    f"[Botón detectado, pero tu micrófono físico está apagado/desconectado — "
                    f"Windows solo detecta «{self._stream.device_name}» sin señal]"
                )
                print(f"[LocalSTT-ES] {msg_virt}", flush=True)
                if self.hud:
                    self.hud.show("🎙️ Pip-Boy Mic", msg_virt, duration_s=5.5)
                return

            if self.hud:
                self.hud.update_mic_indicator("transcribing", "🎙️ Transcribiendo tu voz...")
                self.hud.show("🎙️ Pip-Boy Mic", "[Transcribiendo tu voz...]", duration_s=4.0)
            text, dt_ms = self.stt_engine.transcribe_pcm16(pcm_bytes)
            if text:
                print(
                    f"[LocalSTT-ES | {dt_ms:.0f} ms] Voz reconocida: \"{text}\"",
                    flush=True,
                )
                p_name = personas.player_name()
                if self.hud:
                    self.hud.add_chat_message("player", f"{p_name} (🎙️ Voz)", text)
                    self.hud.show(f"{p_name} (🎙️ Voz)", f"«{text}»", duration_s=5.0)
                if self.on_transcribed:
                    self.on_transcribed(text)
            else:
                if self.hud:
                    if self._stream.is_virtual_mic:
                        self.hud.show(
                            "🎙️ Pip-Boy Mic",
                            f"[Sin voz en «{self._stream.device_name}» — Enciende/conecta tu micrófono físico]",
                            duration_s=4.5,
                        )
                    elif peak_val < 0.0012:
                        self.hud.show(
                            "🎙️ Pip-Boy Mic",
                            f"[Señal a 0.000 en «{self._stream.device_name}» — Revisa si el botón Mute del micrófono está activado]",
                            duration_s=4.5,
                        )
                    else:
                        self.hud.show("🎙️ Pip-Boy Mic", "[No se detectó frase clara — Mantén pulsado mientras hablas]", duration_s=2.8)
        finally:
            self._transcribing = False
            self._update_hud_idle()

    def _loop(self) -> None:
        mic_ok = self._stream.open()
        if mic_ok:
            virt_note = " [AVISO: Micrófono virtual de Windows; enciende tu micrófono físico]" if self._stream.is_virtual_mic else ""
            print(
                f"[LocalSTT-ES] Micrófono conectado ({self._stream.device_name}, 16 kHz){virt_note}. "
                f"Modo activo: {self.mode.upper()} (Mantén pulsado [{self.ptt_label}] mientras juegas para hablar con Lucy).",
                flush=True,
            )
        else:
            print("[LocalSTT-ES] Aviso: No se detectó ningún micrófono activo en Windows.", flush=True)

        self._update_hud_idle()
        last_ui_tick = 0.0
        last_rms = 0.0
        last_cfg_poll = 0.0
        last_mic_probe = 0.0

        while True:
            time.sleep(0.028)
            now = time.monotonic()
            if (now - last_cfg_poll) >= 0.6:
                last_cfg_poll = now
                self.reload_bindings()

            if self._transcribing:
                continue

            if self.mode == "off":
                self._check_xbox_mode_shortcut()
                if self._stream._open:
                    self._stream.close()
                time.sleep(0.12)
                continue

            if not self._stream._open:
                self._stream.open()
            elif (not self._recording) and self._stream.is_virtual_mic and (now - last_mic_probe) >= 2.5:
                last_mic_probe = now
                self._stream.maybe_upgrade_to_physical_mic()

            chunks = self._stream.read_ready_chunks() if self._stream._open else []
            if chunks:
                last_rms = max((_pcm16_rms(c) for c in chunks), default=0.0)
            latest_rms = last_rms

            # Modo 1: Pulsar para Hablar (Push-to-Talk) — comprobado en cada ciclo de 28 ms
            if self.mode == "ptt":
                ptt_down = self._is_ptt_pressed()
                if ptt_down and not self._recording:
                    self._stream.maybe_upgrade_to_physical_mic()
                    if self.voice is not None and hasattr(self.voice, "interrupt"):
                        self.voice.interrupt(cooldown_s=0.1)
                    try:
                        import lip_sync
                        lip_sync.pulse_orient_to_player()
                    except Exception:
                        pass
                    self._recording = True
                    self._record_started_at = now
                    self._active_chunks = list(self._preroll)
                    if chunks:
                        self._active_chunks.extend(chunks)
                    _pipboy_beep(880, 30)
                    if self.hud:
                        bar = _level_bar(latest_rms)
                        self.hud.update_mic_indicator("recording", f"🔴 ESCUCHANDO {bar} (Suelta [{self.ptt_label}])")
                        self.hud.show("🎙️ Pip-Boy Mic", f"Escuchando tu voz... {bar} (Suelta [{self.ptt_label}] al terminar)", duration_s=10.0)
                elif ptt_down and self._recording:
                    if chunks:
                        self._active_chunks.extend(chunks)
                    if (now - last_ui_tick) >= 0.09 and self.hud:
                        last_ui_tick = now
                        bar = _level_bar(latest_rms)
                        dur_s = now - self._record_started_at
                        self.hud.update_mic_indicator("recording", f"🔴 ESCUCHANDO {bar} ({dur_s:.1f}s)")
                elif not ptt_down and self._recording:
                    time.sleep(self.ptt_postroll_ms / 1000.0)
                    if self._stream._open:
                        self._active_chunks.extend(self._stream.read_ready_chunks())
                    self._recording = False
                    _pipboy_beep(660, 30)
                    dur_s = time.monotonic() - self._record_started_at
                    pcm_all = b"".join(self._active_chunks)
                    self._active_chunks.clear()
                    if dur_s >= 0.25 and (len(pcm_all) >= int(SAMPLE_RATE * 2 * 0.18) or self._stream.is_virtual_mic or not self._stream._open):
                        threading.Thread(target=self._dispatch_transcription, args=(pcm_all,), daemon=True).start()
                    else:
                        self._update_hud_idle()
                else:
                    for c in chunks:
                        self._preroll.append(c)

            # Modo 2: Manos Libres con Detección de Actividad de Voz (VAD) + Bloqueo de Eco TTS y Pausa en Alt-Tab
            elif self.mode == "vad":
                self._check_xbox_mode_shortcut()
                if _is_fallout_process_running():
                    is_fo4_fg, is_bridge_fg = _get_foreground_context()
                    if not (is_fo4_fg or is_bridge_fg):
                        self._recording = False
                        self._active_chunks.clear()
                        self._preroll.clear()
                        self._vad_speech_chunks = 0
                        if not self._vad_alt_tab_paused:
                            self._vad_alt_tab_paused = True
                            if self.hud:
                                self.hud.update_mic_indicator("off", "🎙️ VAD en Pausa (Alt-Tab)")
                        continue
                    elif self._vad_alt_tab_paused:
                        self._vad_alt_tab_paused = False
                        self._update_hud_idle()
                elif self._vad_alt_tab_paused:
                    self._vad_alt_tab_paused = False
                    self._update_hud_idle()

                last_ui_tick = self._step_vad(chunks, now, last_ui_tick)

    def _step_vad(self, chunks: list[bytes], now: float, last_ui_tick: float = 0.0) -> float:
        """Procesa un ciclo VAD con piso de ruido adaptativo, RMS+pico sin DC y bloqueo anti-eco TTS."""
        if not chunks and not self._recording:
            return last_ui_tick
        if self.voice is not None and hasattr(self.voice, "is_speaking") and self.voice.is_speaking():
            self._recording = False
            self._active_chunks.clear()
            self._preroll.clear()
            self._vad_speech_chunks = 0
            return last_ui_tick

        chunk_rms = max((_pcm16_rms(c) for c in chunks), default=0.0) if chunks else 0.0
        chunk_peak = max((_pcm16_peak(c) for c in chunks), default=0.0) if chunks else 0.0

        eff_thresh = max(self.vad_threshold, self._vad_noise_floor * 2.2)
        if chunks and (not self._recording) and (chunk_rms < eff_thresh * 0.85):
            self._vad_noise_floor = min(
                self.vad_threshold * 1.5,
                max(0.0005, (0.94 * self._vad_noise_floor) + (0.06 * chunk_rms)),
            )
            eff_thresh = max(self.vad_threshold, self._vad_noise_floor * 2.2)

        is_speech = bool(chunks) and (
            (chunk_rms >= eff_thresh)
            or (chunk_peak >= (eff_thresh * 2.4) and chunk_rms >= (eff_thresh * 0.65))
        )

        if not self._recording:
            for c in chunks:
                self._preroll.append(c)
            if is_speech:
                self._vad_speech_chunks += len(chunks)
                if self._vad_speech_chunks >= 2:
                    try:
                        import lip_sync
                        lip_sync.pulse_orient_to_player()
                    except Exception:
                        pass
                    self._recording = True
                    self._record_started_at = now
                    self._last_voice_chunk_at = now
                    self._active_chunks = list(self._preroll)
                    if self.hud:
                        bar = _level_bar(chunk_rms)
                        self.hud.update_mic_indicator("recording", f"🔴 VOZ DETECTADA {bar}")
            else:
                self._vad_speech_chunks = max(0, self._vad_speech_chunks - 1)
            return last_ui_tick

        if chunks:
            self._active_chunks.extend(chunks)
        if is_speech:
            self._last_voice_chunk_at = now
        if chunks and (now - last_ui_tick) >= 0.10 and self.hud:
            last_ui_tick = now
            bar = _level_bar(chunk_rms)
            self.hud.update_mic_indicator("recording", f"🔴 ESCUCHANDO {bar}")

        silence_s = now - self._last_voice_chunk_at
        total_s = now - self._record_started_at
        if silence_s >= (self.vad_silence_ms / 1000.0) or total_s >= 14.0:
            self._recording = False
            self._vad_speech_chunks = 0
            pcm_all = b"".join(self._active_chunks)
            self._active_chunks.clear()
            if total_s >= 0.40:
                threading.Thread(target=self._dispatch_transcription, args=(pcm_all,), daemon=True).start()
            else:
                self._update_hud_idle()
        return last_ui_tick
