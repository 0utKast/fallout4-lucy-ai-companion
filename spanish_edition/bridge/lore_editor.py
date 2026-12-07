"""
Refugio 33 Pip-Boy Comms — Editor Gráfico de Lore e Historia para Lucy MacLean (Edición en Español).
Permite ver, editar, añadir o eliminar tarjetas de memoria RAG SQLite de Lucy y su archivo persona.md
desde una interfaz visual estilo Pip-Boy sin tener que editar sintaxis JSON a mano, recargando en caliente
la base de datos SQLite en tiempo real.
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

COMMONWEALTH_CROSSING_TEMPLATE_ES = {
    "id": "lucy_commonwealth_journey_vault111",
    "pack": "tv_series_s1_s2",
    "category": "lucy_backstory",
    "title": "Cómo viajé hacia el Este desde New Vegas hasta la Commonwealth y el Refugio 111",
    "keywords": [
        "boston", "commonwealth", "refugio 111", "como llegaste", "costa este",
        "por que estas aqui", "viaje", "caravana", "vertibird", "vault-tec"
    ],
    "keywords_es": [
        "boston", "commonwealth", "refugio 111", "como llegaste", "costa este",
        "por que estas aqui", "viaje", "caravana", "vertibird", "vault-tec"
    ],
    "keywords_en": [
        "boston", "commonwealth", "vault 111", "how did you get here", "east coast", "travel"
    ],
    "content": (
        "Después de que mi padre Hank borrara su propia memoria en New Vegas, encontré coordenadas cifradas de "
        "Vault-Tec en su terminal del Enclave que apuntaban hacia el este, a la Commonwealth y al Refugio 111. "
        "Decidida a descubrir qué hizo Vault-Tec aquí —y con la esperanza de encontrar a otros moradores del "
        "Refugio que aún creyeran en reconstruir la superficie con decencia—, me uní a una caravana comercial "
        "y a una ruta de suministros hacia el este a través de las ruinas del país hasta llegar a Sanctuary Hills y al Refugio 111."
    ),
    "summary": (
        "Seguí coordenadas cifradas de Vault-Tec desde el terminal de Hank en New Vegas hasta la Commonwealth "
        "y el Refugio 111 para descubrir los secretos de Vault-Tec y viajar junto a otro morador del Refugio."
    ),
}


def _slugify(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "_", (text or "ficha_personalizada").lower()).strip("_")
    return f"lucy_{s[:40]}" if not s.startswith("lucy_") else s[:48]


def open_lore_editor(parent: tk.Misc | None = None) -> tk.Misc:
    is_standalone = parent is None
    win = tk.Tk() if is_standalone else tk.Toplevel(parent)
    win.title("Refugio 33 Pip-Boy Comms // Editor Gráfico de Lore y Personalidad de Lucy MacLean")
    win.geometry("1120x720")
    win.minsize(920, 580)
    win.configure(bg="#08110B")
    if not is_standalone:
        win.attributes("-topmost", True)

    p_name = personas.player_name().strip() or "Morador del Refugio"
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
                messagebox.showerror("Error de Carga", f"No se pudo leer {MAIN_KB_FILE.name}:\n{e}", parent=win)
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
        text="⚡ REFUGIO 33 PIP-BOY COMMS // EDITOR GRÁFICO DE LORE Y PERSONALIDAD DE LUCY MACLEAN",
        font=("Consolas", 12, "bold"),
        fg="#26FF7E",
        bg="#0D1F14",
    ).pack(side="left")

    status_var = tk.StringVar(value=f"Cargadas {len(cards)} fichas de lore desde {MAIN_KB_FILE.name}")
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

    left_pane = tk.Frame(cards_frame, bg="#0D1911", width=350, highlightbackground="#1B3B26", highlightthickness=1, padx=8, pady=8)
    left_pane.pack(side="left", fill="y", padx=(0, 10))
    left_pane.pack_propagate(False)

    tk.Label(
        left_pane,
        text="FICHAS DE MEMORIA (Clic para Editar)",
        font=("Consolas", 10, "bold"),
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
        text="Título de la Ficha (Visible en la Memoria de Lucy):",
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
        text="Palabras Clave / Frases Activadoras (separadas por comas):",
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
        text=f"Contenido de la Memoria en Primera Persona (Escribe como Lucy: 'yo', 'mi', dirigiéndote a '{p_name}'):",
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

    tk.Label(
        persona_frame,
        text="Personalidad Base y Biografía (bridge/companions/lucy/persona.md):",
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
            t = title_var.get().strip() or "Ficha de Memoria Sin Título"
            kws = [k.strip().lower() for k in kw_var.get().split(",") if k.strip()]
            body_txt = content_text.get("1.0", "end").strip()
            cards[idx]["title"] = t
            cards[idx]["keywords"] = kws
            cards[idx]["keywords_es"] = kws
            if not cards[idx].get("keywords_en"):
                cards[idx]["keywords_en"] = kws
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
            card_listbox.insert("end", f"{i + 1:02d}. {c.get('title', c.get('id', 'Ficha'))}")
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
        kws = c.get("keywords_es") or c.get("keywords") or []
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
            "title": "Nuevo Recuerdo / Historia Personalizada de Lucy",
            "keywords": ["personalizado", "historia", "pasado"],
            "keywords_es": ["personalizado", "historia", "pasado"],
            "keywords_en": ["custom", "backstory", "past"],
            "content": f"Escribe aquí el recuerdo de Lucy en primera persona ('yo', 'mi'), dirigiéndote a '{p_name}'...",
            "summary": "",
        }
        cards.append(new_card)
        _refresh_listbox(len(cards) - 1)
        status_var.set("Añadida nueva ficha en blanco — edita los campos a la derecha y pulsa Guardar.")

    def _add_crossing_preset_card() -> None:
        _save_current_card_to_memory()
        for i, c in enumerate(cards):
            if c.get("id") == COMMONWEALTH_CROSSING_TEMPLATE_ES["id"]:
                _refresh_listbox(i)
                status_var.set("¡La ficha de Viaje desde New Vegas a Boston ya está en la lista!")
                return
        tpl = dict(COMMONWEALTH_CROSSING_TEMPLATE_ES)
        cards.append(tpl)
        _refresh_listbox(len(cards) - 1)
        status_var.set("¡Ficha 'Viaje desde New Vegas a la Commonwealth' añadida! Pulsa Guardar para indexarla.")

    def _delete_card() -> None:
        idx = current_idx[0]
        if not (0 <= idx < len(cards)):
            return
        title = cards[idx].get("title", "esta ficha")
        if messagebox.askyesno("Eliminar Ficha de Lore", f"¿Eliminar '{title}'?", parent=win):
            current_idx[0] = -1
            cards.pop(idx)
            _refresh_listbox(max(0, idx - 1))
            status_var.set(f"Eliminada '{title}'. Pulsa Guardar para actualizar la base SQLite.")

    tk.Button(
        btn_box,
        text="+ Nueva Ficha de Lore",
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
        text="+ Añadir Preset (Viaje de New Vegas a Boston)",
        font=("Consolas", 8, "bold"),
        fg="#FFD54F",
        bg="#13261A",
        activebackground="#1B3B26",
        relief="flat",
        pady=4,
        command=_add_crossing_preset_card,
    ).pack(side="top", fill="x", pady=2)

    tk.Button(
        btn_box,
        text="Eliminar Ficha Seleccionada",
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
        text=" 🗂️ Fichas de Memoria (tv_series_s1_s2.json) ",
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
        text=" 📝 Personalidad Base (persona.md) ",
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
            status_var.set(f"✅ ¡Guardadas y reindexadas {total_docs} fichas (+ custom_lore.json seguro)!")
            messagebox.showinfo(
                "¡Guardado e Indexado (A prueba de actualizaciones)!",
                f"Se han guardado {len(cards)} fichas en {MAIN_KB_FILE.name}, respaldado {len(custom_cards)} ficha(s) personalizada(s) en "
                f"custom_lore.json (no se sobrescribe al actualizar el mod) y reconstruido lore_index.sqlite ({total_docs} fichas totales).\n\n"
                "¡El cerebro IA de Lucy usará tu lore y personalidad actualizados inmediatamente en tu próximo mensaje de chat!",
                parent=win,
            )
        except Exception as e:
            messagebox.showerror("Error al Guardar", f"No se pudo guardar o reindexar el lore:\n{e}", parent=win)

    footer = tk.Frame(win, bg="#0D1F14", padx=14, pady=10, highlightbackground="#26FF7E", highlightthickness=1)
    footer.pack(side="bottom", fill="x")

    tk.Button(
        footer,
        text="💾 GUARDAR CAMBIOS Y RECONSTRUIR MEMORIA SQLITE AHORA",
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
        text="Consejo: ¡Los cambios surten efecto de inmediato en el juego en cuanto pulsas Guardar!",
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
