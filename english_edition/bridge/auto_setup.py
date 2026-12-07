"""1-Click Zero-Terminal Auto-Setup for Local AI Companion Bridge (100% Pure Python, AV-Safe).

Automatically handles on first launch:
1. Python package installation (`requirements.txt` via `sys.executable -m pip`) if missing.
2. Neural voice model sharing across sibling companion caches (`~/.lucy_ai_bridge` & `~/.piper_ai_bridge`)
   so users with both Lucy and Piper never download Kokoro models twice.
3. Automatic Ollama background startup and `ollama pull <model>` if not yet downloaded.
"""

from __future__ import annotations

import importlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT_DIR = HERE.parent


def _refresh_user_site_packages() -> None:
    ver_tag = f"Python{sys.version_info[0]}{sys.version_info[1]}"
    for cand in (
        Path(os.path.expandvars(rf"%APPDATA%\Python\{ver_tag}\site-packages")),
        Path(os.path.expandvars(rf"%LOCALAPPDATA%\Programs\Python\{ver_tag}\Lib\site-packages")),
    ):
        if cand.is_dir() and str(cand) not in sys.path:
            sys.path.append(str(cand))
    importlib.invalidate_caches()


def ensure_python_packages(lang: str = "en") -> None:
    _refresh_user_site_packages()
    required_specs = ["numpy", "onnxruntime", "espeakng_loader"]
    if sys.version_info[:2] < (3, 14):
        required_specs.extend(["kokoro_onnx", "faster_whisper"])

    missing = [pkg for pkg in required_specs if importlib.util.find_spec(pkg) is None]
    if not missing:
        return

    req_file = ROOT_DIR / "requirements.txt"
    if not req_file.is_file():
        return

    if lang == "es":
        print(
            f"[Auto-Setup 1-Clic] Faltan paquetes Python ({', '.join(missing)}). "
            "Instalando automáticamente desde requirements.txt...",
            flush=True,
        )
    else:
        print(
            f"[1-Click Auto-Setup] Missing Python packages ({', '.join(missing)}). "
            "Installing automatically from requirements.txt...",
            flush=True,
        )

    for cmd in (
        [sys.executable, "-m", "pip", "install", "-r", str(req_file)],
        [sys.executable, "-m", "pip", "install", "--user", "-r", str(req_file)],
    ):
        try:
            res = subprocess.run(cmd, check=False)
            if res.returncode == 0:
                break
        except Exception as e:
            print(f"[Auto-Setup] pip note: {e}", flush=True)

    _refresh_user_site_packages()


def sync_shared_kokoro_cache(lang: str = "en") -> None:
    """Shares downloaded Kokoro ONNX voice models between Lucy and Piper caches to avoid duplicate downloads."""
    cache_dirs = [
        Path.home() / ".lucy_ai_bridge" / "models" / "kokoro",
        Path.home() / ".piper_ai_bridge" / "models" / "kokoro",
        HERE / "models" / "kokoro",
    ]
    model_names = ("voices-v1.0.bin", "kokoro-v1.0.int8.onnx", "kokoro-v1.0.onnx")

    for fname in model_names:
        existing_src: Path | None = None
        for cdir in cache_dirs:
            cand = cdir / fname
            if cand.is_file() and cand.stat().st_size > 1_000_000:
                existing_src = cand
                break
        if existing_src is None:
            continue
        for cdir in cache_dirs[:2]:
            dst = cdir / fname
            if not dst.exists():
                try:
                    cdir.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(existing_src, dst)
                    if lang == "es":
                        print(f"[Auto-Setup 1-Clic] Modelo de voz compartido sincronizado: {fname}", flush=True)
                    else:
                        print(f"[1-Click Auto-Setup] Synced shared local voice model: {fname}", flush=True)
                except OSError:
                    pass


def _find_ollama_exe() -> str | None:
    found = shutil.which("ollama")
    if found:
        return found
    cand = Path(os.path.expandvars(r"%LOCALAPPDATA%\Programs\Ollama\ollama.exe"))
    if cand.is_file():
        return str(cand)
    return None


def _is_url_ok(url: str, timeout: float = 1.5) -> bool:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return r.status == 200
    except Exception:
        return False


def ensure_llm_model_ready(
    model_name: str = "qwen2.5:3b",
    kobold_url: str = "http://127.0.0.1:5001",
    lang: str = "en",
) -> None:
    if _is_url_ok(f"{kobold_url.rstrip('/')}/api/v1/model", timeout=1.2):
        return

    ollama_exe = _find_ollama_exe()
    if not ollama_exe:
        return

    tags_url = "http://127.0.0.1:11434/api/tags"
    if not _is_url_ok(tags_url, timeout=1.5):
        try:
            subprocess.Popen(
                [ollama_exe, "serve"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            for _ in range(12):
                time.sleep(0.5)
                if _is_url_ok(tags_url, timeout=1.0):
                    break
        except Exception:
            pass

    try:
        with urllib.request.urlopen(tags_url, timeout=2.5) as r:
            data = json.loads(r.read().decode("utf-8", errors="ignore"))
            installed = [m.get("name", "") for m in data.get("models", [])]
            base_target = model_name.split(":")[0].lower()
            if any(
                m.lower() == model_name.lower() or m.lower().startswith(base_target + ":")
                for m in installed
            ):
                return
    except Exception:
        return

    if lang == "es":
        print(
            f"[Auto-Setup 1-Clic] Descargando modelo IA local '{model_name}' vía Ollama (solo la primera vez)...",
            flush=True,
        )
    else:
        print(
            f"[1-Click Auto-Setup] Pulling local AI model '{model_name}' via Ollama (first-time setup only)...",
            flush=True,
        )
    try:
        subprocess.run([ollama_exe, "pull", model_name], check=False)
    except Exception as e:
        print(f"[Auto-Setup] Ollama pull note: {e}", flush=True)


def run_first_time_auto_setup(lang: str = "en") -> None:
    ensure_python_packages(lang=lang)
    sync_shared_kokoro_cache(lang=lang)
    try:
        import personas

        cfg = personas.current()
        model_name = cfg.get("ollama_model", "qwen2.5:3b")
        kobold_url = cfg.get("koboldcpp_url", "http://127.0.0.1:5001")
    except Exception:
        model_name = "qwen2.5:3b"
        kobold_url = "http://127.0.0.1:5001"
    ensure_llm_model_ready(model_name=model_name, kobold_url=kobold_url, lang=lang)
