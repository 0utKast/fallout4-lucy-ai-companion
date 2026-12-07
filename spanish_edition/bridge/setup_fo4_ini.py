"""Asegura que Fallout4Custom.ini (y los perfiles de Mod Organizer 2) tengan activado el registro Papyrus (bEnableTrace=1),
eviten que el juego/menú se pause al abrir el Chat HUD con F8 (bAlwaysActive=1, bPauseOnAltTab=0),
y configuren Fallout4Prefs.ini en modo Ventana sin Bordes (bBorderless=1, bFull Screen=0)."""

import configparser
import os
from pathlib import Path
import re


def _enable_papyrus_in_file(custom_ini: Path) -> None:
    cfg = configparser.ConfigParser(strict=False, interpolation=None)
    cfg.optionxform = str  # preserva mayúsculas/minúsculas

    if custom_ini.exists():
        try:
            cfg.read(custom_ini, encoding="utf-8")
        except Exception:
            try:
                cfg.read(custom_ini, encoding="latin-1")
            except Exception as e:
                print(f"[INI] Nota: No se pudo leer {custom_ini} ({e}); omitiendo actualización INI.", flush=True)
                return

    if "General" not in cfg:
        cfg["General"] = {}

    if "Archive" not in cfg:
        cfg["Archive"] = {}

    if "Papyrus" not in cfg:
        cfg["Papyrus"] = {}

    changed = False
    if cfg["General"].get("bAlwaysActive") != "1":
        cfg["General"]["bAlwaysActive"] = "1"
        changed = True
    if cfg["General"].get("bPauseOnAltTab") != "0":
        cfg["General"]["bPauseOnAltTab"] = "0"
        changed = True

    if cfg["Archive"].get("bInvalidateOlderFiles") != "1":
        cfg["Archive"]["bInvalidateOlderFiles"] = "1"
        changed = True
    if "sResourceDataDirsFinal" not in cfg["Archive"]:
        cfg["Archive"]["sResourceDataDirsFinal"] = ""
        changed = True

    for key in ("bEnableLogging", "bEnableTrace", "bLoadDebugInformation"):
        if cfg["Papyrus"].get(key) != "1":
            cfg["Papyrus"][key] = "1"
            changed = True

    if changed or not custom_ini.exists():
        try:
            if custom_ini.exists():
                try:
                    os.chmod(custom_ini, 0o666)
                except OSError:
                    pass
            with custom_ini.open("w", encoding="utf-8") as f:
                cfg.write(f, space_around_delimiters=False)
            print(
                f"[INI] Activado soporte Papyrus, Archive Invalidation, bAlwaysActive=1 y bPauseOnAltTab=0 en {custom_ini}",
                flush=True,
            )
        except OSError as e:
            print(
                f"[INI] Nota: {custom_ini} es de solo lectura ({e}); continuando con la configuración existente.",
                flush=True,
            )
    else:
        print(
            f"[INI] Soporte Papyrus, Archive Invalidation, bAlwaysActive=1 y bPauseOnAltTab=0 ya estaban activos en {custom_ini}",
            flush=True,
        )


def _ensure_borderless_in_prefs(prefs_ini: Path) -> None:
    if not prefs_ini.exists():
        return
    try:
        raw = prefs_ini.read_text(encoding="utf-8")
        enc = "utf-8"
    except Exception:
        raw = prefs_ini.read_text(encoding="latin-1")
        enc = "latin-1"

    new_raw = re.sub(r"(?im)^(\s*bBorderless\s*=\s*)0\s*$", r"\g<1>1", raw)
    new_raw = re.sub(r"(?im)^(\s*bFull Screen\s*=\s*)1\s*$", r"\g<1>0", new_raw)

    if new_raw != raw:
        prefs_ini.write_text(new_raw, encoding=enc)
        print(
            f"[INI] Activado modo Pantalla Completa sin Bordes (bBorderless=1, bFull Screen=0) en {prefs_ini} para el HUD integrado en el juego.",
            flush=True,
        )
    else:
        print(
            f"[INI] Modo Pantalla Completa sin Bordes ya activo en {prefs_ini} (HUD integrado en pantalla listo).",
            flush=True,
        )


def ensure_papyrus_trace() -> None:
    home = Path.home()
    doc_roots = [home / "Documents" / "My Games", home / "OneDrive" / "Documents" / "My Games"]
    found_any = False

    for root in doc_roots:
        for game_folder, ini_names in (
            ("Fallout4", ("Fallout4Custom.ini",)),
            ("Fallout4VR", ("Fallout4Custom.ini", "Fallout4VrCustom.ini")),
        ):
            ini_dir = root / game_folder
            if ini_dir.exists():
                found_any = True
                for ini_name in ini_names:
                    _enable_papyrus_in_file(ini_dir / ini_name)
                if game_folder == "Fallout4":
                    _ensure_borderless_in_prefs(ini_dir / "Fallout4Prefs.ini")

    # También configura automáticamente los perfiles de Mod Organizer 2 si existen
    mo2_roots: list[Path] = []
    for env_key in ("LOCALAPPDATA", "APPDATA"):
        val = os.environ.get(env_key)
        if val:
            mo2_roots.append(Path(val) / "ModOrganizer" / "Fallout 4" / "profiles")
            mo2_roots.append(Path(val) / "ModOrganizer" / "Fallout4" / "profiles")

    for prof_root in mo2_roots:
        if prof_root.is_dir():
            for prof_dir in sorted(prof_root.iterdir()):
                if prof_dir.is_dir():
                    found_any = True
                    _enable_papyrus_in_file(prof_dir / "Fallout4Custom.ini")
                    if (prof_dir / "Fallout4.ini").exists():
                        _enable_papyrus_in_file(prof_dir / "Fallout4.ini")
                    if (prof_dir / "Fallout4Prefs.ini").exists():
                        _ensure_borderless_in_prefs(prof_dir / "Fallout4Prefs.ini")

    if not found_any:
        print("[INI] No se encontró todavía My Games/Fallout4 ni perfiles de Mod Organizer 2.", flush=True)


if __name__ == "__main__":
    ensure_papyrus_trace()
