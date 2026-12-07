"""Builds context-rich English system and user messages for Lucy MacLean with Progressive Story & Affinity Tracking, Strict Topic Control, Pronoun Disambiguation & Multi-Turn RAG."""

import re
from pathlib import Path

import personas
from lore_rag import get_lore_rag

HERE = Path(__file__).parent
RULES = HERE / "prompts" / "rules.md"

_LOCATION_QUESTION_WORDS = ("where", "place", "location", "here", "town", "city", "sanctuary", "commonwealth", "diamond", "goodneighbor")
_COMPANION_QUESTION_WORDS = ("companion", "companions", "recognize", "with us", "traveling with", "travelling with", "other friends", "who is here", "heather", "ivy")

STORY_MILESTONE_LABELS_EN = {
    "min_concord": "Rescued Preston Garvey and the Quincy survivors at Concord",
    "nick_rescued": "Rescued Detective Nick Valentine from Skinny Malone in Vault 114",
    "kellogg_dead": "Tracked down and eliminated Institute mercenary Conrad Kellogg at Fort Hagen",
    "prydwen_arrived": "Witnessed the Brotherhood of Steel airship Prydwen arrive over the Commonwealth",
    "memory_den": "Explored Kellogg's cybernetic memories with Dr. Amari at the Memory Den in Goodneighbor",
    "virgil_found": "Crossed the radioactive Glowing Sea and found runaway Institute scientist Dr. Brian Virgil",
    "courser_chip": "Hunted down the Institute Courser at Greenetech Genetics and recovered the Courser Chip",
    "breached_institute": "Built the Signal Interceptor, teleported inside the Institute, and discovered 'Father' is the Sole Survivor's grown-up son Shaun",
    "castle_retaken": "Retook The Castle from the Mirelurk Queen with the Minutemen",
    "joined_railroad": "Made contact with Desdemona and the Railroad beneath Old North Church",
    "joined_bos": "Boarded the Prydwen and met Elder Maxson's Brotherhood of Steel",
    "danse_synth": "Uncovered the shocking truth that Paladin Danse is listed as a synth",
    "institute_destroyed": "Destroyed the Institute in 'The Nuclear Option'",
    "institute_wins": "The Institute took control of the Commonwealth",
}


def persona_text() -> str:
    p_dir = personas.current()["dir"]
    custom_local = p_dir / "persona_custom.md"
    custom_global = Path.home() / ".lucy_ai_bridge" / "persona_custom.md"
    src = p_dir / "persona.md"
    for cand in (custom_local, custom_global, src):
        if cand.is_file():
            try:
                raw = cand.read_text(encoding="utf-8")
                if raw.strip():
                    text = raw
                    break
            except Exception:
                continue
    else:
        text = src.read_text(encoding="utf-8")
    text = re.sub(r"## Notes\b.*?(?=\n## |\Z)", "", text, flags=re.S).rstrip()
    return text


def system_prompt() -> str:
    okey_mode = personas.okey_dokey_mode()
    if okey_mode == "off":
        okey_rule = "NEVER say 'Okey-dokey' or 'Oki-doki' under any circumstances."
    elif okey_mode == "normal":
        okey_rule = "You may occasionally use your TV show catchphrase 'Okey-dokey!' when ALLOW_OKEY_DOKEY is True."
    else:
        okey_rule = "Use 'Okey-dokey!' ONLY rarely when ALLOW_OKEY_DOKEY is explicitly True; when ALLOW_OKEY_DOKEY is False, NEVER say 'Okey-dokey!'."

    p_name = personas.player_name()
    custom_note = (
        f"The Sole Survivor's name is '{p_name}'. Address them naturally as '{p_name}'."
        if p_name.strip().lower() not in ("", "vault dweller", "sole survivor")
        else "You are traveling with the Sole Survivor of Vault 111."
    )
    core = persona_text().strip()
    return (
        f"{core}\n\n"
        f"{custom_note} {okey_rule}\n"
        "Always speak in natural American English in first person ('I', 'me', 'my'). "
        "Never confuse Cooper Howard (The Ghoul) or the player with yourself: when the player says 'you' or 'your', they mean you (Lucy MacLean). "
        "When asked about other companions or people nearby, ONLY mention actors listed in NEARBY COMPANIONS / NPCS RIGHT NOW—never invent companions or claim Brotherhood of Steel members are with the player unless they are actually listed in NEARBY. "
        "Use your live senses (exact location, lighting, time of day, weather, Pip-Boy radio, player posture, and companions) naturally when relevant without reading out raw numbers. "
        "NEVER censor swear words with grawlix symbols like 'f*#@', 's*#@', or '***' — always write normal speakable words so your voice engine never chokes on symbols."
    )


def _build_sensory_summary(snapshot: dict) -> str:
    world = snapshot.get("world") or {}
    player = snapshot.get("player") or {}
    parts: list[str] = []
    time_str = world.get("time") or snapshot.get("game_hour") or "12:00"
    tod = world.get("time_of_day") or ""
    parts.append(f"Time: {time_str} ({tod})" if tod else f"Time: {time_str}")
    lighting = world.get("lighting") or ""
    if lighting:
        parts.append(f"Lighting: {lighting}")
    weather = (world.get("weather") or "").strip()
    if weather:
        parts.append(f"Weather: {weather}")
    radio = world.get("radio_station") or "Off"
    if radio and radio != "Off":
        parts.append(f"Pip-Boy Radio: {radio}")
    if world.get("location_cleared") or snapshot.get("loc_cleared"):
        parts.append("Area Status: Location Cleared of hostiles")
    if player.get("sneaking"):
        parts.append("Posture: Crouched / Sneaking quietly")
    if player.get("power_armor") or player.get("in_power_armor"):
        parts.append("Armor State: Inside Power Armor")
    if player.get("overencumbered") or snapshot.get("overencumbered"):
        parts.append("Load: Over-encumbered (carrying too much weight)")
    if player.get("trespassing") or snapshot.get("trespassing"):
        parts.append("Legal Status: Trespassing in a restricted area")
    corpses = snapshot.get("nearby_corpses") or []
    if corpses:
        parts.append(f"Nearby Fallen Bodies: {', '.join(corpses[:3])}")
    return " | ".join(parts)


def build_story_and_affinity_context(snapshot: dict, state: dict) -> str:
    p_name = personas.player_name()
    comp = snapshot.get("companion") or {}
    affinity = float(comp.get("affinity", state.get("affinity", 500.0)) or 500.0)
    story_flags = snapshot.get("story_flags") or state.get("story_flags") or []

    if affinity >= 1000:
        aff_desc = f"Max Affinity ({int(affinity)}/1000 — Golden Rule Bond): {p_name} is your closest partner in the Commonwealth; you have granted them 'The Golden Rule (Vault 33)' perk and trust them completely with your heart and the truth about your dad Hank."
    elif affinity >= 750:
        aff_desc = f"High Affinity ({int(affinity)}/1000 — Deep Trust): You have opened up to {p_name} about your mother Rose at Shady Sands, Hank's betrayal of Vault-Tec, and how Cooper Howard and Maximus changed you."
    elif affinity >= 500:
        aff_desc = f"Warm Affinity ({int(affinity)}/1000 — Trusted Vault Partner): You and {p_name} share a strong bond as fellow Vault dwellers surviving the surface together."
    else:
        aff_desc = f"Growing Affinity ({int(affinity)}/1000 — New Road Partners): You and {p_name} are building trust across the Commonwealth; you are polite, upbeat, and observant."

    completed = [STORY_MILESTONE_LABELS_EN[k] for k in story_flags if k in STORY_MILESTONE_LABELS_EN]
    if completed:
        story_desc = "Commonwealth Story Milestones Experienced Together So Far: " + "; ".join(completed) + "."
    else:
        story_desc = (
            f"Commonwealth Story Stage: Early journey exploring the Commonwealth after meeting {p_name} outside Vault 111. "
            "Do NOT spoil late-game Fallout 4 twists that haven't happened yet."
        )
    return f"AFFINITY WITH {p_name.upper()}: {aff_desc}\n{story_desc}"


def user_message(state: dict, snapshot: dict) -> str:
    event = snapshot.get("event", "heartbeat")
    latest_event = (snapshot.get("recent_events") or [""])[-1]
    world = snapshot.get("world") or {}
    loc = world.get("location") or snapshot.get("location_name") or "Commonwealth"
    weather = world.get("weather") or snapshot.get("weather") or "Clear"
    lighting = world.get("lighting") or ""
    player = snapshot.get("player") or {}
    comp = snapshot.get("companion") or {}
    weapon = player.get("weapon") or "unarmed"
    in_combat = bool(player.get("in_combat") or comp.get("in_combat"))
    allow_okey = bool(snapshot.get("allow_okey_dokey", False))
    style_instr = snapshot.get("line_style") or "React naturally in character as Lucy MacLean."
    style_key = snapshot.get("line_style_key") or ""
    player_text = (snapshot.get("player_text") or "").strip()
    chat_history = snapshot.get("chat_history") or []
    p_name = personas.player_name()
    sensory_line = _build_sensory_summary(snapshot)

    nearby_items = []
    nearby_names = []
    for key in ("nearby_humans", "nearby_animals"):
        for item in (snapshot.get(key) or [])[:4]:
            kind = item.get("kind") or item.get("role") or "creature"
            nearby_names.append(kind)
            disp = item.get("disposition") or ("dead" if item.get("dead") else ("hostile" if item.get("hostile") or item.get("in_combat") else "nearby"))
            nearby_items.append(f"{kind} ({disp}, {item.get('distance_m', 5)}m)")

    nearby_companions = snapshot.get("nearby_companions") or []
    okey_mode = personas.okey_dokey_mode()
    if okey_mode == "off":
        allow_okey = False

    rag = get_lore_rag()
    lines: list[str] = []
    lines.append(build_story_and_affinity_context(snapshot, state))

    if event == "player_chat" and player_text:
        p_low = player_text.lower()
        stance = comp.get("stance", "following")
        lines.append(f"CURRENT IN-GAME LOCATION: {loc} ({weather}) | LUCY CURRENT ORDER/STANCE: {stance} | ALLOW_OKEY_DOKEY: {allow_okey}")
        if sensory_line:
            lines.append(f"SURROUNDINGS & SENSORY PERCEPTION: {sensory_line}")
        if nearby_companions:
            lines.append(f"OTHER COMPANIONS TRAVELING WITH THE PLAYER RIGHT NOW: {', '.join(nearby_companions)} (also nearby: {', '.join(nearby_items)})")
        elif nearby_items:
            lines.append(f"NEARBY COMPANIONS / NPCS RIGHT NOW: {', '.join(nearby_items)}")
        else:
            lines.append(
                "NEARBY COMPANIONS / NPCS RIGHT NOW: NONE (only you and the player are here right now — do NOT claim Brotherhood of Steel or other companions are here)"
            )

        exec_note = (snapshot.get("executed_order_note") or "").strip()
        if exec_note:
            lines.append(f"IN-GAME ORDER EXECUTED RIGHT NOW: {exec_note}")

        prev_player_query = ""
        if chat_history:
            for turn in reversed(chat_history):
                if "Lucy" not in turn.get("speaker", ""):
                    prev_player_query = turn.get("text", "")
                    break
            lines.append("RECENT EXCHANGE (Follow-up context):")
            for turn in chat_history[-2:]:
                lines.append(f"  - {turn['speaker']}: {turn['text']}")

        asks_about_companions = any(w in p_low for w in _COMPANION_QUESTION_WORDS)
        rag_docs = []
        if not asks_about_companions or nearby_names:
            rag_docs = rag.retrieve(
                query=player_text if not asks_about_companions else " ".join(nearby_names),
                prev_query=prev_player_query if not asks_about_companions else "",
                location_name="",
                nearby_names=nearby_names,
                top_k=1,
                is_chat=True,
            )
        if rag_docs and not (asks_about_companions and not nearby_names):
            lines.append("\n=== LUCY'S CANONICAL MEMORY ===")
            for doc in rag_docs:
                lines.append(f"* [{doc['title']}]: {doc['content'][:480]}")

        okey_instr = (
            "Do NOT say 'Okey-dokey!' in this reply."
            if not allow_okey
            else "You may naturally start with 'Okey-dokey!' if fitting."
        )
        lines.append(f'\n{p_name.upper()} (THE PLAYER) SAYS TO YOU (LUCY): "{player_text}"')
        lines.append(
            f'TASK: Answer "{player_text}" in first person ("I", "me", "my") as Lucy MacLean in 2 to 3 natural sentences in English (30-55 words). {okey_instr}'
        )
        return "\n".join(lines)

    # Ambient game events (heartbeat, hotkey, campfire, combat, sensory & gameplay triggers)
    comp_weap = comp.get("weapon") or "10mm Pistol"
    given_item = comp.get("given_item") or ""
    lines.append(f"EVENT: {event} | COMBAT: {in_combat} | ALLOW_OKEY_DOKEY: {allow_okey}")
    lines.append(
        f"LOCATION: {loc} ({weather}) | PLAYER_NAME: {p_name} | PLAYER_WEAPON: {weapon} (HP {player.get('hp', 100)}%) | LUCY_WEAPON: {comp_weap}"
    )
    if sensory_line:
        lines.append(f"SURROUNDINGS & SENSORY PERCEPTION: {sensory_line}")
    if given_item:
        lines.append(f"NEW_ITEM_GIVEN_TO_LUCY: {given_item} ({comp.get('given_kind', 'item')})")
    if nearby_items:
        lines.append(f"NEARBY: {', '.join(nearby_items)}")

    if event == "companion_item_given":
        item_label = given_item or comp_weap or "this new gear"
        lines.append(f"SITUATION: {latest_event}")
        lines.append(
            f"STYLE: {p_name} just gave you or had you equip '{item_label}' ({comp.get('given_kind', 'gear')})! React directly to '{item_label}' by name in 1-2 grateful, upbeat Vault 33 sentences as Lucy MacLean addressing {p_name} (max 26 words)."
        )
    elif event == "player_pickup":
        pk_label = player.get("pickup_item") or "that magazine"
        pk_kind = player.get("pickup_kind") or "item"
        lines.append(f"ITEM_PICKED_UP_BY_PLAYER: {pk_label} ({pk_kind})")
        lines.append(f"SITUATION: {latest_event}")
        lines.append(
            f"STYLE: {p_name} just picked up '{pk_label}' ({pk_kind})! Comment directly on '{pk_label}' by name with Vault 33 curiosity or excitement in 1-2 sentences addressing {p_name} (max 26 words)."
        )
    elif event == "player_gear_changed":
        cg_label = player.get("changed_gear") or weapon
        cg_kind = player.get("changed_gear_kind") or "gear"
        lines.append(f"PLAYER_NEW_EQUIPPED_GEAR: {cg_label} ({cg_kind})")
        lines.append(f"SITUATION: {latest_event}")
        lines.append(
            f"STYLE: {p_name} just equipped '{cg_label}' ({cg_kind})! Compliment or comment to {p_name} about switching to '{cg_label}' by name in 1-2 short sentences (max 26 words)."
        )
    elif event == "player_swimming":
        lines.append(f"SITUATION: {latest_event}")
        lines.append(
            f"STYLE: You and {p_name} just went swimming in the murky, radioactive Commonwealth water! React as a Vault 33 dweller to swimming in unpurified surface water in 1-2 short sentences (max 26 words)."
        )
    elif event == "player_rads":
        lines.append(f"PLAYER_RADS: {player.get('rads', 50)}")
        lines.append(f"SITUATION: {latest_event}")
        lines.append(
            f"STYLE: Your Pip-Boy Geiger counter is clicking and you and {p_name} are taking radiation! Warn {p_name} about the rads or suggest RadAway in 1-2 short sentences (max 26 words)."
        )
    elif event == "player_drop_item":
        dr_label = player.get("dropped_item") or "that gear"
        dr_kind = player.get("dropped_kind") or "item"
        lines.append(f"ITEM_DROPPED_BY_PLAYER: {dr_label} ({dr_kind})")
        lines.append(f"SITUATION: {latest_event}")
        lines.append(
            f"STYLE: {p_name} just dropped '{dr_label}' ({dr_kind}) on the ground! Make a polite Vault 33 remark to {p_name} about lightening the pack or leaving '{dr_label}' behind in 1-2 short sentences (max 26 words)."
        )
    elif event == "player_lockpicking":
        lines.append(f"SITUATION: {latest_event}")
        lines.append(
            f"STYLE: {p_name} just picked a lock! Make an impressed Vault 33 remark to {p_name} about their repair and lockpicking skills in 1-2 short sentences (max 26 words)."
        )
    elif event == "player_hacking":
        lines.append(f"SITUATION: {latest_event}")
        lines.append(
            f"STYLE: {p_name} just hacked a computer terminal! React with curiosity to {p_name} about what Vault-Tec or pre-war records might be on that terminal in 1-2 short sentences (max 26 words)."
        )
    elif event == "player_workbench_modding":
        furn_label = player.get("furniture_name") or "the workbench"
        lines.append(f"WORKBENCH_USED: {furn_label}")
        lines.append(f"SITUATION: {latest_event}")
        lines.append(
            f"STYLE: {p_name} is crafting or modifying gear at {furn_label}! Compliment {p_name}'s Vault-worthy engineering and repair skills at {furn_label} in 1-2 short sentences (max 26 words)."
        )
    elif event == "player_sit_furniture":
        furn_label = player.get("furniture_name") or "that seat"
        lines.append(f"FURNITURE_USED: {furn_label}")
        lines.append(f"SITUATION: {latest_event}")
        lines.append(
            f"STYLE: {p_name} just sat down on {furn_label} to rest their feet! Make a warm, friendly remark to {p_name} about taking a breather in 1-2 short sentences (max 24 words)."
        )
    elif event == "player_get_up":
        furn_label = player.get("furniture_name") or "their seat"
        lines.append(f"SITUATION: {latest_event}")
        lines.append(
            f"STYLE: {p_name} just stood up from {furn_label}, ready to head out again! Make an upbeat remark to {p_name} about getting back on the trail in 1 short sentence (max 20 words)."
        )
    elif event == "player_sleep":
        hrs = player.get("sleep_hours") or 6
        lines.append(f"HOURS_SLEPT: {hrs}")
        lines.append(f"SITUATION: {latest_event}")
        lines.append(
            f"STYLE: {p_name} just woke up after sleeping for {hrs} hour(s)! Greet {p_name} warmly as they wake up and ask if they're ready for the day in 1-2 short sentences (max 26 words)."
        )
    elif event == "player_wait":
        hrs = player.get("sleep_hours") or 3
        lines.append(f"HOURS_WAITED: {hrs}")
        lines.append(f"SITUATION: {latest_event}")
        lines.append(
            f"STYLE: {p_name} just waited for {hrs} hour(s) letting time pass! Comment warmly to {p_name} about keeping watch for {hrs} hours in 1-2 short sentences (max 24 words)."
        )
    elif event == "player_hurt":
        lines.append(f"SITUATION: {latest_event}")
        lines.append(
            f"STYLE: {p_name} just took heavy damage in combat (HP {player.get('hp', 35)}%)! Call out to {p_name} with urgent concern and offer a Stimpak in 1 short sentence (max 22 words)."
        )
    elif event == "combat_kill":
        killed_label = snapshot.get("killed_enemy") or (nearby_names[0] if nearby_names else "that enemy")
        killer_role = (snapshot.get("killer_role") or "player").strip().lower()
        killer_name = snapshot.get("killer_name") or p_name
        lines.append(f"ENEMY_JUST_KILLED: {killed_label} | KILL_SHOT_BY: {killer_name} ({killer_role})")
        lines.append(f"SITUATION: {latest_event}")
        if killer_role == "lucy":
            lines.append(
                f"STYLE: YOU (Lucy MacLean) just landed the kill-shot on {killed_label}! Celebrate your Vault 33 marksmanship in 1 short sentence (max 20 words)—do NOT credit {p_name} for this kill!"
            )
        elif killer_role == "ally":
            lines.append(
                f"STYLE: Our companion {killer_name} just dropped {killed_label}! Praise {killer_name} directly in second person ('Nice shot, {killer_name}!') in 1 short sentence (max 20 words)."
            )
        else:
            lines.append(
                f"STYLE: You and {p_name} just took down {killed_label} in combat! React with a punchy, spirited Lucy MacLean combat remark about dropping {killed_label} in 1 short sentence (max 20 words)."
            )
    elif event == "combat_taunt":
        enemy_label = snapshot.get("taunt_target") or (nearby_names[0] if nearby_names else "hostile")
        _generic_taunts = {
            "",
            "human",
            "humano",
            "hostile",
            "hostile enemy",
            "hostile attacker",
            "hostiles",
            "these hostiles",
            "enemy",
            "an enemy",
            "wastelander",
            "unidentified hostiles",
        }
        if (enemy_label or "").strip().lower() in _generic_taunts:
            lines.append("ACTIVE_COMBAT_TARGET: unidentified hostile (exact species/faction unknown)")
            lines.append(f"SITUATION: {latest_event}")
            lines.append(
                f"STYLE: You and {p_name} are in an active firefight at {loc}, and the exact enemy species/faction is UNKNOWN! Shout a determined Vault 33 combat taunt directly at the attacker in 1 short sentence (max 20 words) — NEVER guess or invent a faction or species (do NOT call them raider, synth, ghoul, super mutant, gunner, or scavenger)."
            )
        else:
            lines.append(f"ACTIVE_COMBAT_TARGET: {enemy_label}")
            lines.append(f"SITUATION: {latest_event}")
            lines.append(
                f"STYLE: You and {p_name} are in a firefight against {enemy_label} at {loc}! Shout a bold, determined Lucy MacLean combat warning or taunt at {enemy_label} in 1 short sentence (max 20 words) — ONLY refer to them as {enemy_label} (NEVER call them any other faction or species)."
            )
    elif event == "player_sneak_start":
        lines.append(f"SITUATION: {latest_event}")
        lines.append(
            f"STYLE: {p_name} just crouched into stealth at {loc} ({sensory_line})! Whisper a quiet, hushed Vault 33 remark to {p_name} about keeping low and staying quiet in 1 short sentence (max 22 words)."
        )
    elif event == "player_power_armor_change":
        lines.append(f"SITUATION: {latest_event}")
        lines.append(
            f"STYLE: React to {p_name} climbing into or stepping out of Power Armor at {loc} with genuine Vault 33 curiosity and warmth in 1-2 short sentences (max 24 words)."
        )
    elif event == "player_overencumbered":
        lines.append(f"SITUATION: {latest_event}")
        lines.append(
            f"STYLE: {p_name} is over-encumbered from carrying too much salvage! Lightly tease {p_name} with Vault 33 humor about packing too many junk items in 1-2 short sentences (max 25 words)."
        )
    elif event == "player_trespassing":
        lines.append(f"SITUATION: {latest_event}")
        lines.append(
            f"STYLE: You and {p_name} are trespassing in a restricted area at {loc}! Make a hushed, nervous-yet-loyal Vault 33 remark in 1-2 short sentences (max 24 words)."
        )
    elif event == "player_radio_changed":
        lines.append(f"SITUATION: {latest_event}")
        lines.append(
            f"STYLE: {p_name} just changed the Pip-Boy radio ({world.get('radio_station', 'Off')})! React warmly as a music fan from Vault 33 in 1-2 short sentences (max 24 words)."
        )
    elif event == "location_arrived":
        lines.append(f"SITUATION: {latest_event}")
        lines.append(
            f"STYLE: We just arrived at '{loc}' ({weather}{', ' + lighting if lighting else ''})! Comment naturally to {p_name} on '{loc}'—the sights, safety, or history—in 1-2 vivid sentences (max 26 words)."
        )
    elif event == "location_cleared":
        lines.append(f"SITUATION: {latest_event}")
        lines.append(
            f"STYLE: You and {p_name} just cleared out all threats at {loc}! Celebrate securing the area cleanly in 1-2 short sentences (max 24 words)."
        )
    elif event == "weather_changed":
        lines.append(f"SITUATION: {latest_event}")
        lines.append(
            f"STYLE: The weather at {loc} just changed ({weather})! React vividly as someone who grew up underground in Vault 33 in 1-2 short sentences (max 24 words)."
        )
    elif event == "environment_shift":
        shift_kind = str(snapshot.get("env_shift_kind") or "").strip().lower()
        lines.append(f"SITUATION: {latest_event}")
        if shift_kind == "darkness":
            is_int_dark = bool((snapshot.get("world") or {}).get("interior", snapshot.get("interior", False)))
            if is_int_dark:
                lines.append(
                    f"STYLE: You stepped into a dimmer, shadowy corner inside {loc} ({sensory_line}). Make a grounded, observant Vault 33 remark about the shadows or mood to {p_name} in 1-2 short sentences (max 24 words) — do NOT claim it is pitch-black or that you cannot see."
                )
            else:
                lines.append(
                    f"STYLE: You just stepped into pitch-dark surroundings at {loc} ({sensory_line}). Make a vivid, alert Vault 33 remark to {p_name} in 1-2 short sentences (max 24 words)."
                )
        else:
            lines.append(
                f"STYLE: Time of day and light just shifted at {loc} ({sensory_line}). Comment naturally on the changing Commonwealth light in 1-2 short sentences (max 24 words)."
            )
    elif event == "player_fall_damage":
        lines.append(f"SITUATION: {latest_event}")
        lines.append(
            f"STYLE: {p_name} just took a hard fall from high up! Check on their legs with startled Vault-girl warmth in 1-2 short sentences (max 24 words)."
        )
    elif event == "player_vertibird":
        lines.append(f"SITUATION: {latest_event}")
        lines.append(
            f"STYLE: You and {p_name} just boarded a Vertibird over {loc}! React with wide-eyed Vault 33 awe to flying in a Vertibird in 1-2 short sentences (max 24 words)."
        )
    elif event == "player_crippled":
        lines.append(f"SITUATION: {latest_event}")
        lines.append(
            f"STYLE: {p_name} just suffered a crippled limb! Call out urgently telling {p_name} to use a Stimpak right away in 1 short sentence (max 22 words)."
        )
    elif event == "campfire":
        rag_docs = rag.retrieve(query="who are you vault 33", location_name="", top_k=1, is_chat=False)
        if rag_docs:
            lines.append(f"CANONICAL MEMORY: {rag_docs[0]['content']}")
        lines.append(f"SITUATION: {latest_event}")
        lines.append(
            "STYLE: Tell a vivid 40-to-60-word story in English about your life in Vault 33 or your journey across California and New Vegas."
        )
    else:
        if style_key in ("tv_callback", "fallout_lore"):
            rag_docs = rag.retrieve(query="vault 33 cooper maximus", location_name="", nearby_names=[], top_k=1, is_chat=False)
            if rag_docs:
                lines.append(f"CANONICAL MEMORY: {rag_docs[0]['content']}")
        lines.append(f"SITUATION: {latest_event}")
        lines.append(f"STYLE: {style_instr} (1-2 short sentences in English, max 24 words, zero Fallout 4 spoilers).")

    recent = (snapshot.get("recent_lines") or [])[-8:]
    if recent:
        lines.append("DO NOT REPEAT ANY OF THESE RECENT LINES OR PHRASINGS: " + " | ".join(recent))

    if event in ("combat_kill", "combat_taunt", "combat_start", "combat_end"):
        lines.append('JSON FORMAT (keep ultra-short, ONLY the "say" key): {"say": "<short spoken combat line>"}')

    return "\n".join(lines)
