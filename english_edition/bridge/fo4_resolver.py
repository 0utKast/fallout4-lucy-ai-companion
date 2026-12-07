"""Fallout 4 FormID Resolver for Vanilla (Non-F4SE) Papyrus Snapshots.

Extracts and caches English display names and EditorIDs for LCTN, CELL, WRLD,
WTHR, WEAP, NPC_, and RACE records from Fallout4.esm + Fallout4_en.STRINGS,
and enriches raw Papyrus FormID snapshots into rich human-readable snapshots.
"""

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
    "brahmin",
    "radroach",
    "mole rat",
    "molerat",
    "radscorpion",
    "deathclaw",
    "mirelurk",
    "yao guai",
    "bloatfly",
    "bloodbug",
    "stingwing",
    "radstag",
    "cat",
    "mutant hound",
    "fev hound",
    "gorilla",
)

WEATHER_CLASS_NAMES = {
    -1: "Clear Commonwealth Sky",
    0: "Clear & Sunny Sky",
    1: "Overcast Wasteland Sky",
    2: "Radioactive Rain",
    3: "Dusty Overcast Sky",
}

_FORMS_DB: dict | None = None
_LAST_LOCATION: str = ""
_LAST_RAD_STORM: bool = False


def _clean_edid_to_name(edid: str, plugin_name: str = "") -> str:
    low_e = (edid or "").lower()
    low_p = (plugin_name or "").lower()
    if "heather" in low_e or "heather" in low_p:
        return "Heather Casdin"
    if "companionivy" in low_p or low_e.startswith("ivy") or "companionivy" in low_e:
        return "Ivy (Companion)"
    if "piper" in low_e:
        return "Piper Wright"
    if "ellen" in low_p or low_e.startswith("ellen"):
        return "Ellen"
    if "darlene" in low_p or low_e.startswith("darlene"):
        return "Darlene"
    if "dlc01ada" in low_e or low_e == "ada":
        return "Ada"
    if "longfellow" in low_e:
        return "Old Longfellow"
    if "dlc04gage" in low_e or "portergage" in low_e:
        return "Porter Gage"
    cleaned = re.sub(r"^(NPC_|Enc|Comp|Companion|DLC0[1-6]_?)", "", edid or "").strip(" _-")
    cleaned = re.sub(r"([a-z])([A-Z])", r"\1 \2", cleaned)
    return cleaned if len(cleaned) >= 3 else ""


def _scan_mod_npcs_into_db(db: dict) -> None:
    """Scans installed .esp/.esm/.esl files in Fallout 4 Data for NPC_ records (such as Heather Casdin,
    Companion Ivy, DLC companions, and custom followers) in <15ms by jumping directly to top-level NPC_ GRUPs."""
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
                                    sp = 0
                                    nb = len(rbody)
                                    while sp + 6 <= nb:
                                        st = rbody[sp : sp + 4]
                                        ss = struct.unpack_from("<H", rbody, sp + 4)[0]
                                        if st == b"EDID" and ss > 1:
                                            edid_s = rbody[sp + 6 : sp + 6 + ss].rstrip(b"\x00").decode("utf-8", errors="ignore").strip()
                                        elif st == b"FULL" and ss > 4:
                                            cand_f = rbody[sp + 6 : sp + 6 + ss].rstrip(b"\x00").decode("utf-8", errors="ignore").strip()
                                            if len(cand_f) >= 2 and any(c.isalpha() for c in cand_f):
                                                full_s = cand_f
                                        sp += 6 + ss
                                    best_name = full_s or _clean_edid_to_name(edid_s, pname)
                                    if best_name and best_name not in ("Player", "Sole Survivor"):
                                        local24 = rfid & 0x00FFFFFF
                                        local12 = rfid & 0x00000FFF
                                        if local24 >= 0x800:
                                            db.setdefault(str(local24), best_name)
                                            db.setdefault(str(0x01000000 | local24), best_name)
                                        if plow.endswith(".esl") or (rfl & 0x00000200):
                                            db.setdefault(f"esl:{local12}", best_name)
                                r_pos += 24 + rsz
                            pos += gsz
                        else:
                            pos += 24 + gsz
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
            "0": "Unarmed",
            "20": "Sole Survivor",
            str(0x01000813): "Vault 33 Jumpsuit",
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


def _format_radio_station(radio_on: bool, radio_freq: float) -> str:
    if not radio_on:
        return "Off"
    freq = radio_freq / 10.0 if radio_freq > 200.0 else radio_freq
    if abs(freq - 98.0) < 1.5:
        return "Diamond City Radio (Travis Miles)"
    if abs(freq - 91.0) < 1.5:
        return "Classical Radio"
    if abs(freq - 84.0) < 1.5:
        return "Radio Freedom (Minutemen)"
    if abs(freq - 101.0) < 1.5:
        return "Silver Shroud Radio"
    return f"Pip-Boy Radio ({freq:.1f} MHz)"


def _format_time_of_day(game_hour_str: str) -> str:
    try:
        hr = int(str(game_hour_str).split(":")[0])
    except (ValueError, IndexError):
        return "daytime"
    if 5 <= hr < 8:
        return "early morning (dawn)"
    if 8 <= hr < 12:
        return "morning"
    if 12 <= hr < 17:
        return "afternoon"
    if 17 <= hr < 20:
        return "evening (dusk)"
    if 20 <= hr < 23:
        return "night"
    return "late night"


def enrich_papyrus_snapshot(snapshot: dict) -> dict:
    """Enriches a raw Papyrus FormID snapshot into a full human-readable snapshot."""
    global _LAST_LOCATION, _LAST_RAD_STORM
    if "loc_fid" not in snapshot and "weather_fid" not in snapshot:
        return snapshot

    snap = dict(snapshot)
    recent_events = list(snap.get("recent_events") or [])

    # 1. Location & Worldspace
    loc_name = (
        resolve_fid(snap.get("loc_fid"))
        or resolve_fid(snap.get("cell_fid"))
        or resolve_fid(snap.get("ws_fid"))
        or "Commonwealth Wasteland"
    )
    if snap.get("interior") and "Interior" not in loc_name and "Vault" not in loc_name:
        loc_name = f"{loc_name} (Interior)"
    snap["location_name"] = loc_name
    if loc_name and loc_name != _LAST_LOCATION:
        if _LAST_LOCATION:
            recent_events.append(f"Entered {loc_name} (from {_LAST_LOCATION})")
        _LAST_LOCATION = loc_name

    # 2. Weather & Radiation Storm detection
    if snap.get("interior"):
        weather_str = "Indoor Facility"
        is_rad_storm = False
    else:
        w_fid = snap.get("weather_fid", 0)
        w_cls = snap.get("weather_class", 0)
        weather_str = resolve_fid(w_fid) or WEATHER_CLASS_NAMES.get(w_cls, "Clear Sky")
        is_rad_storm = "Radiation Storm" in weather_str or "Glowing Sea" in loc_name
    snap["weather"] = weather_str

    if is_rad_storm and not _LAST_RAD_STORM:
        recent_events.append("A green Commonwealth Radiation Storm just rolled in!")
        if snap.get("event") == "heartbeat":
            snap["event"] = "radiation_storm"
    _LAST_RAD_STORM = is_rad_storm

    # 3. Player & Companion weapon, pickup, gear & given item stats
    player = dict(snap.get("player") or {})
    if "weapon_fid" in player:
        w_fid = player.get("weapon_fid", 0)
        player["weapon"] = resolve_fid(w_fid, "Unarmed" if w_fid == 0 else "Firearm")
    if player.get("gear_fid"):
        gfid_p = player.get("gear_fid", 0)
        gkind_p = player.get("gear_kind") or "gear"
        default_pg = "a new weapon" if gkind_p == "weapon" else ("a new outfit" if gkind_p == "armor" else "new gear")
        player["changed_gear"] = resolve_fid(gfid_p, default_pg)
        player["changed_gear_kind"] = gkind_p
    if player.get("pickup_fid"):
        pfid_p = player.get("pickup_fid", 0)
        pkind_p = player.get("pickup_kind") or "item"
        default_pk = "a pre-war magazine" if pkind_p == "magazine" else ("a Vault-Tec Bobblehead" if pkind_p == "bobblehead" else "a salvage item")
        player["pickup_item"] = resolve_fid(pfid_p, default_pk)
        player["pickup_kind"] = pkind_p
    if player.get("dropped_fid"):
        dfid_p = player.get("dropped_fid", 0)
        dkind_p = player.get("dropped_kind") or "item"
        player["dropped_item"] = resolve_fid(dfid_p, "some gear")
        player["dropped_kind"] = dkind_p
    if player.get("furn_fid"):
        ffid_p = player.get("furn_fid", 0)
        player["furniture_name"] = resolve_fid(ffid_p, "furniture")
    if "in_power_armor" in player and "power_armor" not in player:
        player["power_armor"] = bool(player.get("in_power_armor"))
    snap["player"] = player

    comp = dict(snap.get("companion") or {})
    if "weapon_fid" in comp:
        cw_fid = comp.get("weapon_fid", 0)
        comp["weapon"] = resolve_fid(cw_fid, "10mm Pistol" if cw_fid == 0 else "Firearm")
    if "given_fid" in comp and comp.get("given_fid"):
        gfid = comp.get("given_fid", 0)
        gkind = comp.get("given_kind") or "item"
        default_g = "a new weapon" if gkind == "weapon" else ("new armor" if gkind == "armor" else "new gear")
        comp["given_item"] = resolve_fid(gfid, default_g)
    snap["companion"] = comp

    # 4. Nearby actors, companions, humans, animals, corpses & combat enemies
    nearby_raw = snap.get("nearby_raw") or []
    nearby_humans = []
    nearby_animals = []
    nearby_companions = []
    nearby_corpses = []
    combat_enemies = []

    for item in nearby_raw:
        raw_bfid = item.get("base_fid")
        base_name = resolve_fid(raw_bfid)
        race_name = resolve_fid(item.get("race_fid"))
        teammate = bool(item.get("teammate", False))
        if not base_name and raw_bfid and ((raw_bfid >> 24) & 0xFF) > 0:
            base_name = "Custom Companion" if teammate else "Traveling Companion"
        name = base_name or race_name or "Wastelander"
        if name in ("Lucy MacLean", "Player", "Sole Survivor"):
            continue
        dist_m = round(float(item.get("dist_m", 5.0)), 1)
        dead = bool(item.get("dead", False))
        hostile = bool(item.get("hostile", False))
        in_combat = bool(item.get("in_combat", False))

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

        if (hostile or in_combat) and not dead:
            combat_enemies.append(f"{name} ({dist_m}m)")

        if is_animal:
            nearby_animals.append(
                {
                    "kind": f"{name} (companion)" if is_companion else name,
                    "distance_m": dist_m,
                    "dead": dead,
                }
            )
        else:
            disp = "dead" if dead else ("hostile" if hostile else ("companion/teammate" if is_companion else "friendly/neutral"))
            nearby_humans.append(
                {
                    "kind": name,
                    "distance_m": dist_m,
                    "dead": dead,
                    "disposition": disp,
                    "teammate": is_companion,
                }
            )

    if nearby_companions and not snap.get("nearby_companions"):
        snap["nearby_companions"] = nearby_companions
    if nearby_humans and not snap.get("nearby_humans"):
        snap["nearby_humans"] = nearby_humans
    if nearby_animals and not snap.get("nearby_animals"):
        snap["nearby_animals"] = nearby_animals
    if nearby_corpses:
        snap["nearby_corpses"] = nearby_corpses
    if combat_enemies and not snap.get("combat_enemies"):
        snap["combat_enemies"] = combat_enemies

    raw_light = snap.get("light_level")
    light_val = 75 if raw_light is None else int(raw_light)
    if light_val < 20:
        lighting_desc = f"pitch dark / deep shadows (light {light_val}/100)"
    elif light_val < 50:
        lighting_desc = f"dimly lit (light {light_val}/100)"
    else:
        lighting_desc = f"well-lit (light {light_val}/100)"
    radio_on = bool(snap.get("radio_on", False))
    radio_freq = float(snap.get("radio_freq") or 0.0)
    radio_station = _format_radio_station(radio_on, radio_freq)
    loc_cleared = bool(snap.get("loc_cleared", False))
    time_str = str(snap.get("game_hour", "12:00") or "12:00")
    time_of_day = _format_time_of_day(time_str)

    snap["world"] = {
        "location": loc_name,
        "weather": weather_str,
        "time": time_str,
        "time_of_day": time_of_day,
        "interior": bool(snap.get("interior", False)),
        "lighting": lighting_desc,
        "location_cleared": loc_cleared,
        "radio_on": radio_on,
        "radio_station": radio_station,
    }

    ev = snap.get("event", "heartbeat")
    weap_name = player.get("weapon", "weapon")
    if ev == "what_do_you_think":
        snap["event"] = "hotkey"
        snap["hotkey"] = "what_do_you_think"
        recent_events.append(
            f"The Sole Survivor turns to you at {loc_name} ({weather_str}, {lighting_desc}, armed with {weap_name}) and asks what you think right now."
        )
    elif ev == "wait_here":
        snap["event"] = "hotkey"
        snap["hotkey"] = "wait_here"
        recent_events.append(
            f"The Sole Survivor asks you to wait here at {loc_name} and keep watch."
        )
    elif ev == "follow_me":
        snap["event"] = "hotkey"
        snap["hotkey"] = "follow_me"
        recent_events.append(
            f"The Sole Survivor signals for you to follow them again through {loc_name}."
        )
    elif ev == "campfire":
        recent_events.append(
            f"Taking a breather at {loc_name}. The Sole Survivor asks you to tell a story about Vault 33, your dad Hank, The Ghoul, Maximus, or Vault-Tec lore."
        )
    elif ev == "summoned":
        recent_events.append(
            f"You just joined the Sole Survivor of Vault 111 at {loc_name} ({weather_str}). Greet them warmly!"
        )
    elif ev == "combat_start":
        enemies_str = ", ".join(combat_enemies) if combat_enemies else "hostile Wasteland creatures"
        recent_events.append(
            f"Combat just started at {loc_name} against {enemies_str}!"
        )
    elif ev == "combat_taunt":
        enemies_str = ", ".join(combat_enemies) if combat_enemies else "hostile enemies"
        recent_events.append(
            f"Active firefight in progress at {loc_name} against {enemies_str}! Call out an in-character Vault 33 combat taunt or warning!"
        )
    elif ev == "combat_kill":
        dead_names = [h["kind"] for h in nearby_humans if h.get("dead")] + [a["kind"] for a in nearby_animals if a.get("dead")]
        killed_fid_name = resolve_fid(snap.get("killed_fid")) or resolve_fid(snap.get("killed_race_fid"))
        killed_target = (
            killed_fid_name
            or (dead_names[0] if dead_names else "")
            or (combat_enemies[0].split(" (")[0] if combat_enemies else "")
            or "a hostile enemy"
        )
        snap["killed_enemy"] = killed_target
        killer_role = str(snap.get("killer_role") or "player").strip().lower()
        snap["killer_role"] = killer_role
        if killer_role == "lucy":
            snap["killer_name"] = "Lucy"
            recent_events.append(
                f"You just personally took down {killed_target} at {loc_name}! React to your own takedown in character!"
            )
        elif killer_role == "ally":
            ally_name = resolve_fid(snap.get("killer_fid"), "") or "your ally"
            snap["killer_name"] = ally_name
            recent_events.append(
                f"Our companion {ally_name} just dropped {killed_target} at {loc_name}! Praise {ally_name} warmly!"
            )
        else:
            snap["killer_name"] = personas.player_name()
            recent_events.append(
                f"The Sole Survivor just took down {killed_target} at {loc_name} (using {weap_name})! Celebrate the takedown!"
            )
    elif ev == "combat_end":
        recent_events.append(
            f"The fight at {loc_name} just ended and all hostiles are neutralized! Express relief or celebrate victory!"
        )
    elif ev == "companion_hurt":
        recent_events.append(
            f"You are badly hurt and bleeding out during the fight at {loc_name}!"
        )
    elif ev == "companion_recovered":
        recent_events.append(
            f"You just recovered and got back on your feet at {loc_name}."
        )
    elif ev == "player_hurt":
        recent_events.append(
            f"The Sole Survivor just took heavy damage (HP down to {player.get('hp', 35)}%) at {loc_name}! Call out to them with genuine Vault 33 concern."
        )
    elif ev == "companion_item_given":
        given_name = comp.get("given_item") or comp.get("weapon") or "a new weapon"
        given_kind = comp.get("given_kind") or "gear"
        recent_events.append(
            f"The Sole Survivor just handed you or had you equip '{given_name}' ({given_kind}) at {loc_name}! React directly to receiving or wearing '{given_name}' in character as Lucy MacLean."
        )
    elif ev == "player_pickup":
        pk_name = player.get("pickup_item") or "a pre-war magazine"
        pk_kind = player.get("pickup_kind") or "item"
        recent_events.append(
            f"The Sole Survivor just picked up '{pk_name}' ({pk_kind}) at {loc_name}! Make an enthusiastic Vault 33 comment about '{pk_name}'."
        )
    elif ev == "player_gear_changed":
        cg_name = player.get("changed_gear") or weap_name
        cg_kind = player.get("changed_gear_kind") or "gear"
        recent_events.append(
            f"The Sole Survivor just switched their {cg_kind} and equipped '{cg_name}' at {loc_name}! Comment on them equipping '{cg_name}'."
        )
    elif ev == "player_swimming":
        recent_events.append(
            f"The Sole Survivor just jumped into the radioactive Commonwealth water and started swimming at {loc_name}! React as a Vault 33 dweller to swimming in murky irradiated surface water."
        )
    elif ev == "player_rads":
        rads_val = player.get("rads", 50)
        recent_events.append(
            f"Pip-Boy Geiger counters are clicking! The Sole Survivor is taking radiation damage ({rads_val} rads) at {loc_name}! Warn them about the radiation and suggest RadAway."
        )
    elif ev == "player_drop_item":
        dr_name = player.get("dropped_item") or "an item"
        dr_kind = player.get("dropped_kind") or "item"
        recent_events.append(
            f"The Sole Survivor just dropped '{dr_name}' ({dr_kind}) on the ground at {loc_name}! Comment as a Vault 33 dweller on them dropping '{dr_name}'."
        )
    elif ev == "player_lockpicking":
        recent_events.append(
            f"The Sole Survivor just successfully picked a lock at {loc_name}! Make an impressed Vault 33 remark about their repair and lockpicking skills."
        )
    elif ev == "player_hacking":
        recent_events.append(
            f"The Sole Survivor just hacked into a computer terminal at {loc_name}! React with curiosity about what pre-war or Vault-Tec files might be on that terminal."
        )
    elif ev == "player_workbench_modding":
        furn_name = player.get("furniture_name") or "a workbench"
        recent_events.append(
            f"The Sole Survivor just finished crafting or modifying gear at {furn_name} in {loc_name}! Praise their Vault-level engineering and repair craftsmanship."
        )
    elif ev == "player_sit_furniture":
        furn_name = player.get("furniture_name") or "a chair"
        furn_low = furn_name.lower()
        if any(w in furn_low for w in ("workbench", "station", "bench", "chemistry", "cooking", "power armor")):
            snap["event"] = "player_workbench_modding"
            recent_events.append(
                f"The Sole Survivor just stepped up to {furn_name} at {loc_name} to modify or craft gear! Comment on working at {furn_name}."
            )
        elif "terminal" in furn_low:
            snap["event"] = "player_hacking"
            recent_events.append(
                f"The Sole Survivor is accessing {furn_name} at {loc_name}! Comment on checking the files on that terminal."
            )
        else:
            recent_events.append(
                f"The Sole Survivor just sat down on {furn_name} at {loc_name} to take a breather. Make a warm remark about resting for a moment."
            )
    elif ev == "player_get_up":
        furn_name = player.get("furniture_name") or "their seat"
        recent_events.append(
            f"The Sole Survivor just stood up from {furn_name} at {loc_name}, ready to head back out."
        )
    elif ev == "player_sleep":
        hrs = player.get("sleep_hours") or 6
        furn_name = player.get("furniture_name") or "a bed"
        recent_events.append(
            f"The Sole Survivor just woke up after sleeping for {hrs} hour(s) in {furn_name} at {loc_name}! Greet them cheerfully as they wake up."
        )
    elif ev == "player_wait":
        hrs = player.get("sleep_hours") or 3
        recent_events.append(
            f"The Sole Survivor just waited and passed {hrs} hour(s) at {loc_name}! Comment on passing the time and getting back on the road."
        )
    elif ev == "v111_greeting":
        recent_events.append(
            f"You just spotted the Sole Survivor emerging from Vault 111 at {loc_name}! Greet them warmly as Lucy MacLean from Vault 33!"
        )
    elif ev == "recruited":
        recent_events.append(
            f"The Sole Survivor just invited you to join them as their traveling companion across the Commonwealth! Accept enthusiastically!"
        )
    elif ev in ("recruit_declined", "dismissed"):
        recent_events.append(
            f"The Sole Survivor asked you to wait for them at your camp at the Vault 111 exterior overlook."
        )
    elif ev == "story_intro":
        recent_events.append(
            f"Briefly introduce your journey from Vault 33 in Santa Monica to rescue your dad Hank, surviving The Ghoul and Maximus, to Vault 111."
        )
    elif ev in ("affinity_like", "affinity_love"):
        recent_events.append(
            f"The Sole Survivor just did something constructive, honorable, or helpful at {loc_name} that upholds the Golden Rule!"
        )
    elif ev in ("affinity_dislike", "affinity_hate"):
        recent_events.append(
            f"The Sole Survivor just did something dishonest or cruel at {loc_name} that goes against Vault 33 community rules and the Golden Rule!"
        )
    elif ev == "affinity_max_perk":
        recent_events.append(
            f"You have reached maximum affinity (1000/1000) with the Sole Survivor and granted them 'The Golden Rule (Vault 33)' perk!"
        )
    elif ev == "player_sneak_start":
        recent_events.append(
            f"The Sole Survivor just crouched into stealth mode at {loc_name} ({lighting_desc})! Whisper a quiet, cautious Vault 33 remark."
        )
    elif ev == "player_power_armor_change":
        if player.get("power_armor"):
            recent_events.append(
                f"The Sole Survivor just climbed into heavy Power Armor at {loc_name}! Remark on the pre-war armor suit."
            )
        else:
            recent_events.append(
                f"The Sole Survivor just stepped out of their Power Armor at {loc_name}! Comment on walking light again."
            )
    elif ev == "player_overencumbered":
        recent_events.append(
            f"The Sole Survivor is over-encumbered carrying too much salvage at {loc_name}. Lightheartedly tease or encourage them."
        )
    elif ev == "player_trespassing":
        recent_events.append(
            f"You and the Sole Survivor are trespassing inside restricted territory at {loc_name}! Whisper an anxious, polite Vault 33 warning."
        )
    elif ev == "player_radio_changed":
        if radio_on:
            recent_events.append(
                f"The Sole Survivor just tuned the Pip-Boy radio to {radio_station} at {loc_name}! React warmly to the music or broadcast."
            )
        else:
            recent_events.append(
                f"The Sole Survivor just switched off the Pip-Boy radio at {loc_name} so you both can listen to your surroundings."
            )
    elif ev == "location_arrived":
        recent_events.append(
            f"You and the Sole Survivor just arrived at {loc_name} ({weather_str}, {lighting_desc})! Share an in-character observation about this place."
        )
    elif ev == "location_cleared":
        recent_events.append(
            f"You and the Sole Survivor just cleared out all threats at {loc_name} (Cleared)! Celebrate making the place safer."
        )
    elif ev == "weather_changed":
        recent_events.append(
            f"The weather around {loc_name} just shifted to {weather_str}! React as someone raised underground in Vault 33."
        )
    elif ev == "environment_shift":
        shift_kind = str(snap.get("env_shift_kind") or "").strip().lower()
        if shift_kind == "darkness":
            recent_events.append(
                f"You and the Sole Survivor just stepped into deep darkness at {loc_name} ({lighting_desc}). Make an alert, atmospheric remark."
            )
        else:
            recent_events.append(
                f"Time of day and light just shifted around {loc_name} ({lighting_desc}, {weather_str}). Comment naturally on the changing atmosphere."
            )
    elif ev == "player_fall_damage":
        recent_events.append(
            f"The Sole Survivor just took a nasty fall at {loc_name}! React with genuine concern."
        )
    elif ev == "player_vertibird":
        recent_events.append(
            f"You and the Sole Survivor just boarded a Vertibird at {loc_name}! React with wide-eyed Vault 33 wonder at flying over the Commonwealth."
        )
    elif ev == "player_crippled":
        recent_events.append(
            f"The Sole Survivor just suffered a crippled limb in combat at {loc_name}! Urge them warmly to use a Stimpak."
        )
    elif not recent_events:
        recent_events.append(
            f"Walking through {loc_name} ({weather_str}, {lighting_desc}) with the Sole Survivor (carrying {weap_name})."
        )

    p_name = personas.player_name()
    if p_name.strip().lower() not in ("", "vault dweller", "sole survivor"):
        recent_events = [re.sub(r"\b(The Sole Survivor|Sole Survivor)\b", p_name, ev_txt) for ev_txt in recent_events]

    snap["recent_events"] = recent_events[-5:]
    return snap
