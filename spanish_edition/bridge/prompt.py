"""Construye los mensajes de sistema y usuario 100% en español para Lucy MacLean con Progreso Dinámico de Historia, Afinidad, Control Estricto de Tema y RAG Multi-Turno."""

import re
from pathlib import Path

import personas
from lore_rag import get_lore_rag

HERE = Path(__file__).parent
RULES = HERE / "prompts" / "rules.md"

_LOCATION_QUESTION_WORDS = ("donde", "dónde", "lugar", "sitio", "estamos", "aqui", "aquí", "ciudad", "sanctuary", "commonwealth", "diamond", "goodneighbor")
_COMPANION_QUESTION_WORDS = ("compañero", "compañeros", "compañera", "compañeras", "reconoces", "con nosotros", "viajan", "amigos", "heather", "ivy")

STORY_MILESTONE_LABELS_ES = {
    "min_concord": "Rescatasteis a Preston Garvey y a los supervivientes de Quincy en Concord",
    "nick_rescued": "Rescatasteis al detective Nick Valentine de Skinny Malone en el Refugio 114",
    "kellogg_dead": "Rastreasteis y abatisteis al mercenario del Instituto Conrad Kellogg en Fort Hagen",
    "prydwen_arrived": "Presenciasteis la llegada del dirigible Prydwen de la Hermandad del Acero a la Commonwealth",
    "memory_den": "Explorasteis los recuerdos cibernéticos de Kellogg con la Dra. Amari en el Memory Den de Goodneighbor",
    "virgil_found": "Cruzasteis el Mar Resplandeciente y encontrasteis al científico desertor del Instituto Brian Virgil",
    "courser_chip": "Abatisteis al caza del Instituto en Greenetech Genetics y recuperasteis el chip de caza",
    "breached_institute": "Construisteis el Interceptor de Señal, os teletransportasteis al Instituto y descubristeis que 'Padre' es Shaun envejecido",
    "castle_retaken": "Recuperasteis El Castillo frente a la reina mirelurk junto a los Minutemen",
    "joined_railroad": "Contactasteis con Desdémona y el Ferrocarril bajo la iglesia Old North Church",
    "joined_bos": "Subisteis al Prydwen y conocisteis a la Hermandad del Acero del Élder Maxson",
    "danse_synth": "Se descubrió el impactante secreto de que el paladín Danse figura como synth",
    "institute_destroyed": "Destruisteis el Instituto en 'La Opción Nuclear'",
    "institute_wins": "El Instituto tomó el control de la Commonwealth",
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
    text = re.sub(r"## Notas\b.*?(?=\n## |\Z)", "", text, flags=re.S).rstrip()
    return text


def system_prompt() -> str:
    okey_mode = personas.okey_dokey_mode()
    if okey_mode == "off":
        okey_rule = "NUNCA digas '¡Oki-doki!' ni 'Okey-dokey' bajo ninguna circunstancia."
    elif okey_mode == "normal":
        okey_rule = "Puedes usar ocasionalmente tu muletilla de la serie '¡Oki-doki!' cuando PERMITIR_OKEY_DOKEY sea True."
    else:
        okey_rule = "Usa '¡Oki-doki!' SOLO en raras ocasiones cuando PERMITIR_OKEY_DOKEY sea explícitamente True; cuando sea False, NUNCA digas '¡Oki-doki!'."

    p_name = personas.player_name()
    custom_note = (
        f"El nombre del Único Superviviente es '{p_name}'. Dirígete a él/ella con naturalidad como '{p_name}'."
        if p_name.strip().lower() not in ("", "morador del refugio", "único superviviente", "vault dweller", "sole survivor")
        else "Viajas junto al Único Superviviente del Refugio 111."
    )
    core = persona_text().strip()
    return (
        f"{core}\n\n"
        f"{custom_note} {okey_rule}\n"
        "Habla SIEMPRE en español natural en primera persona ('yo', 'mi', 'a mí'). "
        "Nunca confundas a Cooper Howard (El Necrófago) ni al jugador contigo misma: cuando el jugador dice 'tú', 'te' o 'ti', habla de ti (Lucy MacLean). "
        "Cuando te pregunten por otros compañeros o personas cercanas, menciona ÚNICAMENTE a quienes aparezcan en COMPAÑEROS / NPCS CERCANOS AHORA MISMO; nunca inventes que hay amigos de la Hermandad del Acero si no están en esa lista. "
        "Usa tus sentidos en vivo (ubicación exacta, luz, hora del día, clima, radio del Pip-Boy, postura del jugador y compañeros) con naturalidad cuando aporten contexto, sin leer números crudos. "
        "NUNCA censures palabrotas con símbolos tipo 'j*#@', 'm*#@' o '***': escribe siempre palabras normales pronunciables para que tu motor de voz no se trabe con símbolos."
    )


def _build_sensory_summary(snapshot: dict) -> str:
    world = snapshot.get("world") or {}
    player = snapshot.get("player") or {}
    parts: list[str] = []
    time_str = world.get("time") or snapshot.get("game_hour") or "12:00"
    tod = world.get("time_of_day") or ""
    parts.append(f"Hora: {time_str} ({tod})" if tod else f"Hora: {time_str}")
    lighting = world.get("lighting") or ""
    if lighting:
        parts.append(f"Iluminación: {lighting}")
    weather = (world.get("weather") or "").strip()
    if weather:
        parts.append(f"Clima: {weather}")
    radio = world.get("radio_station") or "Apagada"
    if radio and radio != "Apagada":
        parts.append(f"Radio del Pip-Boy: {radio}")
    if world.get("location_cleared") or snapshot.get("loc_cleared"):
        parts.append("Estado de la zona: Despejada de enemigos")
    if player.get("sneaking"):
        parts.append("Postura: Agachados en sigilo")
    if player.get("power_armor") or player.get("in_power_armor"):
        parts.append("Armadura: Dentro de una Servoarmadura")
    if player.get("overencumbered") or snapshot.get("overencumbered"):
        parts.append("Peso: Sobrecargado (llevando demasiado peso)")
    if player.get("trespassing") or snapshot.get("trespassing"):
        parts.append("Acceso: Allanando una zona restringida")
    corpses = snapshot.get("nearby_corpses") or []
    if corpses:
        parts.append(f"Cuerpos caídos cerca: {', '.join(corpses[:3])}")
    return " | ".join(parts)


def build_story_and_affinity_context(snapshot: dict, state: dict) -> str:
    p_name = personas.player_name()
    comp = snapshot.get("companion") or {}
    affinity = float(comp.get("affinity", state.get("affinity", 500.0)) or 500.0)
    story_flags = snapshot.get("story_flags") or state.get("story_flags") or []

    if affinity >= 1000:
        aff_desc = f"Afinidad Máxima ({int(affinity)}/1000 — Vínculo de la Regla de Oro): {p_name} es tu mayor confidente en la Commonwealth; le has otorgado el extra 'La Regla de Oro (Refugio 33)' y confías en {p_name} con todo tu corazón y con la verdad sobre tu padre Hank."
    elif affinity >= 750:
        aff_desc = f"Afinidad Alta ({int(affinity)}/1000 — Confianza Profunda): Ya te has sincerado con {p_name} sobre tu madre Rose en Shady Sands, la traición de tu padre Hank y cómo te cambiaron Cooper Howard y Maximus."
    elif affinity >= 500:
        aff_desc = f"Afinidad Media-Alta ({int(affinity)}/1000 — Compañeros de Refugio de Confianza): {p_name} y tú compartís un fuerte vínculo como moradores de Refugio sobreviviendo juntos en la superficie."
    else:
        aff_desc = f"Afinidad Inicial ({int(affinity)}/1000 — Compañeros de Viaje): {p_name} y tú estáis forjando vuestra confianza por la Commonwealth; eres educada, optimista y observadora."

    completed = [STORY_MILESTONE_LABELS_ES[k] for k in story_flags if k in STORY_MILESTONE_LABELS_ES]
    if completed:
        story_desc = "Hitos de la Historia de la Commonwealth vividos juntos hasta ahora: " + "; ".join(completed) + "."
    else:
        story_desc = (
            f"Fase de la Historia: Primeros pasos explorando la Commonwealth tras conocer a {p_name} frente al Refugio 111. "
            "NO destripes giros finales de la trama de Fallout 4 que aún no han ocurrido."
        )
    return f"AFINIDAD CON {p_name.upper()}: {aff_desc}\n{story_desc}"


def user_message(state: dict, snapshot: dict) -> str:
    event = snapshot.get("event", "heartbeat")
    latest_event = (snapshot.get("recent_events") or [""])[-1]
    world = snapshot.get("world") or {}
    loc = world.get("location") or snapshot.get("location_name") or "Commonwealth"
    weather = world.get("weather") or snapshot.get("weather") or "Cielo despejado"
    lighting = world.get("lighting") or ""
    player = snapshot.get("player") or {}
    comp = snapshot.get("companion") or {}
    weapon = player.get("weapon") or "desarmado"
    in_combat = bool(player.get("in_combat") or comp.get("in_combat"))
    allow_okey = bool(snapshot.get("allow_okey_dokey", False))
    style_instr = snapshot.get("line_style") or "Reacciona con naturalidad en tu papel como Lucy MacLean."
    style_key = snapshot.get("line_style_key") or ""
    player_text = (snapshot.get("player_text") or "").strip()
    chat_history = snapshot.get("chat_history") or []
    p_name = personas.player_name()
    sensory_line = _build_sensory_summary(snapshot)

    nearby_items = []
    nearby_names = []
    for key in ("nearby_humans", "nearby_animals"):
        for item in (snapshot.get(key) or [])[:4]:
            kind = item.get("kind") or item.get("role") or "criatura"
            nearby_names.append(kind)
            disp = item.get("disposition") or ("muerto" if item.get("dead") else ("hostil" if item.get("hostile") or item.get("in_combat") else "cerca"))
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
        lines.append(f"UBICACIÓN ACTUAL EN EL JUEGO: {loc} ({weather}) | ORDEN ACTUAL DE LUCY: {stance} | PERMITIR_OKEY_DOKEY: {allow_okey}")
        if sensory_line:
            lines.append(f"ENTORNO Y PERCEPCIÓN SENSORIAL: {sensory_line}")
        if nearby_companions:
            lines.append(f"OTROS COMPAÑEROS VIAJANDO CON EL JUGADOR AHORA MISMO: {', '.join(nearby_companions)} (también cerca: {', '.join(nearby_items)})")
        elif nearby_items:
            lines.append(f"COMPAÑEROS / NPCS CERCANOS AHORA MISMO: {', '.join(nearby_items)}")
        else:
            lines.append(
                "COMPAÑEROS / NPCS CERCANOS AHORA MISMO: NINGUNO (solo estáis tú y el jugador aquí ahora mismo; NO inventes que hay amigos de la Hermandad del Acero ni otros compañeros presentes)"
            )

        exec_note = (snapshot.get("executed_order_note") or "").strip()
        if exec_note:
            lines.append(f"ORDEN EJECUTADA EN EL JUEGO AHORA MISMO: {exec_note}")

        prev_player_query = ""
        if chat_history:
            for turn in reversed(chat_history):
                if "Lucy" not in turn.get("speaker", ""):
                    prev_player_query = turn.get("text", "")
                    break
            lines.append("ÚLTIMO INTERCAMBIO DE LA CHARLA (Contexto de seguimiento):")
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
            lines.append("\n=== MEMORIA CANÓNICA DE LUCY ===")
            for doc in rag_docs:
                lines.append(f"* [{doc['title']}]: {doc['content'][:480]}")

        okey_instr = (
            "NO digas '¡Oki-doki!' ni 'Okey-dokey' en esta respuesta."
            if not allow_okey
            else "Puedes empezar con '¡Oki-doki!' si encaja de forma natural."
        )
        lines.append(f'\n{p_name.upper()} (EL JUGADOR) TE DICE A TI (LUCY): "{player_text}"')
        lines.append(
            f'TAREA: Responde a "{player_text}" en primera persona ("yo", "a mí", "mi") como Lucy MacLean en 2 a 3 frases naturales en español (30-55 palabras). {okey_instr}'
        )
        return "\n".join(lines)

    # Eventos ambientales del juego (heartbeat, hotkey, campfire, combate, sensores de entorno y gameplay)
    comp_weap = comp.get("weapon") or "Pistola de 10 mm"
    given_item = comp.get("given_item") or ""
    lines.append(f"EVENTO: {event} | COMBATE: {in_combat} | PERMITIR_OKEY_DOKEY: {allow_okey}")
    lines.append(
        f"LUGAR: {loc} ({weather}) | NOMBRE_JUGADOR: {p_name} | ARMA_JUGADOR: {weapon} (Salud {player.get('hp', 100)}%) | ARMA_LUCY: {comp_weap}"
    )
    if sensory_line:
        lines.append(f"ENTORNO Y PERCEPCIÓN SENSORIAL: {sensory_line}")
    if given_item:
        lines.append(f"OBJETO_ENTREGADO_A_LUCY: {given_item} ({comp.get('given_kind', 'item')})")
    if nearby_items:
        lines.append(f"ENTORNO CERCANO: {', '.join(nearby_items)}")

    if event == "companion_item_given":
        item_label = given_item or comp_weap or "este equipo nuevo"
        lines.append(f"SITUACIÓN: {latest_event}")
        lines.append(
            f"ESTILO: ¡{p_name} te acaba de entregar o equipar '{item_label}' ({comp.get('given_kind', 'equipo')})! Comenta directamente '{item_label}' por su nombre en 1-2 frases agradecidas y entusiastas en español como Lucy MacLean dirigiéndote a {p_name} (máximo 26 palabras)."
        )
    elif event == "player_pickup":
        pk_label = player.get("pickup_item") or "esa revista"
        pk_kind = player.get("pickup_kind") or "objeto"
        lines.append(f"OBJETO_RECOGIDO_POR_JUGADOR: {pk_label} ({pk_kind})")
        lines.append(f"SITUACIÓN: {latest_event}")
        lines.append(
            f"ESTILO: ¡{p_name} acaba de recoger '{pk_label}' ({pk_kind})! Comenta directamente '{pk_label}' por su nombre con curiosidad del Refugio 33 en 1-2 frases en español dirigiéndote a {p_name} (máximo 26 palabras)."
        )
    elif event == "player_gear_changed":
        cg_label = player.get("changed_gear") or weapon
        cg_kind = player.get("changed_gear_kind") or "equipo"
        lines.append(f"NUEVO_EQUIPO_DE_JUGADOR: {cg_label} ({cg_kind})")
        lines.append(f"SITUACIÓN: {latest_event}")
        lines.append(
            f"ESTILO: ¡{p_name} se acaba de equipar '{cg_label}' ({cg_kind})! Haz un comentario a {p_name} sobre '{cg_label}' por su nombre en 1-2 frases cortas en español (máximo 26 palabras)."
        )
    elif event == "player_swimming":
        lines.append(f"SITUACIÓN: {latest_event}")
        lines.append(
            f"ESTILO: ¡{p_name} y tú os acabáis de meter a nadar en el agua turbia y radiactiva de la Commonwealth! Reacciona como moradora del Refugio 33 a nadar en agua sin depurar en 1-2 frases cortas (máximo 26 palabras)."
        )
    elif event == "player_rads":
        lines.append(f"RADS_JUGADOR: {player.get('rads', 50)}")
        lines.append(f"SITUACIÓN: {latest_event}")
        lines.append(
            f"ESTILO: ¡El contador Geiger del Pip-Boy está pitando y estáis recibiendo radiación! Avisa a {p_name} sobre los rads o sugiere usar RadAway en 1-2 frases cortas (máximo 26 palabras)."
        )
    elif event == "player_drop_item":
        dr_label = player.get("dropped_item") or "ese objeto"
        dr_kind = player.get("dropped_kind") or "objeto"
        lines.append(f"OBJETO_TIRADO_POR_JUGADOR: {dr_label} ({dr_kind})")
        lines.append(f"SITUACIÓN: {latest_event}")
        lines.append(
            f"ESTILO: ¡{p_name} acaba de soltar o tirar '{dr_label}' ({dr_kind}) al suelo! Haz un comentario educado del Refugio 33 a {p_name} sobre aligerar peso o dejar atrás '{dr_label}' en 1-2 frases cortas (máximo 26 palabras)."
        )
    elif event == "player_lockpicking":
        lines.append(f"SITUACIÓN: {latest_event}")
        lines.append(
            f"ESTILO: ¡{p_name} acaba de forzar una cerradura! Haz un comentario admirado del Refugio 33 a {p_name} sobre su maña con las ganzúas en 1-2 frases cortas (máximo 26 palabras)."
        )
    elif event == "player_hacking":
        lines.append(f"SITUACIÓN: {latest_event}")
        lines.append(
            f"ESTILO: ¡{p_name} acaba de hackear un terminal! Comenta con curiosidad con {p_name} qué archivos de Vault-Tec o de antes de la guerra habrá en ese ordenador en 1-2 frases cortas (máximo 26 palabras)."
        )
    elif event == "player_workbench_modding":
        furn_label = player.get("furniture_name") or "el banco de trabajo"
        lines.append(f"BANCO_DE_TRABAJO: {furn_label}")
        lines.append(f"SITUACIÓN: {latest_event}")
        lines.append(
            f"ESTILO: ¡{p_name} está fabricando o modificando equipo en {furn_label}! Felicita a {p_name} por su destreza de taller en {furn_label} en 1-2 frases cortas (máximo 26 palabras)."
        )
    elif event == "player_sit_furniture":
        furn_label = player.get("furniture_name") or "ese asiento"
        lines.append(f"ASIENTO: {furn_label}")
        lines.append(f"SITUACIÓN: {latest_event}")
        lines.append(
            f"ESTILO: ¡{p_name} se acaba de sentar en {furn_label} para descansar un rato! Haz un comentario cálido a {p_name} sobre tomarse un respiro en 1-2 frases cortas (máximo 24 palabras)."
        )
    elif event == "player_get_up":
        furn_label = player.get("furniture_name") or "su asiento"
        lines.append(f"SITUACIÓN: {latest_event}")
        lines.append(
            f"ESTILO: ¡{p_name} se acaba de levantar de {furn_label}, listo para seguir! Haz un comentario animado a {p_name} sobre volver a ponerse en marcha en 1 frase corta (máximo 20 palabras)."
        )
    elif event == "player_sleep":
        hrs = player.get("sleep_hours") or 6
        lines.append(f"HORAS_DORMIDAS: {hrs}")
        lines.append(f"SITUACIÓN: {latest_event}")
        lines.append(
            f"ESTILO: ¡{p_name} se acaba de despertar tras dormir {hrs} hora(s)! Saluda con alegría a {p_name} al despertar y pregúntale si está listo para volver al camino en 1-2 frases cortas (máximo 26 palabras)."
        )
    elif event == "player_wait":
        hrs = player.get("sleep_hours") or 3
        lines.append(f"HORAS_ESPERADAS: {hrs}")
        lines.append(f"SITUACIÓN: {latest_event}")
        lines.append(
            f"ESTILO: ¡{p_name} acaba de hacer tiempo esperando {hrs} hora(s)! Comenta con cariño a {p_name} la guardia de {hrs} horas en 1-2 frases cortas (máximo 24 palabras)."
        )
    elif event == "player_hurt":
        lines.append(f"SITUACIÓN: {latest_event}")
        lines.append(
            f"ESTILO: ¡{p_name} acaba de recibir mucho daño en combate (Salud {player.get('hp', 35)}%)! Avisa a {p_name} con preocupación urgente y ofrécele un estimulante en 1 frase corta (máximo 22 palabras)."
        )
    elif event == "combat_kill":
        killed_label = snapshot.get("killed_enemy") or (nearby_names[0] if nearby_names else "ese enemigo")
        killer_role = (snapshot.get("killer_role") or "player").strip().lower()
        killer_name = snapshot.get("killer_name") or p_name
        lines.append(f"ENEMIGO_ABATIDO: {killed_label} | DISPARO_MORTAL_DE: {killer_name} ({killer_role})")
        lines.append(f"SITUACIÓN: {latest_event}")
        if killer_role == "lucy":
            lines.append(
                f"ESTILO: ¡TÚ MISMA (Lucy MacLean) acabas de abatir a {killed_label}! Celebra tu propia puntería del Refugio 33 en 1 frase corta (máximo 20 palabras) — ¡NO atribuyas esta baja a {p_name}!"
            )
        elif killer_role == "ally":
            lines.append(
                f"ESTILO: ¡Nuestra compañera {killer_name} acaba de abatir a {killed_label}! Felicita DIRECTAMENTE a {killer_name} en segunda persona ('¡Buen tiro, {killer_name}!') en 1 frase corta (máximo 20 palabras)."
            )
        else:
            lines.append(
                f"ESTILO: ¡Tú y {p_name} acabáis de abatir a {killed_label} en pleno combate! Reacciona con una frase triunfal y rápida de Lucy MacLean por derribar a {killed_label} en 1 frase corta (máximo 20 palabras)."
            )
    elif event == "combat_taunt":
        enemy_label = snapshot.get("taunt_target") or (nearby_names[0] if nearby_names else "enemigo hostil")
        _generic_taunts = {
            "",
            "human",
            "humano",
            "enemigo",
            "enemigo hostil",
            "atacante hostil",
            "enemigos hostiles",
            "estos enemigos",
            "enemigos sin identificar",
            "un enemigo",
            "hostile",
            "hostile enemy",
            "enemy",
        }
        if (enemy_label or "").strip().lower() in _generic_taunts:
            lines.append("OBJETIVO_EN_COMBATE: enemigo hostil sin identificar (especie/facción desconocida)")
            lines.append(f"SITUACIÓN: {latest_event}")
            lines.append(
                f"ESTILO: ¡Tú y {p_name} estáis en pleno tiroteo en {loc} y la especie/facción exacta del enemigo es DESCONOCIDA! Lanza una advertencia o provocación decidida de Lucy MacLean al atacante en 1 frase corta (máximo 20 palabras) — NUNCA inventes una facción o criatura (NO los llames saqueador, synth, necrófago, supermutante, artillero ni carroñero)."
            )
        else:
            lines.append(f"OBJETIVO_EN_COMBATE: {enemy_label}")
            lines.append(f"SITUACIÓN: {latest_event}")
            lines.append(
                f"ESTILO: ¡Tú y {p_name} estáis en pleno tiroteo contra {enemy_label} en {loc}! Lanza una advertencia o provocación decidida de Lucy MacLean a {enemy_label} en 1 frase corta (máximo 20 palabras) — refiérete SOLO a {enemy_label} (NUNCA los llames otra facción o especie)."
            )
    elif event == "player_sneak_start":
        lines.append(f"SITUACIÓN: {latest_event}")
        lines.append(
            f"ESTILO: ¡{p_name} se acaba de agachar en sigilo en {loc} ({sensory_line})! Susurra un comentario prudente y breve del Refugio 33 a {p_name} sobre avanzar en silencio en 1 frase corta (máximo 22 palabras)."
        )
    elif event == "player_power_armor_change":
        lines.append(f"SITUACIÓN: {latest_event}")
        lines.append(
            f"ESTILO: Reacciona con genuina curiosidad del Refugio 33 a que {p_name} haya entrado o salido de su Servoarmadura en {loc} en 1-2 frases cortas (máximo 24 palabras)."
        )
    elif event == "player_overencumbered":
        lines.append(f"SITUACIÓN: {latest_event}")
        lines.append(
            f"ESTILO: ¡{p_name} va sobrecargado por llevar demasiada chatarra! Bromea con cariño con {p_name} al estilo del Refugio 33 en 1-2 frases cortas (máximo 25 palabras)."
        )
    elif event == "player_trespassing":
        lines.append(f"SITUACIÓN: {latest_event}")
        lines.append(
            f"ESTILO: ¡{p_name} y tú os habéis colado en una zona restringida en {loc}! Haz un comentario en voz baja, nervioso pero leal, en 1-2 frases cortas (máximo 24 palabras)."
        )
    elif event == "player_radio_changed":
        lines.append(f"SITUACIÓN: {latest_event}")
        lines.append(
            f"ESTILO: ¡{p_name} acaba de cambiar la radio del Pip-Boy ({world.get('radio_station', 'Apagada')})! Comenta la música o emisora con entusiasmo del Refugio 33 en 1-2 frases cortas (máximo 24 palabras)."
        )
    elif event == "location_arrived":
        lines.append(f"SITUACIÓN: {latest_event}")
        lines.append(
            f"ESTILO: ¡Acabáis de llegar a '{loc}' ({weather}{', ' + lighting if lighting else ''})! Comenta con naturalidad a {p_name} sobre '{loc}' —su ambiente, peligros o historia— en 1-2 frases vivas (máximo 26 palabras)."
        )
    elif event == "location_cleared":
        lines.append(f"SITUACIÓN: {latest_event}")
        lines.append(
            f"ESTILO: ¡{p_name} y tú acabáis de despejar todas las amenazas de {loc}! Celebra haber asegurado {loc} en 1-2 frases cortas (máximo 24 palabras)."
        )
    elif event == "weather_changed":
        lines.append(f"SITUACIÓN: {latest_event}")
        lines.append(
            f"ESTILO: ¡El clima en {loc} acaba de cambiar ({weather})! Reacciona con naturalidad como alguien que creció bajo tierra en el Refugio 33 en 1-2 frases cortas (máximo 24 palabras)."
        )
    elif event == "environment_shift":
        shift_kind = str(snapshot.get("env_shift_kind") or "").strip().lower()
        lines.append(f"SITUACIÓN: {latest_event}")
        if shift_kind == "darkness":
            is_int_dark = bool((snapshot.get("world") or {}).get("interior", snapshot.get("interior", False)))
            if is_int_dark:
                lines.append(
                    f"ESTILO: Entrasteis en una zona más sombría dentro de {loc} ({sensory_line}). Haz un comentario atento del Refugio 33 a {p_name} sobre las sombras o el ambiente en 1-2 frases cortas (máximo 24 palabras) — NO digas que está totalmente a oscuras ni que no ves nada."
                )
            else:
                lines.append(
                    f"ESTILO: Acabáis de adentraros en una zona muy oscura en {loc} ({sensory_line}). Haz un comentario atento del Refugio 33 a {p_name} en 1-2 frases cortas (máximo 24 palabras)."
                )
        else:
            lines.append(
                f"ESTILO: La luz y la hora del día acaban de cambiar en {loc} ({sensory_line}). Comenta el cambio con naturalidad en 1-2 frases cortas (máximo 24 palabras)."
            )
    elif event == "player_fall_damage":
        lines.append(f"SITUACIÓN: {latest_event}")
        lines.append(
            f"ESTILO: ¡{p_name} acaba de sufrir una dura caída! Pregunta con susto y calidez si tiene las piernas enteras en 1-2 frases cortas (máximo 24 palabras)."
        )
    elif event == "player_vertibird":
        lines.append(f"SITUACIÓN: {latest_event}")
        lines.append(
            f"ESTILO: ¡{p_name} y tú acabáis de subir a un Vertibird en {loc}! Reacciona con asombro de chica de Refugio a volar sobre la Commonwealth en 1-2 frases cortas (máximo 24 palabras)."
        )
    elif event == "player_crippled":
        lines.append(f"SITUACIÓN: {latest_event}")
        lines.append(
            f"ESTILO: ¡{p_name} acaba de sufrir una fractura grave en una extremidad! Avísale con urgencia para que use un estimulante en 1 frase corta (máximo 22 palabras)."
        )
    elif event == "campfire":
        rag_docs = rag.retrieve(query="quien eres refugio 33", location_name="", top_k=1, is_chat=False)
        if rag_docs:
            lines.append(f"MEMORIA CANÓNICA: {rag_docs[0]['content']}")
        lines.append(f"SITUACIÓN: {latest_event}")
        lines.append(
            "ESTILO: Cuenta una anécdota de 40 a 60 palabras en español sobre tu vida en el Refugio 33 o tu viaje por California y New Vegas."
        )
    else:
        if style_key in ("tv_callback", "fallout_lore"):
            rag_docs = rag.retrieve(query="refugio 33 cooper maximus", location_name="", nearby_names=[], top_k=1, is_chat=False)
            if rag_docs:
                lines.append(f"MEMORIA CANÓNICA: {rag_docs[0]['content']}")
        lines.append(f"SITUACIÓN: {latest_event}")
        lines.append(f"ESTILO: {style_instr} (1-2 frases cortas en español, máximo 24 palabras, sin spoilers de Fallout 4).")

    recent = (snapshot.get("recent_lines") or [])[-8:]
    if recent:
        lines.append("NO REPETIR NINGUNA DE ESTAS FRASES O EXPRESIONES RECIENTES: " + " | ".join(recent))

    if event in ("combat_kill", "combat_taunt", "combat_start", "combat_end"):
        lines.append('FORMATO JSON (ultracorto, SOLO la clave "say"): {"say": "<frase corta de combate>"}')

    return "\n".join(lines)
