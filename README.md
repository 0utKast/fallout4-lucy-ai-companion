# Fallout 4 — Lucy MacLean (Vault 33): 100% Local Generative AI & Voice Companion
### Compañera Completa con IA Generativa y Voz en Tiempo Real 100% Local (Ediciones en Inglés y Español)

[![License: MIT](https://img.shields.io/badge/License-MIT%20%28Open%20Permissions%29-brightgreen.svg)](LICENSE)
[![Version: v2.1.1](https://img.shields.io/badge/Version-v2.1.1-blue.svg)](https://www.nexusmods.com/fallout4/mods/110865)
[![Fallout 4 Compatibility](https://img.shields.io/badge/Fallout%204-1.10.163%20%2B%20Next--Gen%2FAE-blue.svg)](#universal-compatibility)
[![100% Local AI](https://img.shields.io/badge/AI%20%26%20Voice-100%25%20Local%20%28Zero%20Cloud%20%2F%20%240%20Cost%29-orange.svg)](#hardware--performance)
[![Hardware Tested](https://img.shields.io/badge/Tested%20On-NVIDIA%20RTX%203060%20%28Mid--Range%29-success.svg)](#hardware--performance)

> **🌍 Language Navigation / Navegación de Idioma:**
> - 🇺🇸 **[English Documentation (Complete Guide, Architecture & Installation)](#english-documentation)**
> - 🇪🇸 **[Documentación en Español (Guía Completa, Arquitectura e Instalación)](#documentación-en-español)**
> - 🎬 **[Watch the Real-Time In-Game Video Showcase on YouTube / Ver Vídeo de Demostración en YouTube](https://youtu.be/JSrjqPxMAB4)**
> - 📦 **[Download on Nexus Mods (Fallout 4 Mod #110865)](https://www.nexusmods.com/fallout4/mods/110865)**
> - 🌐 **[Official Hub & Releases / Portal Oficial — videotutoriales.com](https://videotutoriales.com/)**

[![Watch the Real-Time Showcase on YouTube](https://img.youtube.com/vi/JSrjqPxMAB4/maxresdefault.jpg)](https://youtu.be/JSrjqPxMAB4)

---

<a name="english-documentation"></a>
# 🇺🇸 English Documentation

## 1. Overview: A New Era for In-Game Companions
**Lucy MacLean (Vault 33) — Local Generative AI Companion** brings **Lucy MacLean** from the *Fallout* TV series into **Fallout 4** as a **complete, lore-friendly companion** powered by **real-time, 100% local Generative AI, persistent SQLite RAG memory, and real-time neural voice synthesis**.

Unlike traditional scripted companions limited to a fixed dialogue tree—or cloud-dependent AI mods that require paid API keys and suffer from network lag—this project runs **100% locally on your own PC**:
- **🔒 100% Offline & Zero Cloud Dependency:** No OpenAI/ElevenLabs subscriptions, no API keys, no internet connection required during gameplay, and **$0.00 cost forever**.
- **⚡ Smooth Performance on Mid-Range Hardware (RTX 3060):** Specifically engineered and benchmarked on a **mid-range, previous-generation GPU (NVIDIA GeForce RTX 3060 12 GB + Intel Core i7-12700)**. By running token-streamed LLM inference (`qwen2.5:3b`) and neural TTS (`Kokoro-ONNX 82M`) on CPU P-cores (`num_gpu=0`), **Fallout 4 keeps 100% of your GPU's 3D pipeline and VRAM** with **zero frame drops** (`0.00s` latency on gameplay barks and `~1.8s` Time-To-First-Audio on open-ended live chat).
- **🎙️ Real-Time Microphone Voice Input (`v1.7.0` — Push-to-Talk & Hands-Free VAD):** Talk directly to Lucy through your microphone while playing Fallout 4 with **sub-second local CPU transcription (`~380–420 ms` via `faster-whisper-base` INT8 on CPU, `0 MB` VRAM)**! Hold **`B`**, **`F7`**, or **`MOUSE4`** while playing (Push-to-Talk, zero game focus loss, with a `300 ms` circular pre-roll buffer so your first syllable is never clipped) or toggle **Hands-Free Voice Activity Detection (`VAD`)** with automatic anti-echo mute right from the `F8` HUD header!
- **💬 Seamless In-Game Pip-Boy Chat HUD Overlay + Spoken Voice (v1.1.0):** Open a frameless Vault-Tec Pip-Boy HUD overlay directly inside the lower third of your Fallout 4 screen (via **Option 1 on Lucy's `E` Companion Menu**, the **`[Lucy] 0. Open In-Game Pip-Boy Chat HUD`** Favorites Wheel hotkey, or the bottom-right **`[● PIP-BOY COMMS]`** HUD pill). Type any question, press **`ENTER`**, and with **`Auto-Resume Game: ON`** the HUD automatically hides and returns control to Fallout 4 while Lucy answers you out loud clause-by-clause with in-game subtitles!
- **👄 Dedicated 3D Voice Driver, 3-Tier Lip-Sync & MO2 INI Auto-Setup (`v2.1.0`):** Dedicated `LucyVoiceDriverQuest` (`0x01000805` + `LucyVoiceDriverScript.pex`) with anti-stuck watchdogs (`FlushStuckTalking`), **3-tier Lip-Sync Mode** (`chat_only` / `waveform` / `non_combat`) and **2D Fallback** toggle in Settings UI, Strict 3D menu-exit wait, KoboldCpp `cache_prompt`, calibrated interior light awareness, granular `HumanRace` enemy ID (`SHRT`/`TPLT` + faction tags), and automatic `Fallout4Custom.ini` / `Fallout4Prefs.ini` + **Mod Organizer 2** profile setup.
- **🛡️ Total Engine-Level Friendly-Fire Immunity (`v2.1.1`):** Dual hidden non-playable perks (`PerkLucyNoFriendlyFire` `0x01000881` on Player + `PerkLucyNoPlayerDamage` `0x01000882` on Lucy) applied automatically on load (including existing saves) so stray shots in close combat can never injure or kill you.
- **🧠 Deep Persistent SQLite RAG Memory (TV Series Seasons 1 & 2 + Fallout Lore):** Lucy remembers every detail of her life in Vault 33, her father Hank MacLean's betrayal at Shady Sands, Cooper Howard (The Ghoul) cutting off her finger outside the Super Duper Mart and selling her to Snip-Snip, Maximus, her brother Norm discovering "Bud's Buds" in Vault 31, and her pursuit of Hank to New Vegas—while respecting strict **anti-spoiler rules** so she never spoils Fallout 4 quests you haven't played yet.
- **🤝 Complete Native Fallout 4 Companion Mechanics:**
  - **Vault 111 Exterior Overlook Encounter:** Find Lucy waiting by the exterior control console outside Vault 111 after she tracks your cryogenic pod's depressurization signal from a Vault-Tec terminal in New Vegas.
  - **Interactive Recruitment & Companion Menu (`E`):** Choose whether to recruit her now or leave her waiting at the Vault 111 overlook. When recruited, press **`E`** on her to ask her opinion of your surroundings, hear a story, trade gear (`OpenInventory`), toggle Follow/Wait, check your Affinity score, or dismiss her.
  - **Real-Time Affinity System (`0..1000`) & Permanent Companion Perk:** Reacts in real time to your actions (completing quests, hacking terminals, picking locks, building settlements, upgrading gear vs. murder, pickpocketing, trespassing, or chem addiction) and awards the permanent **"The Golden Rule (Vault 33)"** Perk at `1000 / 1000` Affinity (+100% Speech XP, +100% Location Discovery XP, +15% self-defense damage).
  - **Instant Iconic Voice Barks (`0.00s` Latency):** Pre-cached neural audio for combat start (*"Okey-dokey, let's get to it!"*), post-combat victory (*"All dispatched! Okey-dokey, we made it through in one piece!"*), recruitment, orders, and affinity reactions.

---

## 2. Two 100% Independent Standalone Editions Included
This repository includes **two completely separated, standalone editions** so there is never any language mixing or translation delay:

| Folder | Edition | Voice Engine | In-Game `.esp`/`.ba2` | Live Chat (`F8`) & RAG DB |
| :--- | :--- | :--- | :--- | :--- |
| **[`english_edition/`](english_edition/)** | **100% Pure English Edition** | `af_bella` (`lang="en-us"`) | 100% English Menus, Perk & Journal | 100% English Prompts & 16 English RAG Cards |
| **[`spanish_edition/`](spanish_edition/)** | **100% Pure Spanish Edition (Castellano)** | `ef_dora` (`lang="es"`) | 100% Spanish Menus, Perk & Journal | 100% Spanish Prompts (with `ñ`, accents & `¿¡`) & 16 Spanish RAG Cards |

---

## 3. System Architecture & How It Works

```mermaid
flowchart LR
    subgraph FO4["Fallout 4 Game Engine (100% Vanilla / No F4SE Required)"]
        ESP["LucyCompanionFO4.esp + .ba2\n• Ella Purnell CharGen Face\n• Custom Vault 33 Jumpsuit\n• Vault 111 Overlook Encounter\n• Companion Menu (E) & Affinity"]
        LOG["Papyrus User Log\nLucyCompanionBridge.0.log"]
        ESP -->|"20 Hz Event Telemetry"| LOG
    end

    subgraph BRIDGE["Local Python AI Bridge (CPU P-Cores — 0% GPU Contention)"]
        SRV["server.py + fo4_resolver.py\n(5,537 FormIDs Resolved)"]
        BARKS["barks.py\nPre-Cached Instant Barks\n(0.00s Latency)"]
        RAG["lore_rag.py (SQLite RAG)\nTV Series S1-S2 + Fallout Lore\n(Sub-millisecond BM25 + Context)"]
        LLM["decide.py -> Local Ollama\n(qwen2.5:3b, num_gpu=0)\nClause-by-Clause Token Stream"]
        TTS["voice_local.py -> Kokoro-ONNX\n(af_bella EN / ef_dora ES)\nSynchronous Audio Queue"]
        HUD["hud_subtitle.py\nIn-Game Subtitle Overlay\n+ F8 Live Pip-Boy Chat"]
    end

    LOG --> SRV
    HUD -->|"Player Chat (F8)"| SRV
    SRV -->|"Combat / Orders / Affinity"| BARKS
    BARKS -->|"0.00s WAV"| TTS
    SRV -->|"Open Chat / World Observation"| RAG
    RAG --> LLM
    LLM -->|"First Clause (~1.8s)"| TTS
    LLM -->|"Streaming Text"| HUD
```

---

<a name="hardware--performance"></a>
## 4. Hardware Benchmark & Zero-Cloud Design
One of the core goals of this project is proving that **next-generation interactive AI companions do not require expensive cloud APIs or flagship $2,000 GPUs**:

| Component | Tested Hardware (Mid-Range Setup) | Resource Allocation | Measured Latency |
| :--- | :--- | :--- | :--- |
| **Fallout 4 (Ultra, 1080p/1440p)** | **NVIDIA GeForce RTX 3060 (12 GB)** | **100% Dedicated GPU** (`0 MB` VRAM stolen by AI) | Locked **60 FPS** (0 stutter) |
| **Iconic Gameplay Barks** (`barks.py`) | **Disk WAV Cache -> `winsound`** | `0%` CPU / `0%` GPU | **`0.00s` (`~6–40 ms`)** |
| **Persistent Lore RAG** (`lore_rag.py`) | **SQLite + In-Memory BM25/Bigram** | `< 5 MB` RAM | **`< 1 ms`** |
| **Local LLM Streaming** (`qwen2.5:3b`) | **Intel Core i7-12700 (8 P-Cores)** | `num_gpu=0`, `num_thread=8`, `num_ctx=1536` | **`~13–15 tokens/s`** (`~1.5s` first clause) |
| **Local Neural Voice** (`Kokoro-ONNX 82M`) | **CPU ONNX Runtime** | Synthesizes clause 1 while clause 2 generates | **`~180–250 ms`** per clause (**`~1.8s` total TTFA**) |

---

## 5. Tools & Prerequisites
To run the mod and the local AI bridge on Windows 10/11, you only need free, open-source local tools:

1. **Fallout 4 or Fallout 4 VR (PC — Steam or GOG):**
   - Compatible out of the box with **`1.10.163` (Pre-Next-Gen / GOG)**, **`1.10.980+` (Next-Gen / Anniversary Edition)**, and **Fallout 4 VR** (`setup_fo4_ini.py` and `server.py` automatically detect both `My Games\Fallout4` and `My Games\Fallout4VR`).
   - Requires **only** `Fallout4.esm` (zero DLC, zero Creation Club, and zero F4SE / DLL dependencies).
2. **Local AI & Voice Backend — Choose EITHER Option A (Ollama + Kokoro-ONNX) OR Option B (KoboldCpp All-in-One):**
   - **Option A — [Ollama](https://ollama.com/) (`127.0.0.1:11434`) + [Kokoro-ONNX](https://github.com/thewh1teagle/kokoro-onnx):**
     - Download and install Ollama for Windows, then pull `qwen2.5:3b` (~1.9 GB):
       ```powershell
       ollama pull qwen2.5:3b
       ```
     - Install **[eSpeak NG](https://github.com/espeak-ng/espeak-ng/releases)** (`espeak-ng-X64.msi`) and Python dependencies (`pip install -r requirements.txt`).
     - **Automatic Voice Model Setup (v1.2.0):** On your first run of `python start_lucy_bridge.py`, the bridge automatically downloads the official `kokoro-v1.0.int8.onnx` (`88 MB`) and `voices-v1.0.bin` (`27 MB`) files into `bridge/models/kokoro/` and plays a voice check (*"Okey-dokey, let's get to it!"*). In addition, `LucyCompanionFO4 - Main.ba2` now includes **40 native Fallout 4 `.xwm` voice lines** out of the box so Lucy always speaks in-game even before the AI bridge is started!
   - **Option B — [KoboldCpp](https://github.com/LostRuins/koboldcpp) (`127.0.0.1:5001` Unified LLM + `audio.cpp` TTS):**
     - Load any GGUF language model and enable `audio.cpp` TTS inside `koboldcpp.exe` on default port `5001`.
     - The Bridge (`companion.ini` with `llm_backend = auto` and `tts_backend = auto`, or set explicitly to `koboldcpp`) automatically connects to KoboldCpp's `/v1/chat/completions` and `/api/extra/tts` (`/v1/audio/speech`) endpoints with zero `pip` packages required!

---

## 6. Step-by-Step Installation & Usage (English Edition)

### Step 1: Enable Fallout 4 Papyrus User Logging
Run the included helper script once to ensure `bEnableLogging=1` and `bEnableTrace=1` are set in your `Fallout4Custom.ini`:
```powershell
python english_edition/bridge/setup_fo4_ini.py
```

### Step 2: Install the Mod Files into `Fallout 4\Data`
You can either **copy the pre-built files** from [`english_edition/build_out/`](english_edition/build_out/):
- `LucyCompanionFO4.esp`
- `LucyCompanionFO4 - Main.ba2`
- `LucyCompanionFO4 - Textures.ba2`

into your `Fallout 4\Data` folder and enable `*LucyCompanionFO4.esp` in your mod manager / `plugins.txt`, **OR** run the automated builder/installer script:
```powershell
python english_edition/build_lucy_mod.py --install
```

### Step 3: Start the Local AI Bridge Server (Includes Built-In In-Game HUD Overlay!)
Run **`python start_lucy_bridge.py`** inside the `english_edition` folder (when running from this GitHub repo) or inside `Lucy_AI_Bridge_EN` (when installed from a Nexus/Release ZIP):
- Automatically verifies `Fallout4Custom.ini` (`bEnableTrace=1`) and configures `Fallout4Prefs.ini` (`bBorderless=1`, `bFull Screen=0`) so the **Frameless In-Game Pip-Boy HUD Overlay** renders directly inside your Fallout 4 screen without minimizing the game.

### Step 4: Meet, Recruit & Chat with Lucy Inside Fallout 4!
1. **Meet Lucy Outside Vault 111:** Walk out of Vault 111 (or fast-travel to Vault 111 on an existing save). Lucy is waiting right next to the **Vault 111 exterior elevator control console** (`~12.5m` off the elevator platform). *(You can also use **`[Lucy] 4. Call / Summon Lucy Here`** in your Pip-Boy `Aid` tab to bring her directly to you).*
2. **Recruit Her (`E`):** Walk up to her and press **`E`** to read her story and recruit her as your companion (*"Okey-dokey, let's get to it!"*), or leave her waiting at the Vault 111 overlook until you need her.
3. **Companion Menu (`E`):** Anytime she is traveling with you, press **`E`** on her to open her 8-option Companion Menu (1. Open In-Game Pip-Boy Chat HUD, 2. Ask opinion, 3. Tell story, 4. Trade inventory, 5. Follow/Wait, 6. Check Affinity & Perk, 7. Dismiss).
4. **Seamless In-Game Pip-Boy Chat HUD:** Open the frameless In-Game Chat HUD directly inside Fallout 4 by selecting **Option 1 on Lucy's `E` Menu**, pressing your **Favorites Hotkey** bound to **`[Lucy] 0. Open In-Game Pip-Boy Chat HUD`**, or clicking the **`[● PIP-BOY COMMS: LUCY]`** HUD pill at the bottom-right corner. Type your question and press **`ENTER`**—with **`Auto-Resume Game: ON`**, control returns immediately to Fallout 4 while Lucy speaks her answer out loud!

---
---

<a name="documentación-en-español"></a>
# 🇪🇸 Documentación en Español

## 1. Descripción General: Un Antes y un Después en Compañeros para Videojuegos
**Lucy MacLean (Refugio 33) — Compañera con IA Generativa Local** integra a **Lucy MacLean** (protagonista de la serie de TV *Fallout*, interpretada por Ella Purnell) dentro de **Fallout 4** como una **compañera completa** dotada de **inteligencia artificial generativa en tiempo real, memoria persistente RAG en SQLite y síntesis de voz neuronal 100% local**.

A diferencia de los compañeros tradicionales limitados a frases pregrabadas —o de los mods de IA basados en la nube que exigen pagar suscripciones o claves API externas—, **todo el sistema se ejecuta al 100% en local dentro de tu propio PC**:
- **🔒 100% Local, Sin Nube y Coste Cero (`0 €`):** Sin conexión a servidores externos, sin claves API de pago, sin telemetría y totalmente gratuito para siempre.
- **⚡ Rendimiento Fluido en Tarjetas de Gama Media (Probado en NVIDIA RTX 3060 12 GB):** Diseñado específicamente para funcionar con total fluidez en equipos con gráficas de gama media que no son de última generación (como una **RTX 3060**) junto a un procesador multinúcleo (`i7-12700`). Al asignar la inferencia del modelo de lenguaje (`qwen2.5:3b`) y el motor de voz (`Kokoro-ONNX 82M`) a los núcleos P de la CPU (`num_gpu=0`), **Fallout 4 conserva el 100% de la tarjeta gráfica y su memoria VRAM**, logrando **60 FPS estables**, **`0.00s` de latencia** en frases de combate/órdenes y **`~1.8s` hasta el primer audio (TTFA)** en conversación libre.
- **🎙️ Entrada de Voz por Micrófono en Tiempo Real (`v1.7.0` — Pulsar para Hablar y Manos Libres VAD):** Habla directamente con Lucy a través de tu micrófono mientras juegas a Fallout 4 con **transcripción local en menos de medio segundo (`~380–420 ms` con `faster-whisper-base` INT8 en CPU y `0 MB` de VRAM)**. Mantén pulsado **`B`**, **`F7`** o **`MOUSE4`** mientras juegas (modo *Push-to-Talk* sin perder jamás el control del juego y con búfer circular *pre-roll* de `300 ms` para no cortar la primera sílaba) o activa el modo **Manos Libres (`VAD`)** con bloqueo automático de eco desde la cabecera del HUD `F8`.
- **💬 Conversación Abierta en Tiempo Real (`F8`) con Voz:** Pulsa **`F8`** en cualquier momento para abrir una ventana estilo Pip-Boy, escribe cualquier pregunta o comentario (con soporte completo para tildes, `ñ` y `¿¡`) y escucha a Lucy responderte con su voz en tiempo real cláusula por cláusula.
- **👄 Driver Dedicado de Voz 3D, Lip-Sync en 3 Niveles e INIs MO2 (`v2.1.0`):** Quest dedicada `LucyVoiceDriverQuest` (`0x01000805` + `LucyVoiceDriverScript.pex`) con watchdog anti-bloqueo (`FlushStuckTalking`), **Modo Lip-Sync en 3 niveles** (`chat_only` / `waveform` / `non_combat`) y botón de respaldo 2D en Ajustes, espera de salida de menú en modo 3D estricto, `cache_prompt` en KoboldCpp, calibración de luz interior, identificación granular de enemigos (`SHRT`/`TPLT` + facción/servoarmadura) y auto-configuración de INIs en perfiles de **Mod Organizer 2**.
- **🛡️ Inmunidad Total contra Fuego Amigo a Nivel de Motor (`v2.1.1`):** Doble perk oculto no jugable (`PerkLucyNoFriendlyFire` `0x01000881` en el jugador + `PerkLucyNoPlayerDamage` `0x01000882` en Lucy) aplicado automáticamente al cargar (incluidas partidas guardadas previas) para que sus disparos cercanos jamás puedan herirte ni matarte.
- **🧠 Memoria Persistente RAG en SQLite (Temporadas 1 y 2 de la Serie + Lore de Fallout):** Lucy recuerda con precisión toda su vida en el Refugio 33, el secuestro y la traición de su padre Hank MacLean en Shady Sands, cómo Cooper Howard (El Necrófago) la torturó, le cortó el dedo índice frente al Super Duper Mart y la vendió a *Snip-Snip*, su viaje con Maximus, el descubrimiento de su hermano Norm en el Refugio 31 (*«Los Colegas de Bud»*) y su llegada a New Vegas, manteniendo además **protección estricta contra spoilers** de las misiones de Fallout 4 que aún no hayas jugado.
- **🤝 Mecánicas Completas de Compañera de Fallout 4:**
  - **Encuentro e Historia en la Explanada Exterior del Refugio 111:** Lucy te espera junto al puesto de control exterior del ascensor del Refugio 111 tras haber rastreado la señal de apertura de tu cápsula criogénica desde una terminal de Vault-Tec en New Vegas.
  - **Menú de Reclutamiento y Menú de Compañera al pulsar `E`:** Decide al conocerla si quieres que viaje contigo (*«¡Oki-doki, vamos al lío!»*) o que te espere allí para más adelante. Una vez reclutada, pulsa **`E`** sobre ella para pedirle opinión sobre el lugar actual, escuchar una historia, intercambiar equipo (`OpenInventory`), alternar *Seguirme / Esperar aquí*, consultar vuestra Afinidad o despedirla.
  - **Sistema de Afinidad en Tiempo Real (`0..1000`) y Ventaja Especial Permanente:** Reacciona al instante ante tus acciones (completar misiones, hackear terminales, forzar cerraduras, mejorar equipo o construir en asentamientos frente a asesinatos, robos, allanamientos o adicciones) y al llegar a `1000 / 1000` te otorga la ventaja permanente **«La Regla de Oro (Refugio 33)»** (doble de XP en persuasión y al descubrir ubicaciones + +15% de daño en defensa propia).
  - **Frases Icónicas Instantáneas fuera del Chat (`0.00s` de latencia):** Audios pre-cacheados para el inicio de combate (*«¡Oki-doki, vamos al lío! ¡Intentemos no perder ningún dedo esta vez!»*), fin de combate al estilo Codsworth (*«¡Todo despachado! ¡Oki-doki, hemos salido de una pieza!»*), órdenes y reacciones de afinidad.

---

## 2. Dos Ediciones 100% Independientes Incluidas
El repositorio incluye **dos ediciones autónomas y separadas** para garantizar cero mezclas de idioma y máxima velocidad:
- **[`spanish_edition/`](spanish_edition/) (Edición Íntegra en Español):** Plugin `.esp`/`.ba2` en español, voz femenina en español (`ef_dora`, `lang="es"`), base RAG en español y ventana de chat `F8` en español.
- **[`english_edition/`](english_edition/) (Edición Íntegra en Inglés):** Plugin `.esp`/`.ba2` en inglés, voz femenina en inglés (`af_bella`, `lang="en-us"`), base RAG en inglés y ventana de chat `F8` en inglés.

---

## 3. Herramientas Necesarias e Instalación Paso a Paso (Edición en Español)

### Requisitos Previos (100% Gratuitos y Locales)
1. **Fallout 4 para PC (Steam o GOG):** Compatible de forma nativa tanto con la versión **`1.10.163`** como con **`1.10.980+` (Next-Gen / AE)**. Solo requiere `Fallout4.esm` (sin DLCs, sin Creation Club y sin F4SE).
2. **[Ollama](https://ollama.com/):** Instálalo en Windows y descarga el modelo ligero `qwen2.5:3b` (~1.9 GB):
   ```powershell
   ollama pull qwen2.5:3b
   ```
3. **[eSpeak NG](https://github.com/espeak-ng/espeak-ng/releases):** Instala el paquete `espeak-ng-X64.msi` en su ruta por defecto (`C:\Program Files\eSpeak NG`).
4. **Python 3.10+:** Instala las dependencias ligeras desde la carpeta del puente:
   ```powershell
   pip install -r requirements.txt
   ```
   - **Descarga Automática de Voz en `v1.2.0` + 40 Líneas `.xwm` Nativas en el `.ba2`:** Al ejecutar por primera vez `python iniciar_lucy_bridge.py`, el puente descarga automáticamente los archivos oficiales `kokoro-v1.0.int8.onnx` (`88 MB`) y `voices-v1.0.bin` (`27 MB`) en `bridge/models/kokoro/` y reproduce una prueba de sonido (*«¡Oki-doki, vamos al lío!»*). Además, `LucyCompanionFO4 - Main.ba2` incorpora **40 líneas de voz `.xwm` nativas de Fallout 4** para que Lucy tenga voz dentro del juego desde el primer segundo incluso si aún no has abierto la terminal del puente de IA.

### Paso 1: Activar el Log de Usuario de Papyrus en Fallout 4
Ejecuta una sola vez el script de configuración automática:
```powershell
python spanish_edition/bridge/setup_fo4_ini.py
```

### Paso 2: Instalar los Archivos del Mod en `Fallout 4\Data`
Puedes copiar directamente los 3 archivos ya compilados de [`spanish_edition/build_out/`](spanish_edition/build_out/) (`LucyCompanionFO4.esp`, `LucyCompanionFO4 - Main.ba2` y `LucyCompanionFO4 - Textures.ba2`) a tu carpeta `Fallout 4\Data`, o ejecutar el instalador automático:
```powershell
python spanish_edition/build_lucy_mod.py --install
```

### Paso 3: Iniciar el Servidor Puente de IA Local (¡Con HUD Integrado en Pantalla!)
Ejecuta **`python iniciar_lucy_bridge.py`** dentro de la carpeta `spanish_edition` (si ejecutas desde este repositorio de GitHub) o dentro de `Lucy_AI_Bridge_ES` (si instalaste desde el ZIP oficial).
- Configura automáticamente `Fallout4Custom.ini` (`bEnableTrace=1`) y `Fallout4Prefs.ini` (`bBorderless=1`, `bFull Screen=0`) para que el **HUD de Chat y Subtítulos Pip-Boy sin bordes** se dibuje directamente dentro de la pantalla de Fallout 4.

### Paso 4: ¡Juega, Recluta a Lucy y Chatea Dentro de Fallout 4!
1. **Encuentro en el Refugio 111:** Al salir del ascensor del Refugio 111 (o viajando rápido al Refugio 111 en tu partida actual), encontrarás a Lucy esperando junto a la consola de control exterior del Refugio 111. *(También puedes usar el objeto **`[Lucy] 4. Llamar / Acercar a Lucy aquí`** en la pestaña `Ayuda` de tu Pip-Boy).*
2. **Reclutamiento y Menú de Compañera (`E`):** Pulsa **`E`** sobre ella para conocer su historia, reclutarla como compañera o darle órdenes e intercambiar inventario.
3. **Chat HUD Pip-Boy Integrado en Pantalla (v1.1.0):** Abre el HUD de Chat sin bordes directamente dentro de Fallout 4 eligiendo la **Opción 1 del menú `E` de Lucy**, asignando **`[Lucy] 0. Abrir Chat HUD Pip-Boy en Pantalla`** a una tecla de Favoritos (`Q`), o pulsando la píldora **`[● COMMS PIP-BOY: LUCY]`** abajo a la derecha. Escribe tu pregunta y pulsa **`ENTER`**: con **`Volver al Juego: SÍ`**, el HUD se oculta al instante devolviendo el control a Fallout 4 mientras Lucy te responde en voz alta y con subtítulos en pantalla.

---

<a name="universal-compatibility"></a>
## 📜 Open Modding Policy, Universal Compatibility & Credits
- **100% Open Permissions (MIT License):** Free to use, modify, translate, and redistribute.
- **Universal Fallout 4 Compatibility:** Built with `HEDR v1.0` and `BA2 v1` (`GNRL` & `DX10 v1`) for native compatibility across Fallout 4 `1.10.163` and `1.10.980+` (Next-Gen/AE) with zero Creation Club and zero F4SE dependencies.
- **Optional Performance Tip (F4SE Users with Heavy Script Load Orders):** If you run heavily scripted load orders (such as *Sim Settlements 2*), check out [**Faster Papyrus**](https://www.nexusmods.com/fallout4/mods/112641) by **Asciim0v** (thanks to **coolness11** for sharing real-world before/after benchmarks: ~95–99% lower `loop_ms`/`papyrus_ms`, zero `papyrus_stale` combat drops, and faster `.fuz` 3D handshakes). **COMPATIBILITY WARNING:** Use **v1.0.0 or v1.0.1 only** (Old Files) — **avoid v1.0.2**, which currently blocks Papyrus bridge snapshots (`no_snap`) so Lucy cannot speak in Strict 3D mode until fixed upstream. **Lucy MacLean AI Companion intentionally remains 100% Vanilla / Zero F4SE** and does NOT bundle or require *Faster Papyrus* (an independent GPL-3.0 F4SE + Address Library engine DLL, safe to add/remove mid-playthrough as an optional choice). *(Consejo opcional: si usas F4SE con listas muy scriptadas, puedes probar [Faster Papyrus](https://www.nexusmods.com/fallout4/mods/112641) usando **solo v1.0.0 o v1.0.1 — evita v1.0.2 por el fallo `no_snap`**; este mod sigue siendo 100 % Vanilla y sin F4SE).*
- **Full Credits:** See **[CREDITS.md](CREDITS.md)** for full attribution to **Bagomojo** (`rdr2-companion`), **Ollama / Qwen**, **Kokoro-ONNX**, **eSpeak NG**, and **Bethesda Game Studios**.
