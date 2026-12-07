# Lucy MacLean — Vault 33 Generative AI Companion (`LucyCompanionFO4`)

> *"Okey-dokey! My name is Lucy MacLean of Vault 33. I'm qualified in intermediate irrigation, moral conflict resolution, and basic rifle marksmanship—and I'm sure if we follow the Golden Rule, we'll get through the Commonwealth just fine!"*

A **100% Local Generative AI Companion Mod** for **Fallout 4**, inspired by [`Bagomojo/rdr2-companion`](https://github.com/Bagomojo/rdr2-companion) and powered locally by **Ollama (`qwen2.5:7b`)** + **Kokoro-ONNX Synchronous Streaming TTS**.

---

## Key Features

1. **100% Local Execution (Zero Cloud API Costs):**
   - **LLM Brain:** Runs locally on your GPU via **Ollama (`qwen2.5:7b`)** using structured JSON outputs (`DECISION_SCHEMA`), keeping ~6.7 GB of VRAM free on a 12 GB RTX 3060 and generating responses at **~50–59 tokens/s** (~1.8s total latency).
   - **Synchronous Streaming Neural Voice (`kokoro-onnx`):** Runs on CPU (**0 MB VRAM overhead**) at ~5x real-time speed. Lucy splits her response into clauses and starts speaking the first clause in **~250–350 ms** while synthesizing the rest in a background queue.
   - **Real-Time Microphone Voice Input (`faster-whisper-base` INT8 CPU + `winmm.dll`):** Speak directly to Lucy through your microphone while playing Fallout 4 with **~380–420 ms** local CPU transcription and **0 MB VRAM overhead**! Hold **`B`**, **`F7`**, or **`MOUSE4`** (Push-to-Talk, default) without ever losing game focus, or switch to **Hands-Free Voice Activity Detection (`VAD`)** right from the `F8` Pip-Boy HUD header!
   - **Click-Through Fallout 4 HUD Subtitle Overlay:** Displays Lucy's lines in classic Vault-Tec green/amber at the bottom of your screen (`WS_EX_TRANSPARENT | WS_EX_TOPMOST`).

2. **Authentic Lucy MacLean Persona & Lore Expertise:**
   - **Vault 33 Wholesome Optimism:** Polite, earnest, slightly scandalized by surface savagery (*"Oh, sugar!"*, *"Goodness gracious!"*), and devoted to the **Golden Rule**—while gradually getting tougher as she survives the Wasteland with you.
   - **Fallout TV Series & Classic Fallout Lore Expert:** Knows the full story of **Vaults 31, 32, and 33** (*Bud's Buds*, Bud Askins' brain-on-a-Roomba, her father Hank MacLean, her brother Norm, Lee Moldaver, Siggi Wilzig & CX404/ Dogmeat, Cooper Howard / The Ghoul, Maximus, Snip-Snip at the Super Duper Mart, Vault 4, and the fall of Shady Sands) as well as **classic Fallout (1997)** history (Vault 13's broken Water Chip, Vault 15, Necropolis, Mariposa's FEV vats, and The Master).
   - **10 Rotating Line Styles & 4-Gram Anti-Repeat Filter:** Rotates between `vault_rule`, `tv_callback`, `golden_rule`, `fallout_lore`, `polite_horror`, `okey_dokey`, `player_tease`, `body_complaint`, `naive_question`, and `callback`, and blocks repeated 4-word phrases across sessions.
   - **Persistent Relationship & Memory Journal (`bridge/state/lucy.json`):** Tracks `trust` (0–100), `respect` (0–100), and a persistent first-person memory journal summarized at the end of every play session.

3. **Custom Screen-Accurate 3D Ella Purnell / Vault 33 Appearance (`v1.9.1` Overhaul):**
   - **Custom 3D Facial & Doe-Eye Sculpt (`LucyHead.nif`, `LucyEyes.nif`, `LucyLashes.nif`):** Binary-patched 3D mesh sculpt featuring closer-set, soulful round doe-eyes, de-hooded *pretarsal* upper eyelids, dainty softly upturned nose, Ella Purnell's signature broad U-rounded feminine chin & wide-oval jawline, and plush Cupid's bow lips—while preserving 100% of `.tri` blinking/expressions and real-time `.fuz` lip-sync!
   - **Custom 2K Skin/Makeup & HD Chestnut-Olive-Hazel Eyes (`LucyHead_d/n/s.dds`, `LucyEyeHazel_d.dds`):** Confident feathered dark-espresso brows, warm terracotta-rose mucosal waterline, subtle nose/cheek micro-freckles, signature lower-left-cheek beauty mark, and +26% warm chestnut-olive-hazel doe-irises with zero neck seam.
   - **Custom `LucyVault33Hair` Hairstyle:** Center-parted cheekbone-grazing curtain bangs, bouncy pulled-back wavy ponytail, and delicate loose neck tendrils (`HairColor18DeepBrown`), paired with her custom **Vault 33 Jumpsuit** (`ArmoVault33LucyJumpsuit`, gold **`33`** on back and collar), Pip-Boy, and asymmetric right leather arm bracer.
   - **Bonus Player Suit:** A second **Vault 33 Jumpsuit** is automatically added to your inventory so you can match Lucy if you wish!

4. **Universal Fallout 4 Compatibility (`1.10.163` + Next-Gen / AE `1.10.980+`):**
   - **`HEDR v1.0`**, **`BA2 v1` (`GNRL` & `DX10`)**, **0 Creation Club requirements**, and **0 F4SE requirements**.
   - Works on pure Vanilla Fallout 4 by logging native `GetFormID()` integers from Papyrus and resolving **5,526+** Fallout 4 Locations, Cells, Worldspaces, Weather types, Weapons, NPCs, and Creature Races via `bridge/fo4_resolver.py`.

---

## How to Play (Quick Start)

### Step 1 — Start the Local AI Bridge (Before or During Fallout 4)
Double-click or run in an external terminal:
```bat
c:\proyectos_python\Mods_Fallout\lucy_companion_fo4\iniciar_lucy_bridge.cmd
```
This launcher automatically:
1. Configures `Documents\My Games\Fallout4\Fallout4Custom.ini` to enable `[Papyrus]` user log output (`bEnableLogging=1`, `bEnableTrace=1`).
2. Starts `ollama serve` in the background if it isn't already running.
3. Starts the local bridge (`bridge/server.py`) watching `Documents\My Games\Fallout4\Logs\Script\User\LucyCompanionBridge.0.log`, initializes **Kokoro-ONNX**, and opens the transparent **HUD Subtitle Overlay**.

### Step 2 — Meet & Interact with Lucy in Fallout 4
The mod (`LucyCompanionFO4.esp`, `LucyCompanionFO4 - Main.ba2`, `LucyCompanionFO4 - Textures.ba2`) is already installed in your `Fallout 4\Data` folder and enabled in `plugins.txt`.

When you load any save (or exit Vault 111):
- **Lucy MacLean** spawns near the **Sanctuary Hills Bridge** (and automatically teleports to your side if you load a save elsewhere in the Commonwealth).
- Open your **Pip-Boy -> `[INV]` -> `[AID]`** tab. You will find **4 reusable `[Lucy]` command holotapes/transponders** at the top of your Aid list (you can favorite them to your D-Pad / number hotkeys!):
  1. **`[Lucy] 1. Ask Lucy's Thoughts`:** Ask Lucy to comment immediately on your current location, weather, enemies, or weapon.
  2. **`[Lucy] 2. Toggle Follow / Wait Here`:** Switch Lucy between following you (`[FOLLOWING]`) and holding position (`[WAITING]`).
  3. **`[Lucy] 3. Vault 33 & TV Lore Chat`:** Ask Lucy to share a longer story about Vault 33, her father Hank, her brother Norm, The Ghoul, Maximus, or Vault-Tec's history.
  4. **`[Lucy] 4. Summon Lucy to My Side`:** Instantly teleport Lucy to your side if she gets stuck or falls behind.

In addition to manual commands, Lucy automatically reacts every **30 seconds** (`heartbeat`) and triggers immediate reactions on **Combat Start**, **Combat End**, **Location Changes**, **Radiation Storms**, and **Low Player Health / High Rads**.

---

## Auditioning & Switching Lucy's Kokoro Voice

We generated 6 English voice audition files in [`bridge/voice_samples/`](file:///c:/proyectos_python/Mods_Fallout/lucy_companion_fo4/bridge/voice_samples):
- **`af_bella` (Default):** Energetic, bright, youthful American female voice that fits Lucy MacLean's Vault 33 personality best.
- **`lucy_blend`:** Custom weighted blend (`55% af_heart + 30% af_bella + 15% af_sky`).
- **`af_heart`:** Warm, expressive American female voice.
- **`af_sky`:** Bright, bubbly, naive American female voice.
- **`af_sarah`:** Articulate, polite Vault-committee voice.
- **`bf_emma`:** Crisp British female voice.

To switch voices at any time, edit [`bridge/companions/lucy/companion.ini`](file:///c:/proyectos_python/Mods_Fallout/lucy_companion_fo4/bridge/companions/lucy/companion.ini):
```ini
kokoro_voice = af_bella
```

---

## Project Structure

```text
lucy_companion_fo4/
├── iniciar_lucy_bridge.cmd          # One-click launcher (INI check + Ollama + Bridge + HUD + Voice)
├── build_lucy_mod.py                # Builds & installs LucyCompanionFO4.esp + Main.ba2 + Textures.ba2
├── CREDITS.md                       # Open Modding Policy & Full Attribution (Bagomojo, Kokoro, Qwen)
├── README.md                        # User & Developer Guide
├── build_out/                       # Compiled Fallout 4 Mod Files (also installed in Fallout 4\Data)
│   ├── LucyCompanionFO4.esp
│   ├── LucyCompanionFO4 - Main.ba2
│   └── LucyCompanionFO4 - Textures.ba2
├── papyrus_src/                     # 6 Fallout 4 Papyrus Scripts (.psc)
└── bridge/                          # 100% Local Python AI Bridge
    ├── server.py                    # Log watcher, HTTP server, LINE_STYLES & anti-repeat engine
    ├── decide.py                    # Local Ollama (qwen2.5:7b) client with JSON Schema enforcement
    ├── fo4_resolver.py              # Resolves 5,526+ Fallout 4 FormIDs without F4SE
    ├── voice_local.py               # Synchronous clause-streaming Kokoro-ONNX TTS engine
    ├── hud_subtitle.py              # Click-through topmost Fallout 4 HUD subtitle overlay
    ├── memory.py                    # End-of-session LLM memory recap into state/lucy.json
    ├── test_scenarios.py            # Offline end-to-end test suite (5 Fallout 4 scenarios + voice)
    ├── audition_voices.py           # Generates WAV samples in bridge/voice_samples/
    └── companions/lucy/
        ├── companion.ini            # Model, voice, speed & cooldown settings
        └── persona.md               # Lucy MacLean's full Vault 33 & Fallout TV lore persona
```
