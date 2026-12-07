"""
Vault 33 Pip-Boy Comms — Graphical Lore & Backstory Editor for Lucy MacLean (English Edition).
Allows players to view, edit, add, or delete Lucy's SQLite RAG memory cards and core persona.md
via a friendly Pip-Boy GUI without manually editing JSON syntax, and hot-reloads
the SQLite RAG index in real time.
"""

from __future__ import annotations

import json
from pathlib import Path
import re
import tkinter as tk
from tkinter import messagebox
import lore_rag
import personas

HERE = Path(__file__).resolve().parent
KB_DIR = HERE / "lore_kb"
MAIN_KB_FILE = KB_DIR / "tv_series_s1_s2.json"
CUSTOM_KB_FILE = KB_DIR / "custom_lore.json"
GLOBAL_CUSTOM_KB_FILE = Path.home() / ".lucy_ai_bridge" / "custom_lore.json"
PERSONA_FILE = HERE / "companions" / "lucy" / "persona.md"
PERSONA_CUSTOM_LOCAL = HERE / "companions" / "lucy" / "persona_custom.md"
PERSONA_CUSTOM_GLOBAL = Path.home() / ".lucy_ai_bridge" / "persona_custom.md"

COMMONWEALTH_CROSSING_TEMPLATE = {
    "id": "lucy_commonwealth_journey_vault111",
    "pack": "tv_series_s1_s2",
    "category": "lucy_backstory",
    "title": "How I Traveled East from New Vegas to the Commonwealth & Vault 111",
    "keywords": [
        "boston", "commonwealth", "vault 111", "how did you get here", "east coast",
        "why are you here", "travel", "caravan", "vertibird", "vault-tec"
    ],
    "keywords_en": [
        "boston", "commonwealth", "vault 111", "how did you get here", "east coast",
        "why are you here", "travel", "caravan", "vertibird", "vault-tec"
    ],
    "keywords_es": [
        "boston", "commonwealth", "refugio 111", "como llegaste", "costa este", "viaje"
    ],
    "content": (
        "After my father Hank wiped his own memory in New Vegas, I found encrypted Vault-Tec coordinates "
        "in his Enclave terminal pointing east to the Commonwealth and Vault 111. Determined to uncover "
        "what Vault-Tec did here—and hoping to find fellow Vault Dwellers who still believe in rebuilding "
        "the surface with decency—I joined an eastbound trading caravan and Brotherhood supply route across "
        "the ruins of America until I reached Sanctuary Hills and Vault 111."
    ),
    "summary": (
        "I followed encrypted Vault-Tec coordinates from Hank's New Vegas terminal east to the Commonwealth "
        "and Vault 111 to uncover Vault-Tec's secrets and travel alongside a fellow Vault Dweller."
    ),
}


def _slugify(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "_", (text or "custom_card").lower()).strip("_")
    return f"lucy_{s[:40]}" if not s.startswith("lucy_") else s[:48]


def open_lore_editor(parent: tk.Misc | None = None) -> tk.Misc:
    is_standalone = parent is None
    win = tk.Tk() if is_standalone else tk.Toplevel(parent)
    win.title("Vault 33 Pip-Boy Comms // Lucy MacLean Graphical Lore & Persona Editor")
    win.geometry("1120x720")
    win.minsize(920, 580)
    win.configure(bg="#08110B")
    if not is_standalone:
        win.attributes("-topmost", True)

    p_name = personas.player_name().strip() or "Vault Dweller"
    cards: list[dict] = []
    canonical_snapshots: dict[str, str] = {}
    default_persona_text: str = ""
    current_idx: list[int] = [-1]
    mode_var = tk.StringVar(value="cards")

    def _load_cards() -> None:
        nonlocal cards, canonical_snapshots, default_persona_text
        KB_DIR.mkdir(parents=True, exist_ok=True)
        if PERSONA_FILE.exists() and not PERSONA_CUSTOM_LOCAL.exists() and not PERSONA_CUSTOM_GLOBAL.exists():
            try:
                default_persona_text = PERSONA_FILE.read_text(encoding="utf-8").strip()
            except Exception:
                pass
        lore_rag.sync_update_safe_lore_and_persona()
        if MAIN_KB_FILE.exists():
            try:
                cards = json.loads(MAIN_KB_FILE.read_text(encoding="utf-8"))
            except Exception as e:
                messagebox.showerror("Load Error", f"Could not parse {MAIN_KB_FILE.name}:\n{e}", parent=win)
                cards = []
        else:
            cards = []

        canonical_snapshots = {
            c["id"]: json.dumps(c, sort_keys=True, ensure_ascii=False)
            for c in cards
            if isinstance(c, dict) and c.get("id")
        }

        if CUSTOM_KB_FILE.is_file():
            try:
                custom_cards = json.loads(CUSTOM_KB_FILE.read_text(encoding="utf-8"))
                if isinstance(custom_cards, list):
                    idx_by_id = {c.get("id"): i for i, c in enumerate(cards) if isinstance(c, dict) and c.get("id")}
                    for cc in custom_cards:
                        if not isinstance(cc, dict) or not cc.get("id"):
                            continue
                        cid = cc["id"]
                        if cid in idx_by_id:
                            cards[idx_by_id[cid]] = cc
                        else:
                            idx_by_id[cid] = len(cards)
                            cards.append(cc)
            except Exception:
                pass

    _load_cards()

    header = tk.Frame(win, bg="#0D1F14", padx=14, pady=10, highlightbackground="#26FF7E", highlightthickness=1)
    header.pack(side="top", fill="x")

    tk.Label(
        header,
        text="⚡ VAULT 33 PIP-BOY COMMS // LUCY MACLEAN AI LORE & PERSONA EDITOR",
        font=("Consolas", 13, "bold"),
        fg="#26FF7E",
        bg="#0D1F14",
    ).pack(side="left")

    status_var = tk.StringVar(value=f"Loaded {len(cards)} lore cards from {MAIN_KB_FILE.name}")
    tk.Label(
        header,
        textvariable=status_var,
        font=("Consolas", 10),
        fg="#FFD54F",
        bg="#0D1F14",
    ).pack(side="right")

    toolbar = tk.Frame(win, bg="#08110B", padx=14, pady=8)
    toolbar.pack(side="top", fill="x")

    body = tk.Frame(win, bg="#08110B", padx=14, pady=4)
    body.pack(side="top", fill="both", expand=True)

    cards_frame = tk.Frame(body, bg="#08110B")
    persona_frame = tk.Frame(body, bg="#08110B")

    left_pane = tk.Frame(cards_frame, bg="#0D1911", width=340, highlightbackground="#1B3B26", highlightthickness=1, padx=8, pady=8)
    left_pane.pack(side="left", fill="y", padx=(0, 10))
    left_pane.pack_propagate(False)

    tk.Label(
        left_pane,
        text="MEMORY CARDS (Click to Edit)",
        font=("Consolas", 11, "bold"),
        fg="#26FF7E",
        bg="#0D1911",
        anchor="w",
    ).pack(side="top", fill="x", pady=(0, 6))

    list_frame = tk.Frame(left_pane, bg="#0D1911")
    list_frame.pack(side="top", fill="both", expand=True)

    list_scroll = tk.Scrollbar(list_frame, bg="#0D1911")
    list_scroll.pack(side="right", fill="y")

    card_listbox = tk.Listbox(
        list_frame,
        font=("Segoe UI Semibold", 10),
        bg="#08110B",
        fg="#E8F5E9",
        selectbackground="#26FF7E",
        selectforeground="#08110B",
        activestyle="none",
        relief="flat",
        yscrollcommand=list_scroll.set,
    )
    card_listbox.pack(side="left", fill="both", expand=True)
    list_scroll.config(command=card_listbox.yview)

    btn_box = tk.Frame(left_pane, bg="#0D1911", pady=6)
    btn_box.pack(side="bottom", fill="x")

    right_pane = tk.Frame(cards_frame, bg="#0D1911", highlightbackground="#1B3B26", highlightthickness=1, padx=14, pady=12)
    right_pane.pack(side="left", fill="both", expand=True)

    tk.Label(
        right_pane,
        text="Card Title (Shown in Lucy's Memory Header):",
        font=("Consolas", 10, "bold"),
        fg="#FFD54F",
        bg="#0D1911",
        anchor="w",
    ).pack(side="top", fill="x")

    title_var = tk.StringVar()
    title_entry = tk.Entry(
        right_pane,
        textvariable=title_var,
        font=("Segoe UI Semibold", 12),
        bg="#13261A",
        fg="#FFFFFF",
        insertbackground="#26FF7E",
        relief="flat",
    )
    title_entry.pack(side="top", fill="x", ipady=5, pady=(2, 10))

    tk.Label(
        right_pane,
        text="Trigger Keywords / Phrases (comma-separated words or phrases that activate this memory):",
        font=("Consolas", 10, "bold"),
        fg="#FFD54F",
        bg="#0D1911",
        anchor="w",
    ).pack(side="top", fill="x")

    kw_var = tk.StringVar()
    kw_entry = tk.Entry(
        right_pane,
        textvariable=kw_var,
        font=("Consolas", 11),
        bg="#13261A",
        fg="#69F0AE",
        insertbackground="#26FF7E",
        relief="flat",
    )
    kw_entry.pack(side="top", fill="x", ipady=5, pady=(2, 10))

    tk.Label(
        right_pane,
        text=f"First-Person Lore & Backstory Content (Write in Lucy's voice: 'I', 'my', addressing '{p_name}'):",
        font=("Consolas", 10, "bold"),
        fg="#FFD54F",
        bg="#0D1911",
        anchor="w",
    ).pack(side="top", fill="x")

    content_frame = tk.Frame(right_pane, bg="#13261A", highlightbackground="#26FF7E", highlightthickness=1)
    content_frame.pack(side="top", fill="both", expand=True, pady=(4, 8))

    content_scroll = tk.Scrollbar(content_frame, bg="#13261A")
    content_scroll.pack(side="right", fill="y")

    content_text = tk.Text(
        content_frame,
        font=("Segoe UI", 12),
        bg="#13261A",
        fg="#FFFFFF",
        insertbackground="#26FF7E",
        relief="flat",
        wrap="word",
        padx=10,
        pady=10,
        undo=True,
        yscrollcommand=content_scroll.set,
    )
    content_text.pack(side="left", fill="both", expand=True)
    content_scroll.config(command=content_text.yview)

    # --- PERSONA VIEW ---
    tk.Label(
        persona_frame,
        text="Core Personality & Bio Rules (bridge/companions/lucy/persona.md):",
        font=("Consolas", 11, "bold"),
        fg="#FFD54F",
        bg="#08110B",
        anchor="w",
    ).pack(side="top", fill="x", pady=(0, 6))

    persona_text = tk.Text(
        persona_frame,
        font=("Consolas", 11),
        bg="#13261A",
        fg="#E8F5E9",
        insertbackground="#26FF7E",
        relief="flat",
        wrap="word",
        padx=12,
        pady=12,
        undo=True,
    )
    persona_text.pack(side="top", fill="both", expand=True)
    if PERSONA_FILE.exists():
        persona_text.insert("1.0", PERSONA_FILE.read_text(encoding="utf-8"))

    def _save_current_card_to_memory() -> None:
        idx = current_idx[0]
        if 0 <= idx < len(cards):
            t = title_var.get().strip() or "Untitled Memory Card"
            kws = [k.strip().lower() for k in kw_var.get().split(",") if k.strip()]
            body_txt = content_text.get("1.0", "end").strip()
            cards[idx]["title"] = t
            cards[idx]["keywords"] = kws
            cards[idx]["keywords_en"] = kws
            if not cards[idx].get("keywords_es"):
                cards[idx]["keywords_es"] = kws
            cards[idx]["content"] = body_txt
            cards[idx]["summary"] = body_txt[:220]
            if not cards[idx].get("id"):
                cards[idx]["id"] = _slugify(t)
            if not cards[idx].get("pack"):
                cards[idx]["pack"] = "tv_series_s1_s2"
            card_listbox.delete(idx)
            card_listbox.insert(idx, f"{idx + 1:02d}. {t}")

    def _refresh_listbox(select_idx: int = 0) -> None:
        card_listbox.delete(0, "end")
        for i, c in enumerate(cards):
            card_listbox.insert("end", f"{i + 1:02d}. {c.get('title', c.get('id', 'Card'))}")
        if cards:
            sel = max(0, min(len(cards) - 1, select_idx))
            card_listbox.selection_set(sel)
            card_listbox.see(sel)
            _load_card_into_editor(sel)
        else:
            current_idx[0] = -1
            title_var.set("")
            kw_var.set("")
            content_text.delete("1.0", "end")

    def _load_card_into_editor(idx: int) -> None:
        if not (0 <= idx < len(cards)):
            return
        current_idx[0] = idx
        c = cards[idx]
        title_var.set(c.get("title", ""))
        kws = c.get("keywords_en") or c.get("keywords") or []
        kw_var.set(", ".join(kws))
        content_text.delete("1.0", "end")
        content_text.insert("1.0", c.get("content", ""))

    def _on_select(event=None) -> None:
        sel = card_listbox.curselection()
        if not sel:
            return
        new_idx = int(sel[0])
        if new_idx != current_idx[0]:
            _save_current_card_to_memory()
            _load_card_into_editor(new_idx)
            card_listbox.selection_clear(0, "end")
            card_listbox.selection_set(new_idx)

    card_listbox.bind("<<ListboxSelect>>", _on_select)

    def _add_new_card() -> None:
        _save_current_card_to_memory()
        new_card = {
            "id": f"lucy_custom_{len(cards) + 1}",
            "pack": "tv_series_s1_s2",
            "category": "custom_lore",
            "title": "New Custom Lucy Backstory Card",
            "keywords": ["custom", "backstory", "past"],
            "keywords_en": ["custom", "backstory", "past"],
            "keywords_es": ["personalizado", "pasado"],
            "content": f"Write Lucy's memory here in first person ('I', 'my'), addressing the player as '{p_name}'...",
            "summary": "",
        }
        cards.append(new_card)
        _refresh_listbox(len(cards) - 1)
        status_var.set("Added new blank Lore Card — edit fields on the right and click Save!")

    def _add_crossing_preset_card() -> None:
        _save_current_card_to_memory()
        for i, c in enumerate(cards):
            if c.get("id") == COMMONWEALTH_CROSSING_TEMPLATE["id"]:
                _refresh_listbox(i)
                status_var.set("Commonwealth Crossing card is already in the list!")
                return
        tpl = dict(COMMONWEALTH_CROSSING_TEMPLATE)
        cards.append(tpl)
        _refresh_listbox(len(cards) - 1)
        status_var.set("Added 'Commonwealth Crossing' card! Click Save to index into SQLite.")

    def _delete_card() -> None:
        idx = current_idx[0]
        if not (0 <= idx < len(cards)):
            return
        title = cards[idx].get("title", "this card")
        if messagebox.askyesno("Delete Lore Card", f"Delete '{title}'?", parent=win):
            current_idx[0] = -1
            cards.pop(idx)
            _refresh_listbox(max(0, idx - 1))
            status_var.set(f"Deleted '{title}'. Click Save to update SQLite DB.")

    tk.Button(
        btn_box,
        text="+ New Lore Card",
        font=("Consolas", 10, "bold"),
        fg="#08110B",
        bg="#26FF7E",
        activebackground="#69F0AE",
        relief="flat",
        pady=4,
        command=_add_new_card,
    ).pack(side="top", fill="x", pady=2)

    tk.Button(
        btn_box,
        text="+ Add Preset (Journey from New Vegas to Boston)",
        font=("Consolas", 9, "bold"),
        fg="#FFD54F",
        bg="#13261A",
        activebackground="#1B3B26",
        relief="flat",
        pady=4,
        command=_add_crossing_preset_card,
    ).pack(side="top", fill="x", pady=2)

    tk.Button(
        btn_box,
        text="Delete Selected Card",
        font=("Consolas", 9),
        fg="#FF8A80",
        bg="#1A0E0E",
        activebackground="#2E1616",
        relief="flat",
        pady=3,
        command=_delete_card,
    ).pack(side="top", fill="x", pady=(2, 0))

    def _switch_mode(new_mode: str) -> None:
        mode_var.set(new_mode)
        if new_mode == "cards":
            persona_frame.pack_forget()
            cards_frame.pack(side="top", fill="both", expand=True)
            btn_tab_cards.config(bg="#26FF7E", fg="#08110B")
            btn_tab_persona.config(bg="#13261A", fg="#26FF7E")
        else:
            _save_current_card_to_memory()
            cards_frame.pack_forget()
            persona_frame.pack(side="top", fill="both", expand=True)
            btn_tab_persona.config(bg="#26FF7E", fg="#08110B")
            btn_tab_cards.config(bg="#13261A", fg="#26FF7E")

    btn_tab_cards = tk.Button(
        toolbar,
        text=" 🗂️ Lore Memory Cards (tv_series_s1_s2.json) ",
        font=("Consolas", 10, "bold"),
        bg="#26FF7E",
        fg="#08110B",
        relief="flat",
        padx=10,
        pady=4,
        command=lambda: _switch_mode("cards"),
    )
    btn_tab_cards.pack(side="left", padx=(0, 8))

    btn_tab_persona = tk.Button(
        toolbar,
        text=" 📝 Core Personality (persona.md) ",
        font=("Consolas", 10, "bold"),
        bg="#13261A",
        fg="#26FF7E",
        relief="flat",
        padx=10,
        pady=4,
        command=lambda: _switch_mode("persona"),
    )
    btn_tab_persona.pack(side="left")

    def _save_all_and_reindex() -> None:
        _save_current_card_to_memory()
        try:
            full_payload = json.dumps(cards, indent=2, ensure_ascii=False) + "\n"
            MAIN_KB_FILE.write_text(full_payload, encoding="utf-8")
            GLOBAL_CUSTOM_KB_FILE.parent.mkdir(parents=True, exist_ok=True)
            (GLOBAL_CUSTOM_KB_FILE.parent / "tv_series_s1_s2_custom.json").write_text(full_payload, encoding="utf-8")

            custom_cards: list[dict] = []
            for c in cards:
                cid = c.get("id", "")
                c_dump = json.dumps(c, sort_keys=True, ensure_ascii=False)
                if cid not in canonical_snapshots or canonical_snapshots[cid] != c_dump or c.get("category") == "custom_lore":
                    custom_cards.append(c)

            GLOBAL_CUSTOM_KB_FILE.parent.mkdir(parents=True, exist_ok=True)
            custom_payload = json.dumps(custom_cards, indent=2, ensure_ascii=False) + "\n"
            CUSTOM_KB_FILE.write_text(custom_payload, encoding="utf-8")
            GLOBAL_CUSTOM_KB_FILE.write_text(custom_payload, encoding="utf-8")

            if PERSONA_FILE.exists():
                new_persona = persona_text.get("1.0", "end").strip()
                PERSONA_FILE.write_text(new_persona + "\n", encoding="utf-8")
                if not default_persona_text or new_persona != default_persona_text:
                    PERSONA_CUSTOM_LOCAL.write_text(new_persona + "\n", encoding="utf-8")
                    PERSONA_CUSTOM_GLOBAL.write_text(new_persona + "\n", encoding="utf-8")

            lore_rag._RAG_INSTANCE = lore_rag.PersistentLoreRAG()
            total_docs = len(lore_rag._RAG_INSTANCE._docs)
            status_var.set(f"✅ Saved & Re-indexed {total_docs} total cards (+ update-safe custom_lore.json)!")
            messagebox.showinfo(
                "Saved & Indexed (Update-Safe)!",
                f"Successfully saved {len(cards)} cards to {MAIN_KB_FILE.name}, backed up {len(custom_cards)} custom/edited card(s) to "
                f"custom_lore.json (update-safe across mod updates), and rebuilt lore_index.sqlite ({total_docs} total cards).\n\n"
                "Lucy's AI brain will use your updated lore & persona immediately on your very next chat message!",
                parent=win,
            )
        except Exception as e:
            messagebox.showerror("Save Error", f"Failed to save or re-index lore:\n{e}", parent=win)

    footer = tk.Frame(win, bg="#0D1F14", padx=14, pady=10, highlightbackground="#26FF7E", highlightthickness=1)
    footer.pack(side="bottom", fill="x")

    tk.Button(
        footer,
        text="💾 SAVE ALL CHANGES & REBUILD SQLITE AI MEMORY NOW",
        font=("Consolas", 11, "bold"),
        fg="#08110B",
        bg="#26FF7E",
        activebackground="#69F0AE",
        relief="flat",
        padx=18,
        pady=6,
        command=_save_all_and_reindex,
    ).pack(side="right")

    tk.Label(
        footer,
        text="Tip: Changes take effect immediately in-game as soon as you click Save!",
        font=("Consolas", 10),
        fg="#81C784",
        bg="#0D1F14",
    ).pack(side="left")

    _switch_mode("cards")
    _refresh_listbox(0)
    return win


if __name__ == "__main__":
    app = open_lore_editor()
    app.mainloop()
