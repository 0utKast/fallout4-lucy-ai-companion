"""Dynamic Real-Time True .FUZ Audio & Lip-Sync Stager for Lucy MacLean (Fallout 4 / Fallout 4 VR).

Three-Tier Phoneme & Waveform Lip-Sync + True In-Game 3D .FUZ Audio Architecture (Zero F4SE Required):
  - True In-Game 3D `.fuz` Mode (`prefer_true_fuz=True` when `xWMAEncode.exe` is available and Fallout 4 is in-game):
    Compresses the synthesized 24kHz PCM WAV into an `XWMA` stream via `xWMAEncode.exe /b 48000` (~40ms) and
    bundles it with a phoneme `.lip` (from `FaceFXWrapper.exe` / `LipGenerator.exe` or our pure-Python 30fps
    waveform viseme generator) into a genuine Fallout 4 `.fuz` triggered directly on Lucy's 3D actor via
    `akComp.Say()` — providing native 3D positional audio, hardware-locked lip-sync, and natural head-tracking.
  - Tier 1A (Creation Kit / FaceFX Binary): If Fallout 4's official `Tools/LipGen/LipGenerator/LipGenerator.exe`
    or `FaceFXWrapper.exe` + `FonixData.cdf` is present on disk, generates a real phoneme `.lip` from the
    16kHz PCM WAV and spoken text.
  - Tier 1B (Pure-Python Waveform-Synchronized `.lip` v1 Generator — Default when no external FaceFX tool is installed):
    Extracts the 30fps RMS syllable amplitude envelope directly from the spoken TTS `wav_bytes`,
    modulates real Bethesda FaceFX viseme frames (`channels 0..15` + brow emphasis `43..44`) by the exact
    syllable energy and phoneme profile of `spoken_text`, and RLE-encodes a native Fallout 4 `.lip` v1 binary.
  - Immediate Disarm on Speech End (`stop_lipsync()`): Overwrites ALL 5 loose voice slots (`000008F0_1.fuz`..
    `000008F4_1.fuz`) with an ultra-short `0.046s` (46ms) 0-viseme `lip_silent.fuz` (with background lock-retry)
    so Lucy never re-triggers stale dialogue or head-tracking after speech ends.
"""

from __future__ import annotations

import ctypes
import io
import math
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import tempfile
import threading
import time
import wave

try:
    import numpy as np
except ImportError:
    np = None

HERE = Path(__file__).resolve().parent
_TPL_DIR = HERE / "lip_fuz"
_ESP_NAME = "LucyCompanionFO4.esp"
_VTYPE_NAME = "NPCFTinaDeLuca"

_STAGE_LOCK = threading.Lock()
_SPEECH_SEQ: int = 0
_VOICE_DIRS_CACHE: list[Path] | None = None
_FX_DIRS_CACHE: list[Path] | None = None
_FACEFX_PATH_CACHE: tuple[Path | None, Path | None, str] | None = None
_FACEFX_GAME_ARG_CACHE: str | None = None
_XWMA_EXE_CACHE: Path | None = None
_XWMA_CHECKED: bool = False
_BASE_FRAMES_CACHE: list[list[float]] | None = None
_XWM6_CHUNKS_CACHE: tuple[bytes, bytes, bytes] | None = None

_ALL_SLOTS = (
    "000008F0_1.fuz",
    "000008F1_1.fuz",
    "000008F2_1.fuz",
    "000008F3_1.fuz",
    "000008F4_1.fuz",
)
_ACTIVE_SLOTS = (
    "000008F0_1.fuz",
    "000008F1_1.fuz",
    "000008F2_1.fuz",
    "000008F3_1.fuz",
)

_BUCKETS = [
    (1.45, "lip_01s.fuz"),
    (2.45, "lip_02s.fuz"),
    (3.55, "lip_03s.fuz"),
    (4.65, "lip_04s.fuz"),
    (5.85, "lip_05s.fuz"),
    (999.0, "lip_06s.fuz"),
]


def _make_silent_trigger_wav() -> bytes:
    """Returns a tiny 10ms 16kHz 16-bit mono silent PCM WAV for SNDR_Lucy_AILipTrigger / command signals."""
    sr = 16000
    n_samples = 160  # 10ms
    pcm = b"\x00\x00" * n_samples
    byte_rate = sr * 2
    hdr = struct.pack(
        "<4sI4s4sIHHIIHH4sI",
        b"RIFF",
        36 + len(pcm),
        b"WAVE",
        b"fmt ",
        16,
        1,
        1,
        sr,
        byte_rate,
        2,
        16,
        b"data",
        len(pcm),
    )
    return hdr + pcm


_SILENT_TRIG_WAV = _make_silent_trigger_wav()


def clean_text_for_facefx(text_string: str) -> str:
    """Strips action/emote tags (`*sigh*`, `[Smiles]`) while keeping standard dialogue punctuation for FaceFX."""
    clean = re.sub(r"\*[^*]+\*", "", text_string or "")
    clean = re.sub(r"\[([^\]]+)\]", "", clean)
    clean = re.sub(r"[^\w\s.,!?'\"-]", " ", clean)
    clean = re.sub(r"\s+", " ", clean).strip()
    return clean or "Keep your eyes open out here."


def _decomp_lip(lip: bytes) -> bytes:
    """Decompresses a Fallout 4 `.lip` v1 zero-RLE buffer into `24 + n_frames * 240` bytes."""
    out = bytearray(lip[:12])
    i = 12
    n = len(lip)
    while i < n:
        b = lip[i]
        if b == 0:
            if i + 2 >= n:
                break
            cnt = struct.unpack_from("<H", lip, i + 1)[0]
            out.extend(b"\x00" * cnt)
            i += 3
        else:
            out.append(b)
            i += 1
    return bytes(out)


def _comp_lip(raw: bytes) -> bytes:
    """Compresses an uncompressed `24 + n_frames * 240` byte buffer into Fallout 4 `.lip` v1 zero-RLE."""
    out = bytearray(raw[:12])
    i = 12
    n = len(raw)
    while i < n:
        b = raw[i]
        if b == 0:
            j = i + 1
            while j < n and raw[j] == 0 and (j - i) < 0xFFFF:
                j += 1
            out.append(0)
            out.extend(struct.pack("<H", j - i))
            i = j
        else:
            out.append(b)
            i += 1
    return bytes(out)


def _get_xwm6_chunks() -> tuple[bytes, bytes, bytes] | None:
    """Loads the 18-packet (`6.69s`) XWMA chunks (`fmt `, `dpds`, `data`) from `lip_06s.fuz`."""
    global _XWM6_CHUNKS_CACHE
    if _XWM6_CHUNKS_CACHE is not None:
        return _XWM6_CHUNKS_CACHE
    p6 = _TPL_DIR / "lip_06s.fuz"
    if not p6.exists():
        return None
    b = p6.read_bytes()
    if len(b) < 24 or b[:4] != b"FUZE":
        return None
    lsz = struct.unpack_from("<I", b, 8)[0]
    xwm = b[12 + lsz :]
    pos = 12
    chunks: dict[bytes, bytes] = {}
    while pos + 8 <= len(xwm):
        cid = xwm[pos : pos + 4]
        csz = struct.unpack_from("<I", xwm, pos + 4)[0]
        chunks[cid] = xwm[pos + 8 : pos + 8 + csz]
        pos += 8 + csz + (csz % 2)
    if b"fmt " not in chunks or b"dpds" not in chunks or b"data" not in chunks:
        return None
    _XWM6_CHUNKS_CACHE = (chunks[b"fmt "], chunks[b"dpds"], chunks[b"data"])
    return _XWM6_CHUNKS_CACHE


def _build_silent_xwm_for_duration(dur_s: float) -> bytes | None:
    """Builds a valid silent XWMA audio stream (`0.372s` packet resolution) up to 18+ seconds matching `dur_s`."""
    chunks = _get_xwm6_chunks()
    if not chunks:
        return None
    fmt_data, dpds_all, audio_all = chunks
    base_pkts = min(len(dpds_all) // 4, len(audio_all) // 2230)
    if base_pkts < 2:
        return None
    n_pkts = max(1, min(48, int(math.ceil(max(0.30, dur_s) / 0.3715))))
    first_pkt = audio_all[:2230]
    repeat_pkt = audio_all[2230:4460]
    dpds_vals = [28672 + i * 32768 for i in range(n_pkts)]
    dpds = struct.pack(f"<{n_pkts}I", *dpds_vals)
    data = first_pkt + repeat_pkt * (n_pkts - 1)
    body = (
        b"XWMA"
        + b"fmt "
        + struct.pack("<I", len(fmt_data))
        + fmt_data
        + b"dpds"
        + struct.pack("<I", len(dpds))
        + dpds
        + b"data"
        + struct.pack("<I", len(data))
        + data
    )
    return b"RIFF" + struct.pack("<I", len(body)) + body


def _get_base_viseme_frames() -> list[list[float]]:
    """Loads real 60-channel FaceFX viseme frames from `lip_06s.fuz` for waveform modulation."""
    global _BASE_FRAMES_CACHE
    if _BASE_FRAMES_CACHE is not None:
        return _BASE_FRAMES_CACHE
    frames: list[list[float]] = []
    p6 = _TPL_DIR / "lip_06s.fuz"
    if p6.exists():
        try:
            b = p6.read_bytes()
            lsz = struct.unpack_from("<I", b, 8)[0]
            dec = _decomp_lip(b[12 : 12 + lsz])
            nf = struct.unpack_from("<I", dec, 12)[0]
            for f in range(nf):
                vals = list(struct.unpack_from("<60f", dec, 24 + f * 240))
                if sum(vals[:16]) > 0.25:
                    frames.append(vals)
        except Exception:
            pass
    _BASE_FRAMES_CACHE = frames
    return frames


def _build_zero_lip_fuz() -> bytes | None:
    """Returns the ultra-short `0.046s` (46ms) `lip_silent.fuz` with all 60 viseme channels set to `0.0`."""
    sil_path = _TPL_DIR / "lip_silent.fuz"
    if sil_path.exists():
        try:
            return sil_path.read_bytes()
        except Exception:
            pass
    n_sil = 2
    raw_sil = struct.pack("<IIIIii", 1, 28 + n_sil * 240, 13, n_sil, -8, 43) + (b"\x00" * (n_sil * 240))
    lip_sil = _comp_lip(raw_sil)
    xwm_sil = _build_silent_xwm_for_duration(0.05)
    if not xwm_sil:
        return None
    return b"FUZE" + struct.pack("<II", 1, len(lip_sil)) + lip_sil + xwm_sil


def _find_fo4_root() -> Path | None:
    env_data = os.environ.get("FO4_DATA_DIR", "").strip()
    if env_data:
        p = Path(env_data)
        if p.name.lower() == "data" and p.parent.exists():
            return p.parent
        if (p / "Data").exists():
            return p

    for parent in [HERE] + list(HERE.parents):
        if (parent / "Fallout4.exe").exists() or (parent / "Fallout4VR.exe").exists():
            return parent
        if parent.name.lower() == "data" and (
            (parent.parent / "Fallout4.exe").exists() or (parent.parent / "Fallout4VR.exe").exists()
        ):
            return parent.parent

    if os.name == "nt":
        try:
            user32 = ctypes.windll.user32
            kernel32 = ctypes.windll.kernel32
            hwnd = user32.FindWindowW("Fallout4", None)
            if hwnd:
                pid = ctypes.c_ulong(0)
                user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                if pid.value:
                    hproc = kernel32.OpenProcess(0x1000, False, pid.value)
                    if hproc:
                        try:
                            buf = ctypes.create_unicode_buffer(1024)
                            sz = ctypes.c_ulong(1024)
                            if kernel32.QueryFullProcessImageNameW(hproc, 0, buf, ctypes.byref(sz)):
                                exe_path = Path(buf.value)
                                if (exe_path.parent / "Data").exists():
                                    return exe_path.parent
                        finally:
                            kernel32.CloseHandle(hproc)
        except Exception:
            pass

        try:
            import winreg

            for reg_path in (
                r"SOFTWARE\WOW6432Node\Bethesda Softworks\Fallout4",
                r"SOFTWARE\Bethesda Softworks\Fallout4",
            ):
                try:
                    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, reg_path) as k:
                        inst_path, _ = winreg.QueryValueEx(k, "Installed Path")
                        if inst_path and (Path(inst_path) / "Data").exists():
                            return Path(inst_path)
                except OSError:
                    continue
        except Exception:
            pass

    rel_candidates = (
        r"Program Files (x86)\Steam\steamapps\common\Fallout 4",
        r"Program Files\Steam\steamapps\common\Fallout 4",
        r"SteamLibrary\steamapps\common\Fallout 4",
        r"Games\Steam\steamapps\common\Fallout 4",
        r"GOG Games\Fallout 4 GOTY",
        r"Program Files (x86)\Steam\steamapps\common\Fallout 4 VR",
        r"SteamLibrary\steamapps\common\Fallout 4 VR",
    )
    for drive in ("C", "D", "E", "F", "G", "H"):
        for rel in rel_candidates:
            c = Path(f"{drive}:\\{rel}")
            if c.exists() and (c / "Data").exists():
                return c
    return None


def _find_xwma_encoder() -> Path | None:
    """Locates `xWMAEncode.exe` (from Fallout 4 `Tools/Audio/`, `plugins/lip_fuz/`, `bridge/lip_fuz/`, or PATH)."""
    global _XWMA_EXE_CACHE, _XWMA_CHECKED
    if _XWMA_CHECKED:
        return _XWMA_EXE_CACHE

    _XWMA_CHECKED = True
    env_exe = os.environ.get("FO4_XWMA_EXE", "").strip()
    if env_exe and Path(env_exe).is_file():
        _XWMA_EXE_CACHE = Path(env_exe)
        return _XWMA_EXE_CACHE

    candidates: list[Path] = [
        _TPL_DIR / "xWMAEncode.exe",
        HERE / "plugins" / "lip_fuz" / "xWMAEncode.exe",
        HERE.parent / "plugins" / "lip_fuz" / "xWMAEncode.exe",
        HERE / "xWMAEncode.exe",
        Path(r"D:\Lucy AI\plugins\lip_fuz\xWMAEncode.exe"),
        Path(r"D:\Piper AI\plugins\lip_fuz\xWMAEncode.exe"),
        Path(r"D:\Piper_Fuz\plugins\lip_fuz\xWMAEncode.exe"),
    ]
    fo4_root = _find_fo4_root()
    if fo4_root:
        candidates.extend(
            [
                fo4_root / "Tools" / "Audio" / "xwmaencode.exe",
                fo4_root / "Tools" / "LipGen" / "xwmaencode.exe",
                fo4_root / "xwmaencode.exe",
            ]
        )
    for drive in ("C", "D", "E", "F", "G"):
        candidates.append(Path(f"{drive}:\\Program Files (x86)\\Steam\\steamapps\\common\\Fallout 4\\Tools\\Audio\\xwmaencode.exe"))
        candidates.append(Path(f"{drive}:\\SteamLibrary\\steamapps\\common\\Fallout 4\\Tools\\Audio\\xwmaencode.exe"))

    for cand in candidates:
        try:
            if cand.is_file():
                _XWMA_EXE_CACHE = cand
                return _XWMA_EXE_CACHE
        except OSError:
            continue

    which_exe = shutil.which("xWMAEncode.exe") or shutil.which("xwmaencode")
    if which_exe:
        _XWMA_EXE_CACHE = Path(which_exe)
        return _XWMA_EXE_CACHE

    return None


def _encode_wav_to_xwm(wav_bytes: bytes) -> bytes | None:
    """Compresses a PCM WAV buffer into a Fallout 4 `.xwm` (`XWMA`) stream using `xWMAEncode.exe /b 48000`."""
    xwma_exe = _find_xwma_encoder()
    if not xwma_exe or not wav_bytes:
        return None
    try:
        with tempfile.TemporaryDirectory(prefix="lucy_xwm_") as tmpdir:
            tmp = Path(tmpdir)
            wav_in = tmp / "in.wav"
            xwm_out = tmp / "out.xwm"
            wav_in.write_bytes(wav_bytes)
            creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
            subprocess.run(
                [str(xwma_exe), "/b", "48000", str(wav_in), str(xwm_out)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=15.0,
                creationflags=creationflags,
            )
            if xwm_out.is_file() and xwm_out.stat().st_size > 64:
                return xwm_out.read_bytes()
    except Exception:
        pass
    return None


def _discover_mod_sound_roots() -> list[Path]:
    """Finds all Data/ or MO2 mod/overwrite root directories where Sound/Voice and Sound/FX are mounted."""
    roots: list[Path] = []
    fo4_root = _find_fo4_root()
    if fo4_root and (fo4_root / "Data").exists():
        roots.append(fo4_root / "Data")

    for cand_root in (HERE.parent.parent, HERE.parent.parent / "Data", HERE.parent):
        if cand_root.exists() and (
            (cand_root / _ESP_NAME).exists()
            or (cand_root / "Sound").exists()
            or cand_root.name.lower() == "data"
        ):
            if cand_root not in roots:
                roots.append(cand_root)

    mo2_instances: list[Path] = []
    for env_key in ("LOCALAPPDATA", "APPDATA"):
        val = os.environ.get(env_key)
        if val:
            mo2_instances.append(Path(val) / "ModOrganizer" / "Fallout 4")
            mo2_instances.append(Path(val) / "ModOrganizer" / "Fallout4")
    for par in HERE.parents:
        if (par / "ModOrganizer.exe").exists() or (par / "mods").is_dir():
            mo2_instances.append(par)

    for inst in mo2_instances:
        mods_dir = inst / "mods"
        if mods_dir.is_dir():
            try:
                for mdir in mods_dir.iterdir():
                    if mdir.is_dir() and ((mdir / _ESP_NAME).exists() or (mdir / "Sound" / "Voice" / _ESP_NAME).exists()):
                        if mdir not in roots:
                            roots.append(mdir)
            except OSError:
                pass
        ovw_dir = inst / "overwrite"
        if ovw_dir.is_dir() and ovw_dir not in roots:
            roots.append(ovw_dir)

    return roots


def _find_all_voice_dirs() -> list[Path]:
    global _VOICE_DIRS_CACHE
    if _VOICE_DIRS_CACHE is not None:
        return _VOICE_DIRS_CACHE

    dirs: list[Path] = []
    env_dir = os.environ.get("LUCY_FO4_VOICE_DIR", "").strip()
    if env_dir:
        dirs.append(Path(env_dir))

    for r in _discover_mod_sound_roots():
        d = r / "Sound" / "Voice" / _ESP_NAME / _VTYPE_NAME
        if d not in dirs:
            dirs.append(d)

    _VOICE_DIRS_CACHE = dirs
    return dirs


def _find_all_fx_trigger_dirs() -> list[Path]:
    global _FX_DIRS_CACHE
    if _FX_DIRS_CACHE is not None:
        return _FX_DIRS_CACHE

    dirs: list[Path] = []
    for r in _discover_mod_sound_roots():
        d = r / "Sound" / "FX" / "LucyCompanionFO4"
        if d not in dirs:
            dirs.append(d)

    _FX_DIRS_CACHE = dirs
    return dirs


def _find_facefx_tools() -> tuple[Path | None, Path | None, str]:
    """Locates either Fallout 4's official `LipGenerator.exe` or `FaceFXWrapper.exe` + `FonixData.cdf`."""
    global _FACEFX_PATH_CACHE
    if _FACEFX_PATH_CACHE is not None:
        return _FACEFX_PATH_CACHE

    env_exe = os.environ.get("FO4_FACEFX_EXE", "").strip()
    env_cdf = os.environ.get("FO4_FONIX_CDF", "").strip()
    if env_exe and Path(env_exe).exists():
        exe_p = Path(env_exe)
        cdf_p = Path(env_cdf) if (env_cdf and Path(env_cdf).exists()) else (exe_p.parent / "FonixData.cdf")
        mode = "lipgen" if "lipgenerator" in exe_p.name.lower() else "facefxwrapper"
        _FACEFX_PATH_CACHE = (exe_p, cdf_p, mode)
        return _FACEFX_PATH_CACHE

    root = _find_fo4_root()
    search_roots: list[Path] = []
    if root:
        search_roots.append(root)
    search_roots.extend(
        [
            HERE,
            _TPL_DIR,
            HERE / "plugins" / "lip_fuz",
            HERE.parent / "plugins" / "lip_fuz",
            Path(r"D:\Lucy AI\plugins\lip_fuz"),
            Path(r"D:\Piper AI\plugins\lip_fuz"),
            Path(r"D:\Piper_Fuz\plugins\lip_fuz"),
        ]
    )

    for base in search_roots:
        if not base.exists():
            continue
        # 1. Check official Fallout 4 Creation Kit LipGenerator.exe first
        for lg_rel in (
            "Tools/LipGen/LipGenerator/LipGenerator.exe",
            "LipGenerator/LipGenerator.exe",
            "LipGenerator.exe",
        ):
            cand = base / lg_rel
            if cand.exists():
                cdf = cand.parent / "FonixData.cdf"
                if cdf.exists():
                    _FACEFX_PATH_CACHE = (cand, cdf, "lipgen")
                    return _FACEFX_PATH_CACHE

        # 2. Check FaceFXWrapper.exe
        for exe_rel in (
            "Tools/LipGen/FaceFXWrapper.exe",
            "Tools/Audio/FaceFXWrapper.exe",
            "plugins/lip_fuz/FaceFXWrapper.exe",
            "lip_fuz/FaceFXWrapper.exe",
            "FaceFXWrapper.exe",
            "LipGen/FaceFXWrapper.exe",
        ):
            cand = base / exe_rel
            if cand.exists():
                for cdf_rel in (
                    cand.parent / "FonixData.cdf",
                    cand.parent / "LipGenerator" / "FonixData.cdf",
                    base / "Data" / "Sound" / "Voice" / "Processing" / "FonixData.cdf",
                    base / "Tools" / "LipGen" / "FonixData.cdf",
                    base / "Tools" / "LipGen" / "LipGenerator" / "FonixData.cdf",
                ):
                    if cdf_rel.exists():
                        _FACEFX_PATH_CACHE = (cand, cdf_rel, "facefxwrapper")
                        return _FACEFX_PATH_CACHE

    _FACEFX_PATH_CACHE = (None, None, "")
    return _FACEFX_PATH_CACHE


def _generate_waveform_fuz_bytes(
    wav_bytes: bytes,
    spoken_text: str,
    dur_s: float,
    prefer_true_fuz: bool = False,
) -> tuple[bytes | None, bool]:
    """Pure-Python Fallout 4 `.lip` v1 + `.fuz` generator driven by the 30fps RMS envelope of `wav_bytes`.

    If `prefer_true_fuz=True` and `xWMAEncode.exe` is available, embeds the actual spoken `XWMA` audio stream
    so Fallout 4 plays both 3D voice audio and lip-sync natively from the `.fuz` file.
    """
    try:
        with wave.open(io.BytesIO(wav_bytes), "rb") as wf:
            nch = wf.getnchannels()
            sw = wf.getsampwidth()
            sr = wf.getframerate()
            nframes = wf.getnframes()
            raw_pcm = wf.readframes(nframes)
        if sr <= 0 or nframes <= 0 or sw != 2:
            return None, False

        xwm_holder: list[bytes | None] = [None]
        xwm_thread: threading.Thread | None = None
        if prefer_true_fuz and _find_xwma_encoder() is not None:
            def _run_xwm() -> None:
                xwm_holder[0] = _encode_wav_to_xwm(wav_bytes)

            xwm_thread = threading.Thread(target=_run_xwm, daemon=True)
            xwm_thread.start()

        if np is not None:
            arr = np.frombuffer(raw_pcm[: (len(raw_pcm) // 2) * 2], dtype="<i2")
            if nch > 1:
                arr = arr[::nch]
            n_samples = int(arr.size)
            real_dur = n_samples / float(sr)
            dur_s = max(0.35, real_dur)
            n_audio_frames = max(8, int(round(real_dur * 30.0)))
            samples_per_frame = max(1, int(sr / 30.0))
            f_arr = arr.astype(np.float64)
            usable = min(n_samples, n_audio_frames * samples_per_frame)
            full_frames = usable // samples_per_frame
            rms_list: list[float] = []
            if full_frames > 0:
                blocks = f_arr[: full_frames * samples_per_frame].reshape(full_frames, samples_per_frame)
                rms_list.extend(np.sqrt(np.mean(blocks * blocks, axis=1)).tolist())
            for f in range(full_frames, n_audio_frames):
                s0 = f * samples_per_frame
                s1 = min(n_samples, s0 + samples_per_frame)
                if s1 <= s0:
                    rms_list.append(0.0)
                else:
                    seg = f_arr[s0:s1]
                    rms_list.append(float(np.sqrt(np.mean(seg * seg))))
        else:
            total_shorts = len(raw_pcm) // 2
            samples = struct.unpack(f"<{total_shorts}h", raw_pcm[: total_shorts * 2])
            if nch > 1:
                samples = samples[::nch]
            real_dur = len(samples) / float(sr)
            dur_s = max(0.35, real_dur)
            n_audio_frames = max(8, int(round(real_dur * 30.0)))
            samples_per_frame = max(1, int(sr / 30.0))

            # Compute 30fps RMS energy per frame
            rms_list = []
            for f in range(n_audio_frames):
                s0 = f * samples_per_frame
                s1 = min(len(samples), s0 + samples_per_frame)
                if s1 <= s0:
                    rms_list.append(0.0)
                    continue
                chunk = samples[s0:s1]
                mean_sq = sum(x * x for x in chunk) / float(len(chunk))
                rms_list.append(math.sqrt(mean_sq))

        peak_rms = max(rms_list) if rms_list else 1.0
        if peak_rms < 50.0:
            peak_rms = 1.0

        # Normalize envelope to 0.0..1.0 with noise gate at 0.06 so pauses close the mouth completely
        env: list[float] = []
        for r in rms_list:
            norm = r / (peak_rms * 0.78)
            if norm < 0.07:
                env.append(0.0)
            else:
                env.append(min(1.15, norm))

        # Smooth envelope slightly (3-tap) while preserving crisp closures at the end
        smoothed: list[float] = []
        for idx in range(len(env)):
            prev_v = env[idx - 1] if idx > 0 else 0.0
            cur_v = env[idx]
            next_v = env[idx + 1] if idx + 1 < len(env) else 0.0
            if cur_v == 0.0 and next_v == 0.0:
                smoothed.append(0.0)
            else:
                smoothed.append(0.22 * prev_v + 0.56 * cur_v + 0.22 * next_v)

        if xwm_thread is not None:
            xwm_thread.join(timeout=4.0)
        real_xwm = xwm_holder[0]
        has_embedded_audio = real_xwm is not None

        pre_frames = 0
        cont_frames = 0
        post_frames = 1
        lead_frames = 0 if has_embedded_audio else 2
        n_total_frames = pre_frames + n_audio_frames + cont_frames + post_frames
        base_frames = _get_base_viseme_frames()
        clean_chars = re.sub(r"[^a-zA-Z]", "", spoken_text or "Watch your step out here").lower()
        if not clean_chars:
            clean_chars = "watchyourstepouthere"

        raw_buf = bytearray(24 + n_total_frames * 240)
        struct.pack_into("<IIIIii", raw_buf, 0, 1, 28 + n_total_frames * 240, 13, n_total_frames, -8, 43)

        for f in range(n_total_frames):
            af = f - pre_frames
            if af < 0:
                weight = max(0.35, smoothed[0]) * max(0.0, (af + 3) / 3.0) if smoothed else 0.0
                af_idx = 0
            elif af < n_audio_frames:
                af_idx = min(n_audio_frames - 1, af + lead_frames)
                weight = smoothed[af_idx]
            elif af < n_audio_frames + cont_frames:
                k_cont = af - n_audio_frames
                weight = max(0.0, 0.35 * (1.0 - (k_cont / max(1.0, float(cont_frames)))))
                af_idx = n_audio_frames - 1
            else:
                weight = 0.0
                af_idx = n_audio_frames - 1

            if weight <= 0.02:
                continue

            frame_vals = [0.0] * 60
            if base_frames:
                bf = base_frames[(af_idx * 2) % len(base_frames)]
                base_sum = max(0.35, sum(bf[:16]))
                scale = min(1.35, (weight * 1.15) / min(1.0, base_sum))
                for c in range(16):
                    frame_vals[c] = min(1.0, max(0.0, bf[c] * scale))
                frame_vals[43] = min(0.85, bf[43] * weight)
                frame_vals[44] = min(0.85, bf[44] * weight)
            else:
                ch_char = clean_chars[int((af_idx / max(1, n_audio_frames)) * len(clean_chars)) % len(clean_chars)]
                if ch_char in "ao":
                    frame_vals[0] = min(1.0, 0.85 * weight)
                    frame_vals[1] = min(1.0, 0.45 * weight)
                elif ch_char in "ei":
                    frame_vals[5] = min(1.0, 0.75 * weight)
                    frame_vals[8] = min(1.0, 0.55 * weight)
                elif ch_char in "uwq":
                    frame_vals[12] = min(1.0, 0.85 * weight)
                elif ch_char in "bmp":
                    frame_vals[2] = min(1.0, 0.90 * weight)
                elif ch_char in "fv":
                    frame_vals[7] = min(1.0, 0.80 * weight)
                else:
                    frame_vals[4] = min(1.0, 0.65 * weight)
                    frame_vals[0] = min(1.0, 0.40 * weight)

            struct.pack_into("<60f", raw_buf, 24 + f * 240, *frame_vals)

        lip_bytes = _comp_lip(bytes(raw_buf))
        xwm_payload = real_xwm if has_embedded_audio else _build_silent_xwm_for_duration(max(0.20, dur_s - 0.06))
        if not xwm_payload:
            return None, False
        return b"FUZE" + struct.pack("<II", 1, len(lip_bytes)) + lip_bytes + xwm_payload, has_embedded_audio
    except Exception:
        return None, False


def _generate_true_fuz_bytes(
    wav_bytes: bytes,
    spoken_text: str,
    dur_s: float,
    prefer_true_fuz: bool = False,
) -> tuple[bytes | None, bool]:
    """Generates a phoneme `.fuz` using `LipGenerator.exe` or `FaceFXWrapper.exe` if present on disk.

    If `prefer_true_fuz=True` and `xWMAEncode.exe` is available, bundles the real `.xwm` voice stream into the `.fuz`.
    """
    global _FACEFX_GAME_ARG_CACHE
    exe_path, cdf_path, mode = _find_facefx_tools()
    if not exe_path:
        return None, False

    clean_txt = clean_text_for_facefx(spoken_text)

    try:
        xwm_holder: list[bytes | None] = [None]
        xwm_thread: threading.Thread | None = None
        if prefer_true_fuz and _find_xwma_encoder() is not None:
            def _run_xwm() -> None:
                xwm_holder[0] = _encode_wav_to_xwm(wav_bytes)

            xwm_thread = threading.Thread(target=_run_xwm, daemon=True)
            xwm_thread.start()

        with tempfile.TemporaryDirectory(prefix="lucy_lip_") as tmpdir:
            tmp = Path(tmpdir)
            wav_in = tmp / "in.wav"
            wav_16k = tmp / "in16k.wav"
            wav_rs = tmp / "rs.wav"
            lip_out = tmp / "out.lip"
            wav_in.write_bytes(wav_bytes)

            try:
                with wave.open(str(wav_in), "rb") as rf:
                    nch = rf.getnchannels()
                    fr = rf.getframerate()
                    raw = rf.readframes(rf.getnframes())
                if fr != 16000 or nch != 1:
                    if np is not None:
                        arr = np.frombuffer(raw[: (len(raw) // 2) * 2], dtype="<i2")
                        if nch > 1:
                            arr = arr[::nch]
                        if fr != 16000 and arr.size > 0:
                            ratio = 16000.0 / float(fr)
                            out_len = max(160, int(arr.size * ratio))
                            idx = np.minimum(arr.size - 1, (np.arange(out_len, dtype=np.float64) / ratio).astype(np.int64))
                            arr = arr[idx]
                        raw_16k = arr.astype("<i2").tobytes()
                    else:
                        samples = struct.unpack(f"<{len(raw) // 2}h", raw)
                        if nch > 1:
                            samples = samples[::nch]
                        ratio = 16000.0 / float(fr)
                        out_len = max(160, int(len(samples) * ratio))
                        resampled = [samples[min(len(samples) - 1, int(i / ratio))] for i in range(out_len)]
                        raw_16k = struct.pack(f"<{len(resampled)}h", *resampled)
                    with wave.open(str(wav_16k), "wb") as wf:
                        wf.setnchannels(1)
                        wf.setsampwidth(2)
                        wf.setframerate(16000)
                        wf.writeframes(raw_16k)
                else:
                    wav_16k.write_bytes(wav_bytes)
            except Exception:
                wav_16k.write_bytes(wav_bytes)

            creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
            if mode == "lipgen":
                cmd = [
                    str(exe_path),
                    str(wav_16k),
                    clean_txt[:220],
                    "-Language:USEnglish",
                    "-GestureExaggeration:1.5",
                    f"-OutputFileName:{lip_out}",
                ]
                subprocess.run(
                    cmd,
                    cwd=str(exe_path.parent),
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=3.5,
                    creationflags=creationflags,
                )
            else:
                game_args = (_FACEFX_GAME_ARG_CACHE,) if _FACEFX_GAME_ARG_CACHE else ("Fallout4", "FaceFX")
                for game_arg in game_args:
                    cmd = [
                        str(exe_path),
                        game_arg,
                        "USEnglish",
                        str(cdf_path),
                        str(wav_16k),
                        str(wav_rs),
                        str(lip_out),
                        clean_txt[:220],
                    ]
                    subprocess.run(
                        cmd,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        timeout=3.5,
                        creationflags=creationflags,
                    )
                    if lip_out.exists() and lip_out.stat().st_size >= 32:
                        _FACEFX_GAME_ARG_CACHE = game_arg
                        break

            if not lip_out.exists() or lip_out.stat().st_size < 32:
                return None, False

            lip_bytes = lip_out.read_bytes()
            if xwm_thread is not None:
                xwm_thread.join(timeout=4.0)
            real_xwm = xwm_holder[0]
            has_embedded_audio = real_xwm is not None
            xwm_carrier = real_xwm if has_embedded_audio else _build_silent_xwm_for_duration(max(0.20, dur_s - 0.06))
            if not xwm_carrier:
                tpl_fuz = _pick_template_fuz(dur_s)
                if not tpl_fuz or not tpl_fuz.exists():
                    return None, False
                tpl_bytes = tpl_fuz.read_bytes()
                tpl_lip_sz = struct.unpack_from("<I", tpl_bytes, 8)[0]
                xwm_carrier = tpl_bytes[12 + tpl_lip_sz :]

            return b"FUZE" + struct.pack("<II", 1, len(lip_bytes)) + lip_bytes + xwm_carrier, has_embedded_audio
    except Exception:
        return None, False


def _pick_template_fuz(dur_s: float) -> Path | None:
    dur_s = max(0.4, float(dur_s))
    for max_d, fname in _BUCKETS:
        if dur_s <= max_d:
            cand = _TPL_DIR / fname
            if cand.exists():
                return cand
    fallback = _TPL_DIR / "lip_02s.fuz"
    return fallback if fallback.exists() else None


def build_fuz_payload_with_meta(
    dur_s: float,
    wav_bytes: bytes | None = None,
    spoken_text: str = "",
    prefer_true_fuz: bool = False,
    fast_lip: bool = False,
) -> tuple[bytes | None, bool, dict]:
    """Builds a `.fuz` payload in RAM and returns `(bytes, has_embedded_audio, build_meta)`."""
    t0 = time.perf_counter()
    src_bytes: bytes | None = None
    has_embedded_audio = False
    lip_mode = "none"

    if wav_bytes and not fast_lip:
        src_bytes, has_embedded_audio = _generate_true_fuz_bytes(
            wav_bytes, spoken_text, dur_s, prefer_true_fuz=prefer_true_fuz
        )
        if src_bytes:
            _, _, ffx_mode = _find_facefx_tools()
            lip_mode = ffx_mode or "facefx"
    if not src_bytes and wav_bytes:
        src_bytes, has_embedded_audio = _generate_waveform_fuz_bytes(
            wav_bytes, spoken_text, dur_s, prefer_true_fuz=prefer_true_fuz
        )
        if src_bytes:
            lip_mode = "waveform"
    if not src_bytes:
        src_fuz = _pick_template_fuz(dur_s)
        if not src_fuz or not src_fuz.exists():
            build_ms = int(round((time.perf_counter() - t0) * 1000.0))
            return None, False, {"lip_mode": "none", "build_ms": build_ms, "xwm_ok": False, "fuz_bytes": 0}
        src_bytes = src_fuz.read_bytes()
        has_embedded_audio = False
        lip_mode = "template"

    build_ms = int(round((time.perf_counter() - t0) * 1000.0))
    meta = {
        "lip_mode": lip_mode,
        "build_ms": build_ms,
        "xwm_ok": bool(has_embedded_audio),
        "fuz_bytes": len(src_bytes) if src_bytes else 0,
    }
    return src_bytes, has_embedded_audio, meta


def build_fuz_payload_bytes(
    dur_s: float,
    wav_bytes: bytes | None = None,
    spoken_text: str = "",
    prefer_true_fuz: bool = False,
    fast_lip: bool = False,
) -> tuple[bytes | None, bool]:
    """Builds a `.fuz` payload in RAM (Tier 1A FaceFX -> Tier 1B Waveform -> Tier 2 template) without disk I/O."""
    src_bytes, has_embedded_audio, _ = build_fuz_payload_with_meta(
        dur_s,
        wav_bytes=wav_bytes,
        spoken_text=spoken_text,
        prefer_true_fuz=prefer_true_fuz,
        fast_lip=fast_lip,
    )
    return src_bytes, has_embedded_audio


def stage_lipsync_or_fuz(
    dur_s: float,
    wav_bytes: bytes | None = None,
    spoken_text: str = "",
    prefer_true_fuz: bool = False,
    prebuilt_payload: tuple[bytes | None, bool] | None = None,
) -> tuple[bool, bool]:
    """Stages a duration-exact `.fuz` into all 4 active Lucy loose voice slots (`000008F0_1`..`000008F3_1`).

    Returns `(staged_ok, has_embedded_xwm_audio)`.
    """
    global _SPEECH_SEQ, _ACTIVE_SPEECH_UNTIL
    vdirs = _find_all_voice_dirs()
    if not vdirs:
        return False, False

    with _STAGE_LOCK:
        _SPEECH_SEQ += 1
        _ACTIVE_SPEECH_UNTIL = time.monotonic() + max(0.5, float(dur_s)) + 0.35
        if prebuilt_payload is not None and prebuilt_payload[0]:
            src_bytes, has_embedded_audio = prebuilt_payload
        else:
            src_bytes, has_embedded_audio = build_fuz_payload_bytes(
                dur_s, wav_bytes=wav_bytes, spoken_text=spoken_text, prefer_true_fuz=prefer_true_fuz
            )
        if not src_bytes:
            return False, False

        written = 0
        missed: list[Path] = []
        for vdir in vdirs:
            try:
                vdir.mkdir(parents=True, exist_ok=True)
            except OSError:
                continue
            for slot in _ACTIVE_SLOTS:
                dst = vdir / slot
                try:
                    dst.write_bytes(src_bytes)
                    written += 1
                except OSError:
                    missed.append(dst)
                    continue
        if missed:
            for retry_delay in (0.025, 0.055):
                time.sleep(retry_delay)
                still_missed: list[Path] = []
                for dst in missed:
                    try:
                        dst.write_bytes(src_bytes)
                        written += 1
                    except OSError:
                        still_missed.append(dst)
                missed = still_missed
                if not missed:
                    break
        return written > 0, (written > 0 and has_embedded_audio)


def stage_lipsync_for_duration(
    dur_s: float,
    wav_bytes: bytes | None = None,
    spoken_text: str = "",
) -> bool:
    """Stages a duration-exact `.fuz` into all Lucy loose voice slots."""
    staged_ok, _ = stage_lipsync_or_fuz(dur_s, wav_bytes=wav_bytes, spoken_text=spoken_text, prefer_true_fuz=False)
    return staged_ok


def _write_zero_fuz_to_all_slots(zero_fuz: bytes) -> bool:
    """Writes the 46ms silent `.fuz` to all 5 voice slots (`000008F0_1`..`000008F4_1`). Returns True if all succeeded."""
    all_ok = True
    for vdir in _find_all_voice_dirs():
        try:
            vdir.mkdir(parents=True, exist_ok=True)
        except OSError:
            continue
        for slot in _ALL_SLOTS:
            dst = vdir / slot
            try:
                dst.write_bytes(zero_fuz)
            except OSError:
                all_ok = False
    return all_ok


def disarm_inactive_voice_slots(playing_slot_idx: int) -> None:
    """Disarms all slots except the actively playing `playing_slot_idx` so the engine never repeats a finished line."""
    zero_fuz = _build_zero_lip_fuz()
    if not zero_fuz:
        return
    keep_idx = int(playing_slot_idx) % len(_ACTIVE_SLOTS)
    keep_slot = _ACTIVE_SLOTS[keep_idx]
    with _STAGE_LOCK:
        for vdir in _find_all_voice_dirs():
            if not vdir.is_dir():
                continue
            for slot in _ALL_SLOTS:
                if slot == keep_slot:
                    continue
                try:
                    (vdir / slot).write_bytes(zero_fuz)
                except OSError:
                    continue


def stop_lipsync() -> bool:
    """Disarms all 5 voice slots (`000008F0_1.fuz`..`000008F4_1.fuz`) with the `0.046s` (46ms) 0-viseme `lip_silent.fuz`
    and removes any legacy FX trigger files so Lucy never loops or re-triggers after speech finishes.

    Returns True iff all 5 active `.fuz` slots were synchronously overwritten without a file-in-use lock.
    """
    for fxd in _find_all_fx_trigger_dirs():
        for fn in ("ai_lip_active.wav", "ai_lip_active.xwm"):
            try:
                trig = fxd / fn
                if trig.exists():
                    trig.unlink()
            except Exception:
                pass

    zero_fuz = _build_zero_lip_fuz()
    if not zero_fuz:
        return False

    with _STAGE_LOCK:
        global _ACTIVE_SPEECH_UNTIL
        _ACTIVE_SPEECH_UNTIL = 0.0
        seq_snap = _SPEECH_SEQ
        all_ok = _write_zero_fuz_to_all_slots(zero_fuz)

    if not all_ok:
        def _retry_disarm(expected_seq: int, payload: bytes) -> None:
            for delay_s in (0.08, 0.18, 0.35):
                time.sleep(delay_s)
                with _STAGE_LOCK:
                    if _SPEECH_SEQ != expected_seq:
                        return
                    if _write_zero_fuz_to_all_slots(payload):
                        return

        threading.Thread(target=_retry_disarm, args=(seq_snap, zero_fuz), daemon=True).start()
    return all_ok


_LAST_ORIENT_PULSE_AT: float = 0.0
_ACTIVE_SPEECH_UNTIL: float = 0.0


def _build_orient_lip_fuz(dur_s: float = 0.50) -> bytes | None:
    """Builds a short (~0.50s) 0-viseme silent `.fuz` so `PollAILipSync` sees `IsTalking() == true`
    on its 0.25s tick and rotates Lucy to face the player without moving her lips or making sound."""
    n_sil = max(4, int(round(dur_s * 30.0)))
    raw_sil = struct.pack("<IIIIii", 1, 28 + n_sil * 240, 13, n_sil, -8, 43) + (b"\x00" * (n_sil * 240))
    lip_sil = _comp_lip(raw_sil)
    xwm_sil = _build_silent_xwm_for_duration(dur_s)
    if not xwm_sil:
        return None
    return b"FUZE" + struct.pack("<II", 1, len(lip_sil)) + lip_sil + xwm_sil


def pulse_orient_to_player() -> None:
    """Briefly stages a 0.28s 0-viseme silent `.fuz` (for 0.22s) when the player opens F8 chat
    or presses the PTT microphone key so Lucy immediately turns to face the player out of combat."""
    global _SPEECH_SEQ, _LAST_ORIENT_PULSE_AT
    now_m = time.monotonic()
    if now_m < _ACTIVE_SPEECH_UNTIL or (now_m - _LAST_ORIENT_PULSE_AT) < 1.8:
        return
    vdirs = _find_all_voice_dirs()
    if not vdirs:
        return
    orient_fuz = _build_orient_lip_fuz(0.28)
    zero_fuz = _build_zero_lip_fuz()
    if not orient_fuz or not zero_fuz:
        return

    with _STAGE_LOCK:
        if time.monotonic() < _ACTIVE_SPEECH_UNTIL:
            return
        _LAST_ORIENT_PULSE_AT = now_m
        _SPEECH_SEQ += 1
        seq_snap = _SPEECH_SEQ
        for vdir in vdirs:
            try:
                vdir.mkdir(parents=True, exist_ok=True)
            except OSError:
                continue
            for slot in _ACTIVE_SLOTS:
                try:
                    (vdir / slot).write_bytes(orient_fuz)
                except OSError:
                    continue

    def _disarm_after_pulse(expected_seq: int, payload: bytes) -> None:
        time.sleep(0.22)
        with _STAGE_LOCK:
            if _SPEECH_SEQ != expected_seq:
                return
            all_ok = _write_zero_fuz_to_all_slots(payload)
        if not all_ok:
            for delay_s in (0.08, 0.18):
                time.sleep(delay_s)
                with _STAGE_LOCK:
                    if _SPEECH_SEQ != expected_seq:
                        return
                    if _write_zero_fuz_to_all_slots(payload):
                        return

    threading.Thread(target=_disarm_after_pulse, args=(seq_snap, zero_fuz), daemon=True).start()


def wav_duration_seconds(wav_bytes: bytes) -> float:
    """Computes playback duration in seconds of a RIFF WAV buffer."""
    if not wav_bytes or len(wav_bytes) <= 44:
        return 0.0
    try:
        with wave.open(io.BytesIO(wav_bytes), "rb") as wf:
            fr = wf.getframerate()
            nf = wf.getnframes()
            if fr > 0 and nf > 0:
                return max(0.2, nf / float(fr))
    except Exception:
        pass
    try:
        if wav_bytes[:4] == b"RIFF" and wav_bytes[8:12] == b"WAVE":
            byte_rate = struct.unpack_from("<I", wav_bytes, 28)[0]
            if byte_rate > 0:
                return max(0.2, (len(wav_bytes) - 44) / float(byte_rate))
    except Exception:
        pass
    return max(0.2, (len(wav_bytes) - 44) / 48000.0)


def _discover_papyrus_bridge_logs() -> list[Path]:
    """Discovers Fallout 4 / Fallout 4 VR / MO2 Overwrite Papyrus user log files for LucyCompanionBridge."""
    roots = [
        Path.home() / "Documents" / "My Games",
        Path.home() / "OneDrive" / "Documents" / "My Games",
    ]
    mo2_dirs: list[Path] = []
    try:
        from setup_fo4_ini import discover_mo2_instance_dirs, discover_my_games_roots

        roots = discover_my_games_roots()
        mo2_dirs = discover_mo2_instance_dirs()
    except Exception:
        pass

    logs: list[Path] = []
    for root in roots:
        for game_dir in ("Fallout4", "Fallout4VR"):
            logs.append(root / game_dir / "Logs" / "Script" / "User" / "LucyCompanionBridge.0.log")
    for inst_dir in mo2_dirs:
        logs.append(inst_dir / "overwrite" / "Logs" / "Script" / "User" / "LucyCompanionBridge.0.log")

    seen: set[str] = set()
    unique: list[Path] = []
    for lp in logs:
        ks = str(lp).lower()
        if ks not in seen:
            seen.add(ks)
            unique.append(lp)
    return unique


class FalloutLipSyncDriver:
    """Driver class used by `LocalVoice` (`voice_local.py`) to coordinate real-time `.fuz` audio & lip-sync."""

    def __init__(
        self,
        plugin_name: str = "LucyCompanionFO4.esp",
        voice_type: str = "NPCFTinaDeLuca",
        fx_subdir: str = "LucyCompanionFO4",
    ) -> None:
        self.plugin_name = plugin_name
        self.voice_type = voice_type
        self.fx_subdir = fx_subdir
        self._last_ingame_snap_at: float = 0.0
        self._companion_recruited: bool = True
        self._supports_say_ack: bool = False
        self._last_in_menu: bool = False
        self._last_in_menu_at: float = 0.0
        self._ack_log_offsets: dict[Path, int] = {}
        self._voice_state_offsets: dict[Path, int] = {}
        self._voice_state_seeded: bool = True
        self._last_voice_state: str = ""
        self._last_voice_state_at: float = 0.0
        self._last_menu_poll_at: float = 0.0
        self._last_staged_fuz: tuple[bytes, float] | None = None
        self.last_build_info: dict = {}
        self.last_ack_info: dict = {}
        self._seed_voice_state_offsets()
        self._sync_build_out()
        self._seed_default_voice_slots()
        stop_lipsync()

        xwma_p = _find_xwma_encoder()
        ffx_exe, _, ffx_mode = _find_facefx_tools()
        tools_summary = []
        if xwma_p:
            tools_summary.append(f"xWMAEncode='{xwma_p.name}' (True 3D In-Game .FUZ Ready)")
        if ffx_exe:
            tools_summary.append(f"LipGen='{ffx_exe.name}' ({ffx_mode})")
        else:
            tools_summary.append("LipGen='Built-in 30fps Waveform Viseme Engine'")
        print(f"[LipSync] Initialized ({', '.join(tools_summary)}).", flush=True)

    def notify_ingame_snapshot(self, snapshot: dict, age_s: float = 0.0) -> None:
        """Records that Fallout 4 is actively running and emitting snapshots from `LucyCompanionSensorScript`."""
        now_m = time.monotonic()
        adj_age = max(0.0, float(age_s))
        snap_t = max(0.001, now_m - adj_age)
        self._last_ingame_snap_at = snap_t
        self._supports_say_ack = bool(snapshot.get("ack_v", 0) >= 1)
        in_menu = bool(snapshot.get("in_menu", False))
        self._last_in_menu = in_menu
        self._last_in_menu_at = snap_t if in_menu else 0.0
        comp = snapshot.get("companion")
        if isinstance(comp, dict) and "recruited" in comp:
            self._companion_recruited = bool(comp.get("recruited", True))

    def is_in_menu_active(self) -> bool:
        """Returns True if an active in-game menu snapshot is currently fresh."""
        self._ensure_voice_state_attrs()
        if self._last_in_menu:
            now_p = time.monotonic()
            if (now_p - self._last_menu_poll_at) >= 0.06:
                self._last_menu_poll_at = now_p
                self.poll_voice_state_now()
        if not self._last_in_menu:
            return False
        if self._last_in_menu_at <= 0.0:
            return True
        return (time.monotonic() - self._last_in_menu_at) < 10.0

    def has_xwma_encoder(self) -> bool:
        return _find_xwma_encoder() is not None

    def is_ingame_active(self, distance_m: float = 2.0) -> bool:
        """Returns True when Fallout 4 is running and Lucy is near the player so Papyrus is polling her .fuz lip slots."""
        if not _find_all_voice_dirs():
            return False
        if distance_m > 25.0:
            return False
        if self._last_ingame_snap_at <= 0.0 or (time.monotonic() - self._last_ingame_snap_at) > 120.0:
            return False
        if os.name == "nt":
            try:
                if ctypes.windll.user32.FindWindowW("Fallout4", None) == 0:
                    return False
            except Exception:
                pass
        return True

    def fuz_deny_reason(self, distance_m: float = 2.0) -> str:
        """Returns '' when True 3D In-Game `.fuz` playback is ready, or a short reason string otherwise."""
        if self.is_in_menu_active():
            return "in_menu"
        try:
            import personas

            if not personas.ingame_fuz_audio_enabled():
                return "disabled"
        except Exception:
            pass
        if _find_xwma_encoder() is None:
            return "no_xwma"
        if not _find_all_voice_dirs():
            return "no_voice_dir"
        if distance_m > 45.0:
            return f"dist={distance_m:.1f}m>45m"
        if self._last_ingame_snap_at <= 0.0:
            return "no_snap"
        snap_age = time.monotonic() - self._last_ingame_snap_at
        if snap_age > 90.0:
            return f"stale_snap={int(snap_age)}s"
        if os.name == "nt":
            try:
                if ctypes.windll.user32.FindWindowW("Fallout4", None) == 0:
                    return "no_fo4_win"
            except Exception:
                pass
        return ""

    def can_use_ingame_fuz_audio(self, distance_m: float = 2.0) -> bool:
        """Returns True when True 3D In-Game `.fuz` playback can be used for Lucy's voice line."""
        return self.fuz_deny_reason(distance_m=distance_m) == ""

    def _ensure_voice_state_attrs(self) -> None:
        if not hasattr(self, "_voice_state_offsets"):
            self._voice_state_offsets = {}
        if not hasattr(self, "_last_voice_state"):
            self._last_voice_state = ""
        if not hasattr(self, "_last_voice_state_at"):
            self._last_voice_state_at = 0.0
        if not hasattr(self, "_last_menu_poll_at"):
            self._last_menu_poll_at = 0.0
        if not getattr(self, "_voice_state_seeded", False):
            self._voice_state_seeded = True
            self._seed_voice_state_offsets()

    def _seed_voice_state_offsets(self) -> None:
        """Snapshots initial byte offsets of existing Papyrus logs so stale startup lines are ignored."""
        if not hasattr(self, "_voice_state_offsets"):
            self._voice_state_offsets = {}
        for lp in _discover_papyrus_bridge_logs():
            try:
                if lp.is_file():
                    self._voice_state_offsets[lp] = lp.stat().st_size
            except OSError:
                continue

    def _parse_voice_states_from_chunk(self, chunk: bytes) -> None:
        """Parses `[LUCY_VOICE_STATE]` diagnostics and immediately updates live menu state on `menu_exit`/`in_menu`."""
        if b"[LUCY_VOICE_STATE]" not in chunk:
            return
        self._ensure_voice_state_attrs()
        now_m = time.monotonic()
        for m_st in re.finditer(rb"\[LUCY_VOICE_STATE\]\s*state=([A-Za-z0-9_]+)", chunk):
            st_val = m_st.group(1).decode("ascii", errors="ignore")
            if not st_val:
                continue
            self._last_voice_state = st_val
            self._last_voice_state_at = now_m
            if st_val == "menu_exit":
                self._last_in_menu = False
                self._last_in_menu_at = 0.0
            elif st_val == "in_menu":
                self._last_in_menu = True
                self._last_in_menu_at = now_m

    def poll_voice_state_now(self) -> str:
        """Reads newly appended `[LUCY_VOICE_STATE]` lines from active Papyrus bridge logs."""
        self._ensure_voice_state_attrs()
        now_t = time.time()
        for lp in _discover_papyrus_bridge_logs():
            try:
                if not lp.is_file():
                    continue
                st = lp.stat()
                sz = st.st_size
                if lp not in self._voice_state_offsets:
                    start_off = 0 if (now_t - st.st_mtime) <= 10.0 else sz
                else:
                    start_off = self._voice_state_offsets[lp]
                    if sz < start_off:
                        start_off = 0
                if sz > start_off:
                    with lp.open("rb") as f:
                        f.seek(start_off)
                        chunk = f.read(sz - start_off)
                    self._parse_voice_states_from_chunk(chunk)
                self._voice_state_offsets[lp] = sz
            except OSError:
                continue
        if self._last_voice_state and self._last_voice_state_at > 0.0 and (time.monotonic() - self._last_voice_state_at) < 6.0:
            return self._last_voice_state
        return ""

    def recent_voice_block_reason(self) -> str:
        """Returns the most recent fresh `[LUCY_VOICE_STATE]` block reason (excluding `menu_exit`/`driver_ready`/`unstick_talking`), or ''."""
        st_val = self.poll_voice_state_now()
        if st_val and st_val not in ("menu_exit", "driver_ready", "unstick_talking"):
            return st_val
        return ""

    def snapshot_ack_offsets(self) -> None:
        """Snapshots current byte offsets of active Papyrus bridge logs before staging a True 3D `.fuz`."""
        self._ensure_voice_state_attrs()
        offsets: dict[Path, int] = {}
        now_t = time.time()
        for lp in _discover_papyrus_bridge_logs():
            try:
                if lp.is_file():
                    st = lp.stat()
                    if (now_t - st.st_mtime) <= 600.0:
                        offsets[lp] = st.st_size
                        if lp not in self._voice_state_offsets:
                            self._voice_state_offsets[lp] = st.st_size
            except OSError:
                continue
        self._ack_log_offsets = offsets

    def _scan_ack_logs_once(self, t0: float) -> tuple[bool, int | None]:
        """Scans active Papyrus bridge logs once for `[LUCY_SAY_ACK]`."""
        self._ensure_voice_state_attrs()
        for lp, start_off in list(self._ack_log_offsets.items()):
            try:
                if not lp.is_file():
                    continue
                sz = lp.stat().st_size
                if sz < start_off:
                    start_off = 0
                    self._ack_log_offsets[lp] = 0
                if sz > start_off:
                    with lp.open("rb") as f:
                        f.seek(start_off)
                        chunk = f.read(sz - start_off)
                    self._parse_voice_states_from_chunk(chunk)
                    self._voice_state_offsets[lp] = sz
                    if b"[LUCY_SAY_ACK]" in chunk:
                        m = re.search(rb"\[LUCY_SAY_ACK\]\s*slot=(\d+)", chunk)
                        slot_val = (int(m.group(1)) % 4) if m else None
                        m_seq = re.search(rb"\[LUCY_SAY_ACK\][^\r\n]*\bseq=(\d+)", chunk)
                        seq_val = int(m_seq.group(1)) if m_seq else None
                        m_drv = re.search(rb"\[LUCY_SAY_ACK\][^\r\n]*\bdrv=(\d+)", chunk)
                        drv_val = int(m_drv.group(1)) if m_drv else None
                        self.last_ack_info = {
                            "acked": True,
                            "slot": slot_val,
                            "seq": seq_val,
                            "drv": drv_val,
                            "wait_ms": int(round((time.monotonic() - t0) * 1000.0)),
                        }
                        return True, slot_val
            except OSError:
                continue
        return False, None

    def poll_say_ack_now(self) -> tuple[bool, int | None]:
        """Non-blocking single scan of Papyrus logs for a very-late `[LUCY_SAY_ACK]` (used by 2D fallback anti-echo guard)."""
        if not self._supports_say_ack or not self._ack_log_offsets:
            return False, None
        return self._scan_ack_logs_once(time.monotonic())

    def wait_for_say_ack_slot(
        self,
        timeout_s: float,
        cancel_event: threading.Event | None = None,
    ) -> tuple[bool, int | None]:
        """Waits for `[LUCY_SAY_ACK]` in Papyrus log and returns `(acked, next_slot_index_or_none)`."""
        t0 = time.monotonic()
        if not self._supports_say_ack or not self._ack_log_offsets:
            self.last_ack_info = {"acked": True, "slot": None, "seq": None, "wait_ms": 0, "bypassed": True}
            return True, None
        deadline = t0 + max(0.05, float(timeout_s))
        while time.monotonic() < deadline:
            if cancel_event is not None and cancel_event.is_set():
                self.last_ack_info = {
                    "acked": False,
                    "slot": None,
                    "seq": None,
                    "wait_ms": int(round((time.monotonic() - t0) * 1000.0)),
                    "cancelled": True,
                }
                return False, None
            found, slot_val = self._scan_ack_logs_once(t0)
            if found:
                return True, slot_val
            rem = deadline - time.monotonic()
            if rem <= 0.0:
                break
            time.sleep(min(0.012, max(0.004, rem)))
        self.last_ack_info = {
            "acked": False,
            "slot": None,
            "seq": None,
            "wait_ms": int(round((time.monotonic() - t0) * 1000.0)),
            "cancelled": False,
        }
        return False, None

    def wait_for_say_ack(
        self,
        timeout_s: float,
        cancel_event: threading.Event | None = None,
    ) -> bool:
        """Waits for `[LUCY_SAY_ACK]` in Papyrus log so blocked scenes/menus fall back cleanly to 2D audio."""
        ok, _ = self.wait_for_say_ack_slot(timeout_s, cancel_event=cancel_event)
        return ok

    def disarm_inactive_slots(self, playing_slot_idx: int) -> None:
        disarm_inactive_voice_slots(playing_slot_idx)

    def prepare_clause_payload(
        self,
        wav_bytes: bytes,
        text: str = "",
        prefer_true_fuz: bool = False,
        fast_lip: bool = False,
    ) -> tuple[float, bytes | None, bool]:
        """Pre-encodes `.lip` + `.xwm` -> `.fuz` bytes in RAM while a prior clause is still playing."""
        dur_s = wav_duration_seconds(wav_bytes)
        if dur_s < 0.15:
            return 0.0, None, False
        if self.is_in_menu_active():
            self.last_build_info = {"lip_mode": "skipped_in_menu", "build_ms": 0, "xwm_ok": False, "fuz_bytes": 0}
            return dur_s, None, False
        src_bytes, has_embedded_audio, meta = build_fuz_payload_with_meta(
            dur_s,
            wav_bytes=wav_bytes,
            spoken_text=text,
            prefer_true_fuz=bool(prefer_true_fuz),
            fast_lip=bool(fast_lip),
        )
        self.last_build_info = dict(meta)
        return dur_s, src_bytes, has_embedded_audio

    def _seed_default_voice_slots(self) -> None:
        """Seeds all 5 voice slots (`000008F0_1`..`000008F4_1`) with the `0.046s` silent `.fuz` on startup."""
        zero_fuz = _build_zero_lip_fuz()
        if not zero_fuz:
            return
        for vdir in _find_all_voice_dirs():
            try:
                vdir.mkdir(parents=True, exist_ok=True)
            except OSError:
                continue
            for slot_name in _ALL_SLOTS:
                dst = vdir / slot_name
                try:
                    dst.write_bytes(zero_fuz)
                except OSError:
                    continue

    def _sync_build_out(self) -> None:
        root = _find_fo4_root()
        if not root or not (root / "Data").exists():
            return
        data_dir = root / "Data"
        build_out = HERE.parent / "build_out"
        if build_out.is_dir():
            for item in build_out.iterdir():
                if item.suffix.lower() in (".esp", ".ba2"):
                    dst = data_dir / item.name
                    try:
                        if not dst.exists() or dst.stat().st_size != item.stat().st_size:
                            dst.write_bytes(item.read_bytes())
                    except OSError:
                        pass

    def start_clause_lipsync(
        self,
        wav_bytes: bytes,
        text: str = "",
        prefer_true_fuz: bool = False,
        prebuilt_payload: tuple[bytes | None, bool] | None = None,
        fast_lip: bool = False,
    ) -> tuple[float, bool]:
        """Stages `.fuz` lip-sync (and embedded `.xwm` audio when `prefer_true_fuz=True`).

        Returns `(duration_seconds, is_true_fuz_with_embedded_audio)`.
        """
        dur_s = wav_duration_seconds(wav_bytes)
        if dur_s < 0.15:
            return 0.0, False
        in_menu_now = self.is_in_menu_active()
        if in_menu_now:
            self._ack_log_offsets = {}
            self.last_build_info = {
                "lip_mode": "skipped_in_menu",
                "build_ms": 0,
                "xwm_ok": False,
                "fuz_bytes": 0,
                "stage_ms": 0,
                "staged_ok": False,
                "true_fuz": False,
            }
            return dur_s, False
        effective_prefer_fuz = bool(prefer_true_fuz and not in_menu_now)
        if prebuilt_payload is not None and not effective_prefer_fuz and prebuilt_payload[1]:
            prebuilt_payload = None
        if prebuilt_payload is None or not prebuilt_payload[0]:
            src_b, has_emb, meta = build_fuz_payload_with_meta(
                dur_s,
                wav_bytes=wav_bytes,
                spoken_text=text,
                prefer_true_fuz=effective_prefer_fuz,
                fast_lip=bool(fast_lip),
            )
            self.last_build_info = dict(meta)
            prebuilt_payload = (src_b, has_emb)
        else:
            if not self.last_build_info:
                self.last_build_info = {
                    "lip_mode": "prebuilt",
                    "build_ms": 0,
                    "xwm_ok": bool(prebuilt_payload[1]),
                    "fuz_bytes": len(prebuilt_payload[0]),
                }
        if effective_prefer_fuz:
            self.snapshot_ack_offsets()
        else:
            self._ack_log_offsets = {}
        t_stage0 = time.perf_counter()
        staged_ok, has_embedded_audio = stage_lipsync_or_fuz(
            dur_s,
            wav_bytes=wav_bytes,
            spoken_text=text,
            prefer_true_fuz=effective_prefer_fuz,
            prebuilt_payload=prebuilt_payload,
        )
        self.last_build_info["stage_ms"] = int(round((time.perf_counter() - t_stage0) * 1000.0))
        self.last_build_info["staged_ok"] = bool(staged_ok)
        self.last_build_info["true_fuz"] = bool(has_embedded_audio)
        if staged_ok and has_embedded_audio and prebuilt_payload is not None and prebuilt_payload[0]:
            self._last_staged_fuz = (prebuilt_payload[0], float(dur_s))
        else:
            self._last_staged_fuz = None
        return dur_s, has_embedded_audio

    def restage_last_fuz_payload(self) -> bool:
        """Re-stages the exact already-built `.fuz` payload for a zero-cost 1-shot 3D ACK retry."""
        if self._last_staged_fuz is None or self.is_in_menu_active():
            return False
        fuz_bytes, dur_s = self._last_staged_fuz
        self.snapshot_ack_offsets()
        staged_ok, has_emb = stage_lipsync_or_fuz(
            dur_s,
            prefer_true_fuz=True,
            prebuilt_payload=(fuz_bytes, True),
        )
        return bool(staged_ok and has_emb)

    def stop_lipsync(self, immediate: bool = False) -> bool:
        return stop_lipsync()


def clear_command_signals() -> None:
    """Elimina cualquier archivo WAV de señal de orden previo (`cmd_wait.wav`, `cmd_follow.wav`, `cmd_sanctuary.wav`)."""
    for fdir in _find_all_fx_trigger_dirs():
        for fname in ("cmd_wait.wav", "cmd_follow.wav", "cmd_sanctuary.wav"):
            p = fdir / fname
            if p.exists():
                try:
                    p.unlink()
                except OSError:
                    pass


def emit_companion_command_signal(command_name: str, duration_s: float = 2.4) -> bool:
    """Escribe un WAV silencioso temporal en `Data/Sound/FX/LucyCompanionFO4/` para que `PollExternalCompanionCommands`
    en `LucyCompanionSensorScript` ejecute `wait_here`, `follow_me` o `send_sanctuary` en Fallout 4 en ~0.3s.
    """
    cmd_map = {
        "wait_here": "cmd_wait.wav",
        "wait": "cmd_wait.wav",
        "stay": "cmd_wait.wav",
        "follow_me": "cmd_follow.wav",
        "follow": "cmd_follow.wav",
        "send_sanctuary": "cmd_sanctuary.wav",
        "sanctuary": "cmd_sanctuary.wav",
    }
    target_wav = cmd_map.get((command_name or "").strip().lower())
    if not target_wav:
        return False

    clear_command_signals()
    wrote_any = False
    for fdir in _find_all_fx_trigger_dirs():
        try:
            fdir.mkdir(parents=True, exist_ok=True)
            (fdir / target_wav).write_bytes(_SILENT_TRIG_WAV)
            wrote_any = True
        except OSError:
            pass

    if wrote_any:
        def _cleanup_later() -> None:
            for fdir in _find_all_fx_trigger_dirs():
                p = fdir / target_wav
                if p.exists():
                    try:
                        p.unlink()
                    except OSError:
                        pass

        t = threading.Timer(max(1.2, duration_s), _cleanup_later)
        t.daemon = True
        t.start()
    return wrote_any


# Ensure clean silent state on bridge startup
try:
    stop_lipsync()
    clear_command_signals()
except Exception:
    pass
