"""
SQLite helpers for standalone admin bot.
"""

import sqlite3
from typing import Optional

import config


def _conn() -> sqlite3.Connection:
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def get_payment_request(payment_id: str) -> Optional[dict]:
    conn = _conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM payment_requests WHERE payment_id = ?", (payment_id,))
    row = cur.fetchone()
    conn.close()
    return dict(row) if row else None


def update_payment_request_status(payment_id: str, status: str) -> bool:
    conn = _conn()
    cur = conn.cursor()
    cur.execute("UPDATE payment_requests SET status = ? WHERE payment_id = ?", (status, payment_id))
    conn.commit()
    ok = cur.rowcount > 0
    conn.close()
    return ok
