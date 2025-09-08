from __future__ import annotations
import sqlite3
from pathlib import Path

SCHEMA = """
PRAGMA journal_mode=WAL;
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS accounts (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    currency TEXT NOT NULL DEFAULT 'CAD'
);

CREATE TABLE IF NOT EXISTS categories (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS transactions (
    id INTEGER PRIMARY KEY,
    date TEXT NOT NULL,                         -- YYYY-MM-DD
    account_id INTEGER NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
    category_id INTEGER REFERENCES categories(id) ON DELETE SET NULL,
    description TEXT,
    payee TEXT,
    amount_cents INTEGER NOT NULL,              -- integer cents (neg=expense, pos=income)
    currency TEXT NOT NULL DEFAULT 'CAD',
    fingerprint TEXT NOT NULL UNIQUE,           -- dedupe key
    raw TEXT                                    -- original row (JSON string)
);

CREATE INDEX IF NOT EXISTS idx_tx_date ON transactions(date);
CREATE INDEX IF NOT EXISTS idx_tx_account ON transactions(account_id);
CREATE INDEX IF NOT EXISTS idx_tx_category ON transactions(category_id);
CREATE INDEX IF NOT EXISTS idx_tx_amount ON transactions(amount_cents);
"""

def connect(db_path: Path | str) -> sqlite3.Connection:
    path = Path(db_path)
    need_init = not path.exists()
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    if need_init:
        conn.executescript(SCHEMA)
        conn.commit()
    return conn

def init_db(db_path: Path | str) -> None:
    conn = connect(db_path)
    conn.executescript(SCHEMA)
    conn.commit()

def get_or_create_account(conn: sqlite3.Connection, name: str, currency: str = "CAD") -> int:
    cur = conn.execute("SELECT id FROM accounts WHERE name = ?", (name,))
    row = cur.fetchone()
    if row:
        return row["id"]
    cur = conn.execute("INSERT INTO accounts(name, currency) VALUES (?,?)", (name, currency))
    conn.commit()
    return cur.lastrowid

def get_or_create_category(conn: sqlite3.Connection, name: str) -> int:
    cur = conn.execute("SELECT id FROM categories WHERE name = ?", (name,))
    row = cur.fetchone()
    if row:
        return row["id"]
    cur = conn.execute("INSERT INTO categories(name) VALUES (?)", (name,))
    conn.commit()
    return cur.lastrowid

def set_category_for_matching_text(conn: sqlite3.Connection, match: str, category: str) -> int:
    """
    Very simple mass categorization: any transaction whose description or payee
    contains `match` (case-insensitive) will be set to `category`.
    Returns number of rows updated.
    """
    cat_id = get_or_create_category(conn, category)
    q = """
    UPDATE transactions
       SET category_id = ?
     WHERE (description LIKE ? OR payee LIKE ?)
    """
    like = f"%{match}%"
    cur = conn.execute(q, (cat_id, like, like))
    conn.commit()
    return cur.rowcount
