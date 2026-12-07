"""Resolución de FormIDs de Fallout 4 para Snapshots Papyrus (Edición 100% Español)."""

import json
from pathlib import Path
import re
import struct
import zlib

import personas

HERE = Path(__file__).parent
CACHE_FILE = HERE / "fo4_forms.json"

KNOWN_COMPANION_KEYWORDS = (
    "heather",
    "ivy",
    "piper",
    "nick valentine",
    "valentine",
    "dogmeat",
    "albóndiga",
    "codsworth",
    "cait",
    "curie",
    "maccready",
    "deacon",
    "hancock",
    "danse",
    "preston",
    "strong",
    "x6-88",
    "ada",
    "longfellow",
    "porter gage",
    "gage",
    "ellen",
    "darlene",
    "audrey",
    "birdie",
    "valkyrie",
    "kit",
)

ANIMAL_KEYWORDS = (
    "dog",
    "perro",
    "albóndiga",
    "brahmin",
    "brahmán",
    "radroach",
    "mutaracha",
    "mole rat",
    "molerat",
    "rata topo",
    "radscorpion",
    "radescorpión",
    "deathclaw",
    "sanguinario",
    "mirelurk",
    "yao guai",
    "bloatfly",
    "moscas",
    "bloodbug",
    "chupasangre",
    "stingwing",
    "aguijoneador",
    "radstag",
    "ciervo",
    "cat",
    "gato",
    "mutant hound",
    "sabueso",
    "fev hound",
    "gorilla",
)

WEATHER_CLASS_NAMES = {
    -1: "Cielo despejado en la Commonwealth",
    0: "Cielo soleado y despejado",
    1: "Cielo encapotado del Yermo",
    2: "Lluvia radiactiva",
    3: "Cielo polvoriento",
}

_FORMS_DB: dict | None = None
_NPC_EXACT_DB: dict[str, str] = {}
_LAST_LOCATION: str = ""
_LAST_RAD_STORM: bool = False


def _clean_edid_to_name(edid: str, plugin_name: str = "") -> str:
    low_e = (edid or "").lower()
    low_p = (plugin_name or "").lower()
    if "heather" in low_e or "heather" in low_p:
        return "Heather Casdin"
    if "companionivy" in low_p or low_e.startswith("ivy") or "companionivy" in low_e:
        return "Ivy (Compañera)"
    if "piper" in low_e:
        return "Piper Wright"
    if "ellen" in low_p or low_e.startswith("ellen"):
        return "Ellen"
    if "darlene" in low_p or low_e.startswith("darlene"):
        return "Darlene"
    if "dlc01ada" in low_e or low_e == "ada":
        return "Ada"
    if "longfellow" in low_e:
        return "Viejo Longfellow"
    if "dlc04gage" in low_e or "portergage" in low_e:
        return "Porter Gage"
    cleaned = re.sub(r"^(NPC_|Enc|Comp|Companion|DLC0[1-6]_?)", "", edid or "").strip(" _-")
    cleaned = re.sub(r"([a-z])([A-Z])", r"\1 \2", cleaned)
    return cleaned if len(cleaned) >= 3 else ""


def _sanitize_actor_label(name: str) -> str:
    """Descarta EditorIDs técnicos crudos de NPC_/RACE como BoS101POI_LvlViciousDog."""
    s = (name or "").strip()
    if not s:
        return ""
    low = s.lower()
    if "_" in s:
        return ""
    if re.search(r"(?:^poi(?!nt|son|se|gn)|\bpoi\b|lvl[a-z]|enc[a-z]|^bos\d|^mq\d|^ms\d|^dn\d|^rr\d|^re[a-z]+\d)", low):
        return ""
    if " " not in s and re.match(r"^[A-Za-z]+\d+[A-Za-z0-9]*$", s):
        return ""
    return s


def _scan_mod_npcs_into_db(db: dict) -> None:
    """Escanea los archivos .esp/.esm/.esl instalados en Fallout 4 Data en busca de registros NPC_
    (como Heather Casdin, Companion Ivy, compañeros de DLC y mods) en <15 ms saltando a los GRUP NPC_."""
    candidates = [
        HERE.parent.parent,
        Path(r"C:\Program Files (x86)\Steam\steamapps\common\Fallout 4\Data"),
        Path(r"C:\SteamLibrary\steamapps\common\Fallout 4\Data"),
        Path(r"D:\SteamLibrary\steamapps\common\Fallout 4\Data"),
        Path(r"E:\SteamLibrary\steamapps\common\Fallout 4\Data"),
    ]
    seen_files: set[str] = set()
    for data_dir in candidates:
        if not data_dir.is_dir():
            continue
        try:
            entries = list(data_dir.iterdir())
        except OSError:
            continue
        for p_file in entries:
            pname = p_file.name
            plow = pname.lower()
            if not plow.endswith((".esp", ".esm", ".esl")) or plow == "fallout4.esm":
                continue
            if plow in seen_files:
                continue
            seen_files.add(plow)
            try:
                fsize = p_file.stat().st_size
                if fsize < 48 or fsize > 160 * 1024 * 1024:
                    continue
                with open(p_file, "rb") as f:
                    hdr = f.read(24)
                    if len(hdr) < 24 or hdr[:4] != b"TES4":
                        continue
                    pending_tplts: list[tuple[int, int, int, int, str]] = []
                    local_npc_names: dict[int, str] = {}
                    tes4_sz = struct.unpack_from("<I", hdr, 4)[0]
                    pos = 24 + tes4_sz
                    while pos + 24 <= fsize:
                        f.seek(pos)
                        ghdr = f.read(24)
                        if len(ghdr) < 24:
                            break
                        rt = ghdr[:4]
                        gsz = struct.unpack_from("<I", ghdr, 4)[0]
                        if rt == b"GRUP":
                            lbl = ghdr[8:12]
                            if gsz < 24:
                                break
                            if lbl != b"NPC_":
                                pos += gsz
                                continue
                            g_end = min(fsize, pos + gsz)
                            r_pos = pos + 24
                            while r_pos + 24 <= g_end:
                                f.seek(r_pos)
                                rhdr = f.read(24)
                                if len(rhdr) < 24:
                                    break
                                rtype = rhdr[:4]
                                rsz, rfl, rfid = struct.unpack_from("<III", rhdr, 4)
                                if rtype == b"GRUP":
                                    if rsz < 24:
                                        break
                                    r_pos += rsz
                                    continue
                                if rtype == b"NPC_" and 0 < rsz < 256000:
                                    rbody = f.read(rsz)
                                    if rfl & 0x00040000 and len(rbody) > 4:
                                        try:
                                            rbody = zlib.decompress(rbody[4:])
                                        except Exception:
                                            rbody = b""
                                    edid_s = ""
                                    full_s = ""
                                    shrt_s = ""
                                    tplt_fid = 0
                                    sp = 0
                                    nb = len(rbody)
                                    while sp + 6 <= nb:
                                        st = rbody[sp : sp + 4]
                                        ss = struct.unpack_from("<H", rbody, sp + 4)[0]
                                        sp += 6
                                        if st == b"XXXX" and ss == 4 and sp + 10 <= nb:
                                            real_ss = struct.unpack_from("<I", rbody, sp)[0]
                                            sp += 4
                                            st = rbody[sp : sp + 4]
                                            sp += 6
                                            ss = real_ss
                                        if sp + ss > nb:
                                            break
                                        if st == b"EDID" and ss > 1:
                                            edid_s = rbody[sp : sp + ss].rstrip(b"\x00").decode("utf-8", errors="ignore").strip()
                                        elif st == b"TPLT" and ss == 4:
                                            tplt_fid = struct.unpack_from("<I", rbody, sp)[0]
                                        elif st == b"SHRT" and not shrt_s and ss > 1:
                                            raw_shrt = rbody[sp : sp + ss]
                                            if ss != 4 or raw_shrt.endswith(b"\x00"):
                                                cand_s = raw_shrt.rstrip(b"\x00").decode("utf-8", errors="ignore").strip()
                                                if len(cand_s) >= 2 and any(c.isalpha() for c in cand_s):
                                                    shrt_s = cand_s
                                        elif st == b"FULL" and not full_s and ss > 1:
                                            raw_full = rbody[sp : sp + ss]
                                            if ss != 4 or raw_full.endswith(b"\x00"):
                                                cand_f = raw_full.rstrip(b"\x00").decode("utf-8", errors="ignore").strip()
                                                if len(cand_f) >= 2 and any(c.isalpha() for c in cand_f):
                                                    full_s = cand_f
                                        sp += ss
                                    best_name = full_s or shrt_s
                                    if best_name:
                                        best_name = _sanitize_actor_label(best_name) or best_name
                                    if best_name and best_name not in ("Player", "Sole Survivor", "Único Superviviente"):
                                        local24 = rfid & 0x00FFFFFF
                                        local12 = rfid & 0x00000FFF
                                        local_npc_names[rfid] = best_name
                                        _NPC_EXACT_DB.setdefault(str(local24), best_name)
                                        _NPC_EXACT_DB.setdefault(str(rfid), best_name)
                                        if local24 >= 0x800:
                                            db.setdefault(str(local24), best_name)
                                            db.setdefault(str(0x01000000 | local24), best_name)
                                        if plow.endswith(".esl") or (rfl & 0x00000200):
                                            db.setdefault(f"esl:{local12}", best_name)
                                            _NPC_EXACT_DB.setdefault(f"esl:{local12}", best_name)
                                    elif tplt_fid:
                                        pending_tplts.append((rfid, rfl, tplt_fid, rfid & 0x00FFFFFF, edid_s))
                                    else:
                                        fb_name = _sanitize_actor_label(_clean_edid_to_name(edid_s, pname))
                                        if fb_name and fb_name not in ("Player", "Sole Survivor", "Único Superviviente"):
                                            local24 = rfid & 0x00FFFFFF
                                            local12 = rfid & 0x00000FFF
                                            local_npc_names[rfid] = fb_name
                                            _NPC_EXACT_DB.setdefault(str(local24), fb_name)
                                            if local24 >= 0x800:
                                                db.setdefault(str(local24), fb_name)
                                                db.setdefault(str(0x01000000 | local24), fb_name)
                                            if plow.endswith(".esl") or (rfl & 0x00000200):
                                                db.setdefault(f"esl:{local12}", fb_name)
                                r_pos += 24 + rsz
                            pos += gsz
                        else:
                            pos += 24 + gsz
                    if pending_tplts:
                        unresolved = list(pending_tplts)
                        for _pass in range(3):
                            if not unresolved:
                                break
                            next_unresolved: list[tuple[int, int, int, int, str]] = []
                            progressed = False
                            for rfid, rfl, tplt_fid, local24, edid_s in unresolved:
                                t_low24 = tplt_fid & 0x00FFFFFF
                                cand = (
                                    local_npc_names.get(tplt_fid, "")
                                    or _NPC_EXACT_DB.get(str(tplt_fid), "")
                                    or _NPC_EXACT_DB.get(str(t_low24), "")
                                    or db.get(str(t_low24), "")
                                    or db.get(str(tplt_fid), "")
                                )
                                if cand:
                                    clean_c = _sanitize_actor_label(cand) or cand
                                    if clean_c not in ("Player", "Sole Survivor", "Único Superviviente"):
                                        local_npc_names[rfid] = clean_c
                                        _NPC_EXACT_DB.setdefault(str(local24), clean_c)
                                        if local24 >= 0x800:
                                            db.setdefault(str(local24), clean_c)
                                            db.setdefault(str(0x01000000 | local24), clean_c)
                                        if plow.endswith(".esl") or (rfl & 0x00000200):
                                            db.setdefault(f"esl:{rfid & 0x00000FFF}", clean_c)
                                        progressed = True
                                        continue
                                next_unresolved.append((rfid, rfl, tplt_fid, local24, edid_s))
                            unresolved = next_unresolved
                            if not progressed:
                                break
                        for rfid, rfl, _tplt_fid, local24, edid_s in unresolved:
                            fb_name = _sanitize_actor_label(_clean_edid_to_name(edid_s, pname))
                            if fb_name and fb_name not in ("Player", "Sole Survivor", "Único Superviviente") and local24 >= 0x800:
                                db.setdefault(str(local24), fb_name)
                                db.setdefault(str(0x01000000 | local24), fb_name)
            except Exception:
                continue


def build_or_load_forms_db() -> dict:
    global _FORMS_DB
    if _FORMS_DB is not None:
        return _FORMS_DB
    if CACHE_FILE.exists():
        _FORMS_DB = json.loads(CACHE_FILE.read_text(encoding="utf-8"))
    else:
        _FORMS_DB = {
            "0": "Desarmado",
            "20": "Único Superviviente",
            str(0x01000813): "Mono del Refugio 33",
            str(0x01000820): "Lucy MacLean",
        }
    _scan_mod_npcs_into_db(_FORMS_DB)
    return _FORMS_DB


def resolve_fid(fid: int | None, default: str = "") -> str:
    if not fid:
        return default
    db = build_or_load_forms_db()
    top_byte = (fid >> 24) & 0xFF
    if top_byte == 0:
        return db.get(str(fid), default)
    if top_byte == 0xFE:
        esl_hit = db.get(f"esl:{fid & 0x00000FFF}")
        if esl_hit:
            return esl_hit
    local24 = fid & 0x00FFFFFF
    norm_custom = 0x01000000 | local24
    return db.get(str(norm_custom), db.get(str(local24), default))


_FACTION_LABELS_ES = {
    "forged": "Forjado",
    "raider": "Saqueador",
    "gunner": "Artillero",
    "triggerman": "Triggerman",
    "coa": "Hijo del Átomo",
    "bos": "Soldado de la Hermandad del Acero",
    "synth": "Synth",
    "institute": "Agente del Instituto",
    "railroad": "Agente del Ferrocarril",
    "minutemen": "Minuteman",
    "scavenger": "Carroñero",
    "super_mutant": "Supermutante",
    "feral_ghoul": "Necrófago salvaje",
}


def resolve_npc_fid(fid: int | None) -> str:
    """Resuelve el FormID base de un NPC_ sin colisionar nunca con registros ARMO/RACE."""
    if not fid:
        return ""
    build_or_load_forms_db()
    u32 = int(fid) & 0xFFFFFFFF
    for key in (str(fid), str(u32)):
        if key in _NPC_EXACT_DB:
            return _NPC_EXACT_DB[key]
    mod_byte = (u32 >> 24) & 0xFF
    low24 = u32 & 0x00FFFFFF
    if mod_byte == 0xFE:
        low12 = u32 & 0x00000FFF
        if f"esl:{low12}" in _NPC_EXACT_DB:
            return _NPC_EXACT_DB[f"esl:{low12}"]
    if str(low24) in _NPC_EXACT_DB:
        return _NPC_EXACT_DB[str(low24)]
    return _sanitize_actor_label(resolve_fid(fid))


def _describe_actor_label(
    base_fid: int | None,
    race_fid: int | None = None,
    faction: str = "",
    power_armor: bool = False,
    weap_fid: int | None = None,
    hostile: bool = False,
    dead: bool = False,
) -> str:
    """Resuelve una etiqueta granular de PNJ/enemigo por nombre/TPLT -> facción Papyrus -> servoarmadura/arma, evitando 'Humano'."""
    base_name = resolve_npc_fid(base_fid)
    if base_name and base_name.lower() in ("human", "humano", "wastelander", "habitante del yermo"):
        base_name = ""
    if base_name:
        if power_armor and "servoarmadura" not in base_name.lower() and "power armor" not in base_name.lower():
            return f"{base_name} en servoarmadura"
        return base_name

    fac_tag = (faction or "").strip().lower()
    if fac_tag in _FACTION_LABELS_ES:
        lbl = _FACTION_LABELS_ES[fac_tag]
        if power_armor:
            return f"{lbl} en servoarmadura"
        return lbl

    race_name = _sanitize_actor_label(resolve_fid(race_fid))
    if race_name and race_name.lower() not in ("", "human", "humano"):
        if power_armor and "servoarmadura" not in race_name.lower() and "power armor" not in race_name.lower():
            return f"{race_name} en servoarmadura"
        return race_name

    if power_armor:
        return "enemigo en servoarmadura" if (hostile or dead) else "viajero en servoarmadura"

    weap_name = resolve_fid(weap_fid) if weap_fid else ""
    if weap_name and weap_name.lower() not in ("", "desarmado", "unarmed", "arma"):
        return f"enemigo armado con {weap_name}" if (hostile or dead) else f"viajero armado ({weap_name})"

    if hostile or dead:
        return "enemigo hostil"
    return "Habitante del Yermo"


def _format_radio_station(radio_on: bool, radio_freq: float) -> str:
    if not radio_on:
        return "Apagada"
    freq = radio_freq / 10.0 if radio_freq > 200.0 else radio_freq
    if abs(freq - 98.0) < 1.5:
        return "Radio Diamond City (Travis Miles)"
    if abs(freq - 91.0) < 1.5:
        return "Radio Clásica"
    if abs(freq - 84.0) < 1.5:
        return "Radio Libertad (Minutemen)"
    if abs(freq - 101.0) < 1.5:
        return "Radio Silver Shroud"
    return f"Radio del Pip-Boy ({freq:.1f} MHz)"


def _format_time_of_day(game_hour_str: str) -> str:
    try:
        hr = int(str(game_hour_str).split(":")[0])
    except (ValueError, IndexError):
        return "día"
    if 5 <= hr < 8:
        return "amanecer"
    if 8 <= hr < 12:
        return "mañana"
    if 12 <= hr < 17:
        return "tarde"
    if 17 <= hr < 20:
        return "atardecer"
    if 20 <= hr < 23:
        return "noche"
    return "madrugada"


def enrich_papyrus_snapshot(snapshot: dict) -> dict:
    """Enriquece el snapshot de Papyrus con descripciones de eventos en español."""
    global _LAST_LOCATION, _LAST_RAD_STORM
    if "loc_fid" not in snapshot and "weather_fid" not in snapshot:
        return snapshot

    snap = dict(snapshot)
    recent_events = list(snap.get("recent_events") or [])

    loc_name = (
        resolve_fid(snap.get("loc_fid"))
        or resolve_fid(snap.get("cell_fid"))
        or resolve_fid(snap.get("ws_fid"))
        or "Yermo de la Commonwealth"
    )
    if snap.get("interior") and "Interior" not in loc_name and "Vault" not in loc_name and "Refugio" not in loc_name:
        loc_name = f"{loc_name} (Interior)"
    snap["location_name"] = loc_name
    if loc_name and loc_name != _LAST_LOCATION:
        if _LAST_LOCATION:
            recent_events.append(f"Habéis entrado en {loc_name} (viniendo de {_LAST_LOCATION})")
        _LAST_LOCATION = loc_name

    if snap.get("interior"):
        weather_str = "Instalación interior"
        is_rad_storm = False
    else:
        w_fid = snap.get("weather_fid", 0)
        w_cls = snap.get("weather_class", 0)
        raw_w = resolve_fid(w_fid) or WEATHER_CLASS_NAMES.get(w_cls, "Cielo despejado")
        w_map = {
            "Clear Sky": "Cielo despejado",
            "Overcast Sky": "Cielo nublado",
            "Commonwealth Rain": "Lluvia en la Commonwealth",
            "Radioactive Fog": "Niebla radiactiva",
            "Radiation Storm": "Tormenta radiactiva",
        }
        weather_str = w_map.get(raw_w, raw_w)
        is_rad_storm = "Tormenta radiactiva" in weather_str or "Radiation Storm" in raw_w or "Glowing Sea" in loc_name
    snap["weather"] = weather_str

    if is_rad_storm and not _LAST_RAD_STORM:
        recent_events.append("¡Acaba de desatarse una tormenta radiactiva verde en la Commonwealth!")
        if snap.get("event") == "heartbeat":
            snap["event"] = "radiation_storm"
    _LAST_RAD_STORM = is_rad_storm

    player = dict(snap.get("player") or {})
    if "weapon_fid" in player:
        w_fid = player.get("weapon_fid", 0)
        player["weapon"] = resolve_fid(w_fid, "Desarmado" if w_fid == 0 else "Arma de fuego")
    if player.get("gear_fid"):
        gfid_p = player.get("gear_fid", 0)
        gkind_p = player.get("gear_kind") or "gear"
        default_pg = "un arma nueva" if gkind_p == "weapon" else ("un traje nuevo" if gkind_p == "armor" else "equipo nuevo")
        player["changed_gear"] = resolve_fid(gfid_p, default_pg)
        player["changed_gear_kind"] = gkind_p
    if player.get("pickup_fid"):
        pfid_p = player.get("pickup_fid", 0)
        pkind_p = player.get("pickup_kind") or "item"
        default_pk = "una revista de antes de la guerra" if pkind_p == "magazine" else ("un Cabezón de Vault-Tec" if pkind_p == "bobblehead" else "un objeto curioso")
        player["pickup_item"] = resolve_fid(pfid_p, default_pk)
        player["pickup_kind"] = pkind_p
    if player.get("dropped_fid"):
        dfid_p = player.get("dropped_fid", 0)
        dkind_p = player.get("dropped_kind") or "item"
        player["dropped_item"] = resolve_fid(dfid_p, "algo de equipo")
        player["dropped_kind"] = dkind_p
    if player.get("furn_fid"):
        ffid_p = player.get("furn_fid", 0)
        player["furniture_name"] = resolve_fid(ffid_p, "un asiento")
    if "in_power_armor" in player and "power_armor" not in player:
        player["power_armor"] = bool(player.get("in_power_armor"))
    snap["player"] = player

    comp = dict(snap.get("companion") or {})
    if "weapon_fid" in comp:
        cw_fid = comp.get("weapon_fid", 0)
        comp["weapon"] = resolve_fid(cw_fid, "Pistola de 10 mm" if cw_fid == 0 else "Arma de fuego")
    if "given_fid" in comp and comp.get("given_fid"):
        gfid = comp.get("given_fid", 0)
        gkind = comp.get("given_kind") or "item"
        default_g = "un arma nueva" if gkind == "weapon" else ("una armadura nueva" if gkind == "armor" else "equipo nuevo")
        comp["given_item"] = resolve_fid(gfid, default_g)
    snap["companion"] = comp

    nearby_raw = snap.get("nearby_raw") or []
    nearby_humans = []
    nearby_animals = []
    nearby_companions = []
    combat_enemies = []
    nearby_corpses = []

    for item in nearby_raw:
        raw_bfid = item.get("base_fid")
        race_name = _sanitize_actor_label(resolve_fid(item.get("race_fid")))
        teammate = bool(item.get("teammate", False))
        dist_m = round(float(item.get("dist_m", 5.0)), 1)
        dead = bool(item.get("dead", False))
        hostile = bool(item.get("hostile", False))
        in_combat = bool(item.get("in_combat", False))
        name = _describe_actor_label(
            raw_bfid,
            item.get("race_fid"),
            faction=str(item.get("faction") or ""),
            power_armor=bool(item.get("power_armor", False)),
            weap_fid=item.get("weap_fid", 0),
            hostile=(hostile or in_combat),
            dead=dead,
        )
        if name in ("Lucy MacLean", "Player", "Sole Survivor", "Único Superviviente"):
            continue

        low_check = f"{name} {race_name}".lower()
        is_animal = any(k in low_check for k in ANIMAL_KEYWORDS)
        is_companion = (not dead and not hostile) and (
            teammate
            or any(ck in low_check for ck in KNOWN_COMPANION_KEYWORDS)
            or (raw_bfid and ((raw_bfid >> 24) & 0xFF) > 0 and dist_m <= 18.0)
        )
        if is_companion and name not in nearby_companions:
            nearby_companions.append(name)

        if dead:
            nearby_corpses.append(f"{name} ({dist_m}m)")
        elif hostile or in_combat:
            combat_enemies.append(f"{name} ({dist_m}m)")

        if is_animal:
            nearby_animals.append({"kind": f"{name} (compañero)" if is_companion else name, "distance_m": dist_m, "dead": dead})
        else:
            disp = "muerto" if dead else ("hostil" if hostile else ("compañero/aliado" if is_companion else "neutral"))
            nearby_humans.append({"kind": name, "distance_m": dist_m, "dead": dead, "disposition": disp, "teammate": is_companion})

    if nearby_companions and not snap.get("nearby_companions"):
        snap["nearby_companions"] = nearby_companions
    if nearby_humans and not snap.get("nearby_humans"):
        snap["nearby_humans"] = nearby_humans
    if nearby_animals and not snap.get("nearby_animals"):
        snap["nearby_animals"] = nearby_animals
    if combat_enemies and not snap.get("combat_enemies"):
        snap["combat_enemies"] = combat_enemies
    if nearby_corpses:
        snap["nearby_corpses"] = nearby_corpses

    time_str = str(snap.get("game_hour", "12:00"))
    time_of_day = _format_time_of_day(time_str)
    try:
        hour_int = int(time_str.split(":")[0])
    except (ValueError, IndexError):
        hour_int = 12
    raw_light = snap.get("light_level")
    light_val = 75 if raw_light is None else int(raw_light)
    is_interior = bool(snap.get("interior", False))
    is_daytime_outdoor = (not is_interior) and (7 <= hour_int < 19)
    if is_daytime_outdoor:
        if light_val < 25:
            lighting_desc = f"zona a la sombra (luz diurna {light_val}/100)"
        elif light_val <= 55:
            lighting_desc = f"luz parcialmente sombreada (luz {light_val}/100)"
        else:
            lighting_desc = f"plena luz del día (luz {light_val}/100)"
    elif is_interior:
        if light_val < 8:
            lighting_desc = f"interior muy tenue / en sombras (luz {light_val}/100)"
        elif light_val < 30:
            lighting_desc = f"interior en penumbra / con sombras (luz {light_val}/100)"
        elif light_val <= 60:
            lighting_desc = f"interior con luz moderada (luz {light_val}/100)"
        else:
            lighting_desc = f"interior bien iluminado (luz {light_val}/100)"
    else:
        if light_val < 25:
            lighting_desc = f"oscuridad casi total / sombras densas (luz {light_val}/100)"
        elif light_val <= 55:
            lighting_desc = f"penumbra / poca luz (luz {light_val}/100)"
        else:
            lighting_desc = f"bien iluminado (luz {light_val}/100)"

    radio_on = bool(snap.get("radio_on", False))
    radio_freq = float(snap.get("radio_freq", 0.0) or 0.0)
    radio_station = _format_radio_station(radio_on, radio_freq)
    loc_cleared = bool(snap.get("loc_cleared", False))

    snap["world"] = {
        "location": loc_name,
        "weather": weather_str,
        "time": time_str,
        "time_of_day": time_of_day,
        "interior": bool(snap.get("interior", False)),
        "lighting": lighting_desc,
        "location_cleared": loc_cleared,
        "radio_station": radio_station,
    }

    ev = snap.get("event", "heartbeat")
    weap_name = player.get("weapon", "arma")
    if ev == "what_do_you_think":
        snap["event"] = "hotkey"
        snap["hotkey"] = "what_do_you_think"
        recent_events.append(
            f"El Único Superviviente se gira hacia ti en {loc_name} ({weather_str}, armado con {weap_name}) y te pregunta qué opinas ahora mismo."
        )
    elif ev == "wait_here":
        snap["event"] = "hotkey"
        snap["hotkey"] = "wait_here"
        recent_events.append(f"El Único Superviviente te pide que esperes aquí en {loc_name} y vigiles.")
    elif ev == "follow_me":
        snap["event"] = "hotkey"
        snap["hotkey"] = "follow_me"
        recent_events.append(f"El Único Superviviente te hace una señal para que vuelvas a seguirle por {loc_name}.")
    elif ev == "campfire":
        recent_events.append(
            f"Descansando un momento en {loc_name}. El Único Superviviente te pide que cuentes una historia sobre el Refugio 33, tu padre Hank, El Necrófago, Maximus o los secretos de Vault-Tec."
        )
    elif ev == "summoned":
        recent_events.append(
            f"Acabas de unirte al Único Superviviente del Refugio 111 en {loc_name} ({weather_str}). ¡Salúdale con alegría!"
        )
    elif ev == "combat_start":
        enemies_str = ", ".join(combat_enemies) if combat_enemies else "criaturas hostiles del Yermo"
        recent_events.append(f"¡Acaba de empezar un combate en {loc_name} contra {enemies_str}!")
    elif ev == "combat_taunt":
        enemies_str = ", ".join(combat_enemies) if combat_enemies else "enemigos hostiles sin identificar"
        target_enemy = combat_enemies[0].split(" (")[0] if combat_enemies else "enemigo hostil"
        snap["taunt_target"] = target_enemy
        if target_enemy == "enemigo hostil":
            recent_events.append(
                f"¡Tiroteo activo en {loc_name} contra enemigos sin identificar! ¡Lanza una provocación genérica SIN inventar facción ni especie!"
            )
        else:
            recent_events.append(
                f"¡Tiroteo activo en {loc_name} contra {enemies_str}! ¡Lanza una advertencia o provocación en personaje contra {target_enemy}!"
            )
    elif ev == "combat_kill":
        killed_fid = snap.get("killed_fid", 0)
        killed_race_fid = snap.get("killed_race_fid", 0)
        killed_fac = str(snap.get("killed_faction") or "")
        killed_pa = bool(snap.get("killed_pa", False))
        killed_wfid = snap.get("killed_weap_fid", 0)
        killed_from_fid = (
            _describe_actor_label(
                killed_fid,
                killed_race_fid,
                faction=killed_fac,
                power_armor=killed_pa,
                weap_fid=killed_wfid,
                hostile=True,
                dead=True,
            )
            if (killed_fid or killed_race_fid or killed_fac or killed_pa or killed_wfid)
            else ""
        )
        dead_names = [h["kind"] for h in nearby_humans if h.get("dead")] + [a["kind"] for a in nearby_animals if a.get("dead")]
        killed_target = killed_from_fid or (dead_names[0] if dead_names else (combat_enemies[0].split(" (")[0] if combat_enemies else "un enemigo hostil"))
        snap["killed_enemy"] = killed_target
        killer_role = str(snap.get("killer_role") or "player").strip().lower()
        snap["killer_role"] = killer_role
        if killer_role == "lucy":
            snap["killer_name"] = "Lucy"
            recent_events.append(
                f"¡TÚ MISMA (Lucy MacLean) acabas de abatir a {killed_target} en {loc_name}! ¡Celebra tu puntería del Refugio 33!"
            )
        elif killer_role == "ally":
            ally_name = resolve_fid(snap.get("killer_fid"), "") or "tu compañero"
            snap["killer_name"] = ally_name
            recent_events.append(
                f"¡{ally_name} acaba de abatir a {killed_target} en {loc_name}! Felicita a {ally_name}."
            )
        else:
            snap["killer_name"] = personas.player_name()
            recent_events.append(
                f"¡El Único Superviviente acaba de abatir a {killed_target} en {loc_name} (usando {weap_name})! ¡Celebra el derribo!"
            )
    elif ev == "combat_end":
        recent_events.append(f"¡El combate en {loc_name} acaba de terminar y todos los hostiles han sido neutralizados! ¡Expresa alivio o celebra la victoria!")
    elif ev == "companion_hurt":
        recent_events.append(f"¡Estás gravemente herida durante el combate en {loc_name}!")
    elif ev == "companion_recovered":
        recent_events.append(f"Te acabas de recuperar y volver a poner en pie en {loc_name}.")
    elif ev == "player_hurt":
        recent_events.append(
            f"¡El Único Superviviente acaba de recibir mucho daño (salud al {player.get('hp', 35)}%) en {loc_name}! Avísale con preocupación genuina de moradora del Refugio 33."
        )
    elif ev == "companion_item_given":
        given_name = comp.get("given_item") or comp.get("weapon") or "un arma nueva"
        given_kind = comp.get("given_kind") or "equipo"
        recent_events.append(
            f"¡El Único Superviviente te acaba de entregar o hacer equipar '{given_name}' ({given_kind}) en {loc_name}! Reacciona directamente al recibir o llevar '{given_name}' como Lucy MacLean."
        )
    elif ev == "player_pickup":
        pk_name = player.get("pickup_item") or "una revista de antes de la guerra"
        pk_kind = player.get("pickup_kind") or "objeto"
        recent_events.append(
            f"¡El Único Superviviente acaba de recoger '{pk_name}' ({pk_kind}) en {loc_name}! Haz un comentario entusiasta del Refugio 33 sobre '{pk_name}'."
        )
    elif ev == "player_gear_changed":
        cg_name = player.get("changed_gear") or weap_name
        cg_kind = player.get("changed_gear_kind") or "equipo"
        recent_events.append(
            f"¡El Único Superviviente acaba de cambiar su {cg_kind} y equiparse '{cg_name}' en {loc_name}! Comenta el cambio a '{cg_name}'."
        )
    elif ev == "player_swimming":
        recent_events.append(
            f"¡El Único Superviviente acaba de meterse a nadar en el agua radiactiva de la Commonwealth en {loc_name}! Reacciona como moradora del Refugio 33 a nadar en agua turbia e irradiada."
        )
    elif ev == "player_rads":
        rads_val = player.get("rads", 50)
        recent_events.append(
            f"¡El contador Geiger del Pip-Boy no para de pitar! El Único Superviviente está recibiendo radiación ({rads_val} rads) en {loc_name}. Avísale sobre la radiación y sugiere RadAway."
        )
    elif ev == "player_drop_item":
        dr_name = player.get("dropped_item") or "un objeto"
        dr_kind = player.get("dropped_kind") or "objeto"
        recent_events.append(
            f"¡El Único Superviviente acaba de tirar o soltar '{dr_name}' ({dr_kind}) al suelo en {loc_name}! Haz un comentario del Refugio 33 sobre haber soltado '{dr_name}'."
        )
    elif ev == "player_lockpicking":
        recent_events.append(
            f"¡El Único Superviviente acaba de forzar una cerradura con éxito en {loc_name}! Haz un comentario admirado del Refugio 33 sobre su habilidad con las cerraduras."
        )
    elif ev == "player_hacking":
        recent_events.append(
            f"¡El Único Superviviente acaba de hackear un terminal informático en {loc_name}! Reacciona con curiosidad por los archivos de antes de la guerra o de Vault-Tec que pueda guardar ese terminal."
        )
    elif ev == "player_workbench_modding":
        furn_name = player.get("furniture_name") or "un banco de trabajo"
        recent_events.append(
            f"¡El Único Superviviente acaba de fabricar o modificar equipo en {furn_name} en {loc_name}! Elogia su destreza de ingeniería y taller."
        )
    elif ev == "player_sit_furniture":
        furn_name = player.get("furniture_name") or "una silla"
        furn_low = furn_name.lower()
        if any(w in furn_low for w in ("banco", "central", "taller", "estación", "química", "cocina", "servoarmadura", "armaduras", "armas", "workbench", "station")):
            snap["event"] = "player_workbench_modding"
            recent_events.append(
                f"¡El Único Superviviente se acaba de poner a usar {furn_name} en {loc_name} para modificar o fabricar equipo! Comenta el trabajo en {furn_name}."
            )
        elif "terminal" in furn_low:
            snap["event"] = "player_hacking"
            recent_events.append(
                f"¡El Único Superviviente está accediendo a {furn_name} en {loc_name}! Comenta la búsqueda de archivos en ese terminal."
            )
        else:
            recent_events.append(
                f"El Único Superviviente se acaba de sentar en {furn_name} en {loc_name} para tomarse un respiro. Haz un comentario cálido sobre descansar un momento."
            )
    elif ev == "player_get_up":
        furn_name = player.get("furniture_name") or "su asiento"
        recent_events.append(
            f"El Único Superviviente se acaba de levantar de {furn_name} en {loc_name}, listo para volver a ponerse en marcha."
        )
    elif ev == "player_sleep":
        hrs = player.get("sleep_hours") or 6
        furn_name = player.get("furniture_name") or "una cama"
        recent_events.append(
            f"¡El Único Superviviente se acaba de despertar tras dormir {hrs} hora(s) en {furn_name} en {loc_name}! Salúdale con alegría al despertar."
        )
    elif ev == "player_wait":
        hrs = player.get("sleep_hours") or 3
        recent_events.append(
            f"¡El Único Superviviente acaba de esperar {hrs} hora(s) en {loc_name}! Comenta la espera y el volver a ponerse en marcha."
        )
    elif ev == "v111_greeting":
        recent_events.append(
            f"¡Acabas de ver al Único Superviviente salir del Refugio 111 en {loc_name}! ¡Salúdale con alegría como Lucy MacLean del Refugio 33!"
        )
    elif ev == "recruited":
        recent_events.append(
            f"¡El Único Superviviente te acaba de invitar a viajar con él como compañera por la Commonwealth! ¡Acepta con entusiasmo!"
        )
    elif ev in ("recruit_declined", "dismissed"):
        recent_events.append(
            f"El Único Superviviente te ha pedido que le esperes en tu campamento en la explanada exterior del Refugio 111."
        )
    elif ev == "story_intro":
        recent_events.append(
            f"Resume brevemente tu viaje desde el Refugio 33 en Santa Mónica buscando a tu padre Hank, sobreviviendo al Necrófago y Maximus, hasta el Refugio 111."
        )
    elif ev in ("affinity_like", "affinity_love"):
        recent_events.append(
            f"¡El Único Superviviente acaba de hacer algo constructivo, noble o útil en {loc_name} siguiendo la Regla de Oro!"
        )
    elif ev in ("affinity_dislike", "affinity_hate"):
        recent_events.append(
            f"¡El Único Superviviente acaba de hacer algo deshonesto o cruel en {loc_name} que vulnera las normas del Refugio 33 y la Regla de Oro!"
        )
    elif ev == "affinity_max_perk":
        recent_events.append(
            f"¡Has alcanzado la afinidad máxima (1000/1000) con el Único Superviviente y le otorgas el extra 'La Regla de Oro (Refugio 33)'!"
        )
    elif ev == "player_sneak_start":
        recent_events.append(
            f"¡El Único Superviviente se acaba de agachar en sigilo en {loc_name} ({lighting_desc})! Susurra un comentario prudente en voz baja."
        )
    elif ev == "player_power_armor_change":
        if player.get("power_armor"):
            recent_events.append(
                f"¡El Único Superviviente acaba de subirse a una Servoarmadura pesada en {loc_name}! Comenta el blindaje prebélico."
            )
        else:
            recent_events.append(
                f"¡El Único Superviviente acaba de salir de su Servoarmadura en {loc_name}! Comenta el volver a caminar sin armadura pesada."
            )
    elif ev == "player_overencumbered":
        recent_events.append(
            f"El Único Superviviente va sobrecargado por llevar demasiado peso en {loc_name}. Bromea con cariño sobre tanta chatarra."
        )
    elif ev == "player_trespassing":
        recent_events.append(
            f"¡Estáis allanando una zona restringida en {loc_name}! Haz un comentario nervioso pero leal en voz baja."
        )
    elif ev == "player_radio_changed":
        if radio_on:
            recent_events.append(
                f"¡El Único Superviviente acaba de sintonizar {radio_station} en el Pip-Boy en {loc_name}! Comenta la música o emisora."
            )
        else:
            recent_events.append(
                f"El Único Superviviente acaba de apagar la radio del Pip-Boy en {loc_name} para escuchar mejor el entorno."
            )
    elif ev == "location_arrived":
        recent_events.append(
            f"¡Acabáis de llegar a {loc_name} ({weather_str}, {lighting_desc})! Comenta qué te parece este lugar."
        )
    elif ev == "location_cleared":
        recent_events.append(
            f"¡Acabáis de despejar todas las amenazas de {loc_name} (Zona despejada)! Celebra haber asegurado el lugar."
        )
    elif ev == "weather_changed":
        recent_events.append(
            f"¡El clima en {loc_name} acaba de cambiar a {weather_str}! Reacciona como alguien criada bajo tierra en el Refugio 33."
        )
    elif ev == "environment_shift":
        shift_kind = str(snap.get("env_shift_kind") or "").strip().lower()
        if shift_kind == "darkness":
            if is_interior:
                recent_events.append(
                    f"Habéis entrado en una zona más sombría dentro de {loc_name} ({lighting_desc}). Haz un comentario atento del ambiente sin exagerar oscuridad total."
                )
            else:
                recent_events.append(
                    f"Acabáis de adentraros en una zona muy oscura en {loc_name} ({lighting_desc}). Haz un comentario alerta."
                )
        else:
            recent_events.append(
                f"La luz y la hora del día acaban de cambiar en {loc_name} ({lighting_desc}, {weather_str}). Comenta el cambio de ambiente."
            )
    elif ev == "player_fall_damage":
        recent_events.append(
            f"¡El Único Superviviente acaba de sufrir una dura caída en {loc_name}! Reacciona con susto y preocupación cálida."
        )
    elif ev == "player_vertibird":
        recent_events.append(
            f"¡El Único Superviviente y tú acabáis de subir a un Vertibird en {loc_name}! Reacciona con asombro a volar por la Commonwealth."
        )
    elif ev == "player_crippled":
        recent_events.append(
            f"¡El Único Superviviente acaba de sufrir una fractura grave en combate en {loc_name}! Avísale con urgencia para que use un estimulante."
        )
    elif not recent_events:
        recent_events.append(
            f"Caminando por {loc_name} ({weather_str}, {lighting_desc}) junto al Único Superviviente (que lleva {weap_name})."
        )

    p_name = personas.player_name()
    if p_name.strip().lower() not in ("", "morador del refugio", "único superviviente", "vault dweller", "sole survivor"):
        recent_events = [re.sub(r"\b(El Único Superviviente|Único Superviviente)\b", p_name, ev_txt) for ev_txt in recent_events]

    snap["recent_events"] = recent_events[-5:]
    return snap
