"""End-to-end CMC overflow coverage against the canonical real schema."""

import json
import sqlite3

from council_memory_core.db import connect, initialize_database
import tools.memory_tool as memory_tool
from tools.memory_tool import MemoryStore


def _initialize_real_cmc(db_path):
    conn = connect(db_path)
    try:
        initialize_database(conn)
        conn.commit()
    finally:
        conn.close()


def test_cmc_overflow_writes_real_schema_and_trims_markdown(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    monkeypatch.setattr(memory_tool, "get_hermes_home", lambda: tmp_path)
    monkeypatch.setattr(memory_tool, "get_memory_dir", lambda: tmp_path)
    db_path = tmp_path / "cmc.sqlite"
    _initialize_real_cmc(db_path)
    (tmp_path / "council_memory_core.json").write_text(
        json.dumps({"db_path": str(db_path)}), encoding="utf-8"
    )

    entries = [f"entry-{index} UNIQUE_OVERFLOW_{index} " + ("x" * 38) for index in range(6)]
    store = MemoryStore(memory_char_limit=220, user_char_limit=220)
    store.memory_entries = list(entries)
    store.save_to_disk("memory")

    ok, error, moved = store._try_overflow_to_cmc("memory")

    assert ok is True, error
    assert moved == entries[:-1]
    assert store.memory_entries == entries[-1:]
    assert len((tmp_path / "MEMORY.md").read_text(encoding="utf-8")) <= 110

    conn = sqlite3.connect(db_path)
    try:
        counts = {
            table: conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            for table in (
                "sources",
                "source_snapshots",
                "sessions",
                "raw_events",
                "evidence_items",
                "provenance_edges",
            )
        }
        assert counts == {
            "sources": 1,
            "source_snapshots": 1,
            "sessions": 1,
            "raw_events": len(moved),
            "evidence_items": len(moved),
            "provenance_edges": len(moved),
        }
        assert conn.execute("PRAGMA foreign_key_check").fetchall() == []
        assert conn.execute("PRAGMA quick_check").fetchone()[0] == "ok"
        fts_hits = conn.execute(
            "SELECT COUNT(*) FROM raw_events_fts WHERE raw_events_fts MATCH ?",
            ("UNIQUE_OVERFLOW_0",),
        ).fetchone()[0]
        assert fts_hits == 1
    finally:
        conn.close()

    # A second pass is a no-op and cannot duplicate source/evidence rows.
    ok, _error, moved_again = store._try_overflow_to_cmc("memory")
    assert ok is False
    assert moved_again == []

    log_text = "\n".join(
        path.read_text(encoding="utf-8")
        for path in (tmp_path / "logs").glob("*")
        if path.is_file()
    )
    assert "UNIQUE_OVERFLOW_0" not in log_text


def test_cmc_database_failure_keeps_live_markdown_unchanged(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    monkeypatch.setattr(memory_tool, "get_hermes_home", lambda: tmp_path)
    monkeypatch.setattr(memory_tool, "get_memory_dir", lambda: tmp_path)
    missing_db = tmp_path / "missing.sqlite"
    (tmp_path / "council_memory_core.json").write_text(
        json.dumps({"db_path": str(missing_db)}), encoding="utf-8"
    )
    entries = [f"entry-{index} " + ("x" * 55) for index in range(4)]
    store = MemoryStore(memory_char_limit=160, user_char_limit=160)
    store.memory_entries = list(entries)
    store.save_to_disk("memory")
    before = (tmp_path / "MEMORY.md").read_bytes()

    ok, error, _moved = store._try_overflow_to_cmc("memory")

    assert ok is False
    assert "unavailable" in error.lower()
    assert store.memory_entries == entries
    assert (tmp_path / "MEMORY.md").read_bytes() == before
