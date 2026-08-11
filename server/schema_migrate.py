"""Additive SQLite column upgrades — never drops data."""

from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.engine import Engine


def _existing_columns(engine: Engine, table: str) -> set[str]:
    with engine.connect() as conn:
        rows = conn.execute(text(f"PRAGMA table_info({table})")).fetchall()
    return {r[1] for r in rows}


def ensure_schema(engine: Engine) -> None:
    """Add nullable FK/id columns if missing (keeps existing rows)."""
    alterations: dict[str, list[tuple[str, str]]] = {
        "contracts": [
            ("executor_id", "INTEGER"),
            ("customer_id", "INTEGER"),
        ],
        "declarant_cost_records": [
            ("customer_id", "INTEGER"),
            ("declarant_user_id", "INTEGER"),
        ],
        "accountant_cost_records": [
            ("contract_id", "INTEGER"),
            ("customer_id", "INTEGER"),
            ("bkt_paid", "NUMERIC(14, 2) DEFAULT 0"),
            ("bkt_unpaid", "NUMERIC(14, 2) DEFAULT 0"),
        ],
        "user_view_settings": [
            ("my_base_card_view", "BOOLEAN DEFAULT 0"),
            ("bento_ui", "BOOLEAN DEFAULT 0"),
            ("bento_ui_ult", "BOOLEAN DEFAULT 0"),
        ],
    }
    with engine.begin() as conn:
        for table, cols in alterations.items():
            existing = {
                r[1]
                for r in conn.execute(text(f"PRAGMA table_info({table})")).fetchall()
            }
            for name, sql_type in cols:
                if name not in existing:
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {name} {sql_type}"))
