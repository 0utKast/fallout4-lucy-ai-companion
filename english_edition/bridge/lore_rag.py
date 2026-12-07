"""Persistent Local RAG Engine for Lucy MacLean (SQLite + Conversational Coreference).

- Automatically indexes all modular JSON knowledge packs in `bridge/lore_kb/*.json`
  into a persistent SQLite database (`bridge/state/lore_index.sqlite`).
- Supports multi-turn follow-up queries (`prev_query`) so if the player asks about Cooper in turn 1
  and asks "didn't he cut off your finger?" in turn 2, the RAG engine preserves the Cooper context
  and retrieves both the relationship card and the finger/Snip-Snip card.
"""

import hashlib
import json
import re
import sqlite3
import unicodedata
from pathlib import Path

HERE = Path(__file__).parent
KB_DIR = HERE / "lore_kb"
DB_PATH = HERE / "state" / "lore_index.sqlite"
USER_PROFILE_DIR = Path.home() / ".lucy_ai_bridge"
CUSTOM_LORE_LOCAL = KB_DIR / "custom_lore.json"
CUSTOM_LORE_GLOBAL = USER_PROFILE_DIR / "custom_lore.json"
MAIN_KB_LOCAL = KB_DIR / "tv_series_s1_s2.json"
MAIN_KB_CUSTOM_GLOBAL = USER_PROFILE_DIR / "tv_series_s1_s2_custom.json"
PERSONA_LOCAL = HERE / "companions" / "lucy" / "persona.md"
PERSONA_CUSTOM_LOCAL = HERE / "companions" / "lucy" / "persona_custom.md"
PERSONA_CUSTOM_GLOBAL = USER_PROFILE_DIR / "persona_custom.md"


def sync_update_safe_lore_and_persona() -> None:
    """Synchronizes custom_lore.json and persona_custom.md with %USERPROFILE%\\.lucy_ai_bridge\\
    so extracting a mod update never overwrites user-added lore cards or custom persona edits."""
    try:
        KB_DIR.mkdir(parents=True, exist_ok=True)
        USER_PROFILE_DIR.mkdir(parents=True, exist_ok=True)
    except Exception:
        pass

    merged_cards: dict[str, dict] = {}
    for src in (CUSTOM_LORE_GLOBAL, CUSTOM_LORE_LOCAL):
        if src.is_file():
            try:
                items = json.loads(src.read_text(encoding="utf-8"))
                if isinstance(items, list):
                    for it in items:
                        if isinstance(it, dict) and it.get("id"):
                            merged_cards[it["id"]] = it
            except Exception:
                pass

    if merged_cards:
        out_list = list(merged_cards.values())
        payload = json.dumps(out_list, indent=2, ensure_ascii=False) + "\n"
        for dst in (CUSTOM_LORE_LOCAL, CUSTOM_LORE_GLOBAL):
            try:
                if not dst.is_file() or dst.read_text(encoding="utf-8") != payload:
                    dst.write_text(payload, encoding="utf-8")
            except Exception:
                pass

    # Also restore custom persona.md if present in custom backup
    custom_persona_txt = None
    for p_src in (PERSONA_CUSTOM_LOCAL, PERSONA_CUSTOM_GLOBAL):
        if p_src.is_file():
            try:
                txt = p_src.read_text(encoding="utf-8").strip()
                if txt:
                    custom_persona_txt = txt + "\n"
                    break
            except Exception:
                pass
    if custom_persona_txt:
        for p_dst in (PERSONA_LOCAL, PERSONA_CUSTOM_LOCAL, PERSONA_CUSTOM_GLOBAL):
            try:
                if not p_dst.is_file() or p_dst.read_text(encoding="utf-8") != custom_persona_txt:
                    p_dst.write_text(custom_persona_txt, encoding="utf-8")
            except Exception:
                pass

    if MAIN_KB_CUSTOM_GLOBAL.is_file():
        try:
            full_custom_txt = MAIN_KB_CUSTOM_GLOBAL.read_text(encoding="utf-8")
            if full_custom_txt.strip() and (not MAIN_KB_LOCAL.is_file() or MAIN_KB_LOCAL.read_text(encoding="utf-8") != full_custom_txt):
                MAIN_KB_LOCAL.write_text(full_custom_txt, encoding="utf-8")
        except Exception:
            pass


def _strip_accents(text: str) -> str:
    nfkd = unicodedata.normalize("NFKD", text or "")
    return "".join(c for c in nfkd if not unicodedata.combining(c)).lower()


def _tokenize(text: str) -> set[str]:
    norm = _strip_accents(text)
    return {w for w in re.findall(r"[a-z0-9]{2,}", norm) if len(w) >= 2}


def _ordered_kb_files() -> list[Path]:
    """Returns canonical JSON files first and custom_lore.json last so custom cards override any matching IDs."""
    if not KB_DIR.exists():
        return []
    files = sorted(KB_DIR.glob("*.json"))
    canon = [p for p in files if p.name.lower() != "custom_lore.json"]
    custom = [p for p in files if p.name.lower() == "custom_lore.json"]
    return canon + custom


def _compute_kb_hash() -> str:
    sync_update_safe_lore_and_persona()
    h = hashlib.sha256()
    if not KB_DIR.exists():
        return ""
    for p in _ordered_kb_files():
        h.update(p.name.encode("utf-8"))
        h.update(p.read_bytes())
    return h.hexdigest()


class PersistentLoreRAG:
    def __init__(self, db_path: Path = DB_PATH):
        self.db_path = db_path
        self._docs: list[dict] = []
        try:
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
            self._init_and_sync_db()
        except (OSError, sqlite3.Error):
            fallback_db = Path.home() / ".lucy_ai_bridge" / "state" / "lore_index.sqlite"
            self.db_path = fallback_db
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
            self._init_and_sync_db()

    def _init_and_sync_db(self) -> None:
        kb_hash = _compute_kb_hash()
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT)"
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS lore_docs (
                    id TEXT PRIMARY KEY,
                    pack TEXT,
                    title TEXT,
                    keywords_en TEXT,
                    keywords_es TEXT,
                    content TEXT
                )
                """
            )
            row = conn.execute("SELECT value FROM meta WHERE key = 'kb_hash'").fetchone()
            stored_hash = row[0] if row else ""

            if stored_hash != kb_hash and KB_DIR.exists():
                conn.execute("DELETE FROM lore_docs")
                docs_loaded = 0
                for p in _ordered_kb_files():
                    items = json.loads(p.read_text(encoding="utf-8"))
                    for item in items:
                        kw_en = item.get("keywords_en") or item.get("keywords", [])
                        kw_es = item.get("keywords_es") or item.get("keywords", [])
                        body = item.get("content") or item.get("summary", "")
                        conn.execute(
                            """
                            INSERT OR REPLACE INTO lore_docs (id, pack, title, keywords_en, keywords_es, content)
                            VALUES (?, ?, ?, ?, ?, ?)
                            """,
                            (
                                item["id"],
                                item.get("pack", p.stem),
                                item["title"],
                                json.dumps(kw_en, ensure_ascii=False),
                                json.dumps(kw_es, ensure_ascii=False),
                                body,
                            ),
                        )
                        docs_loaded += 1
                conn.execute(
                    "INSERT OR REPLACE INTO meta (key, value) VALUES ('kb_hash', ?)",
                    (kb_hash,),
                )
                conn.commit()
                print(
                    f"[LoreRAG] Indexed {docs_loaded} canonical lore documents into persistent SQLite DB ({self.db_path.name}).",
                    flush=True,
                )

            rows = conn.execute(
                "SELECT id, pack, title, keywords_en, keywords_es, content FROM lore_docs"
            ).fetchall()

        self._docs = []
        for doc_id, pack, title, kw_en_json, kw_es_json, content in rows:
            kw_en = [_strip_accents(k) for k in json.loads(kw_en_json)]
            kw_es = [_strip_accents(k) for k in json.loads(kw_es_json)]
            all_kw = list(dict.fromkeys(kw_en + kw_es))
            kw_tokens = set()
            for k in all_kw:
                kw_tokens.update(_tokenize(k))
            self._docs.append(
                {
                    "id": doc_id,
                    "pack": pack,
                    "title": title,
                    "phrases": all_kw,
                    "kw_tokens": kw_tokens,
                    "content_tokens": _tokenize(title + " " + content),
                    "content": content,
                }
            )

    def _score_doc(self, doc: dict, q_norm: str, q_tokens: set[str]) -> float:
        if not q_norm:
            return 0.0
        score = 0.0
        for phrase in doc["phrases"]:
            if not phrase:
                continue
            if " " in phrase:
                if phrase in q_norm:
                    score += 14.0
            else:
                if phrase in q_tokens:
                    score += 8.0
        score += len(q_tokens & doc["kw_tokens"]) * 3.5
        score += len(q_tokens & doc["content_tokens"]) * 0.8
        if doc.get("pack") in ("tv_series_s1_s2", "custom_lore"):
            score *= 1.15
        return score

    def retrieve(
        self,
        query: str,
        prev_query: str = "",
        location_name: str = "",
        nearby_names: list[str] | None = None,
        top_k: int = 2,
        is_chat: bool = True,
    ) -> list[dict]:
        """Retrieves the most relevant canonical lore cards (with multi-turn follow-up support)."""
        if not self._docs:
            return []

        combined_query = f"{query or ''} {location_name or ''} {' '.join(nearby_names or [])}".strip()
        q_norm = _strip_accents(combined_query)
        q_tokens = _tokenize(combined_query)

        prev_norm = _strip_accents(prev_query) if prev_query else ""
        prev_tokens = _tokenize(prev_query) if prev_query else set()

        scored: list[tuple[float, dict]] = []
        for doc in self._docs:
            cur_sc = self._score_doc(doc, q_norm, q_tokens)
            prev_sc = self._score_doc(doc, prev_norm, prev_tokens) * 0.35 if prev_norm else 0.0
            scored.append((cur_sc + prev_sc, doc))

        scored.sort(key=lambda x: x[0], reverse=True)
        results: list[dict] = []
        best_sc = scored[0][0] if scored else 0.0
        for idx, (sc, doc) in enumerate(scored[:top_k]):
            if idx == 0 and sc >= 3.0:
                results.append(doc)
            elif idx > 0 and sc >= 8.5 and sc >= best_sc * 0.45:
                results.append(doc)

        if is_chat and not results:
            for doc in self._docs:
                if doc["id"] in ("lucy_journey_overview_s1_s2", "lucy_viaje_completo_t1_t2"):
                    results.append(doc)
                    break

        return results


_RAG_INSTANCE: PersistentLoreRAG | None = None


def get_lore_rag() -> PersistentLoreRAG:
    global _RAG_INSTANCE
    if _RAG_INSTANCE is None:
        _RAG_INSTANCE = PersistentLoreRAG()
    return _RAG_INSTANCE
