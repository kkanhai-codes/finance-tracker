from __future__ import annotations
import sqlite3
from typing import List, Optional

def monthly_cashflow(conn: sqlite3.Connection, month: str) -> List[sqlite3.Row]:
    """
    Cash-in/out per account for a given month (YYYY-MM).
    """
    q = """
    SELECT a.name as account,
           SUM(CASE WHEN t.amount_cents >= 0 THEN t.amount_cents ELSE 0 END) AS income_cents,
           SUM(CASE WHEN t.amount_cents <  0 THEN -t.amount_cents ELSE 0 END) AS expense_cents,
           SUM(t.amount_cents) AS net_cents
      FROM transactions t
      JOIN accounts a ON a.id = t.account_id
     WHERE substr(t.date,1,7) = ?
     GROUP BY a.id, a.name
     ORDER BY a.name;
    """
    return list(conn.execute(q, (month,)))

def spend_by_category_for_month(conn: sqlite3.Connection, month: str) -> List[sqlite3.Row]:
    q = """
    SELECT COALESCE(c.name, 'Uncategorized') AS category,
           SUM(CASE WHEN t.amount_cents < 0 THEN -t.amount_cents ELSE 0 END) AS spend_cents,
           COUNT(*) AS tx_count
      FROM transactions t
 LEFT JOIN categories c ON c.id = t.category_id
     WHERE substr(t.date,1,7) = ?
     GROUP BY c.id, category
     HAVING spend_cents > 0
     ORDER BY spend_cents DESC;
    """
    return list(conn.execute(q, (month,)))

def cashflow_range(conn: sqlite3.Connection, start: str, end: str) -> List[sqlite3.Row]:
    q = """
    SELECT a.name as account,
           SUM(CASE WHEN t.amount_cents >= 0 THEN t.amount_cents ELSE 0 END) AS income_cents,
           SUM(CASE WHEN t.amount_cents <  0 THEN -t.amount_cents ELSE 0 END) AS expense_cents,
           SUM(t.amount_cents) AS net_cents
      FROM transactions t
      JOIN accounts a ON a.id = t.account_id
     WHERE t.date >= ? AND t.date <= ?
     GROUP BY a.id, a.name
     ORDER BY a.name;
    """
    return list(conn.execute(q, (start, end)))

def balances(conn: sqlite3.Connection, as_of: Optional[str] = None) -> List[sqlite3.Row]:
    if as_of:
        q = """
        SELECT a.name as account,
               SUM(CASE WHEN t.date <= ? THEN t.amount_cents ELSE 0 END) AS balance_cents
          FROM accounts a
          LEFT JOIN transactions t ON t.account_id = a.id
         GROUP BY a.id, a.name
         ORDER BY a.name;
        """
        return list(conn.execute(q, (as_of,)))
    else:
        q = """
        SELECT a.name as account,
               COALESCE(SUM(t.amount_cents), 0) AS balance_cents
          FROM accounts a
          LEFT JOIN transactions t ON t.account_id = a.id
         GROUP BY a.id, a.name
         ORDER BY a.name;
        """
        return list(conn.execute(q))

def biggest_payees(conn: sqlite3.Connection, top: int = 10) -> List[sqlite3.Row]:
    q = f"""
    SELECT t.payee AS payee,
           SUM(CASE WHEN t.amount_cents < 0 THEN -t.amount_cents ELSE 0 END) AS spend_cents,
           COUNT(*) AS tx_count
      FROM transactions t
     WHERE t.payee IS NOT NULL AND t.payee != ''
     GROUP BY t.payee
     HAVING spend_cents > 0
     ORDER BY spend_cents DESC
     LIMIT {int(top)};
    """
    return list(conn.execute(q))

def search(conn: sqlite3.Connection, text: str, limit: int = 50) -> List[sqlite3.Row]:
    like = f"%{text}%"
    q = """
    SELECT t.id, t.date, a.name as account, t.payee, t.description, t.amount_cents
      FROM transactions t
      JOIN accounts a ON a.id = t.account_id
     WHERE t.description LIKE ? OR t.payee LIKE ?
     ORDER BY t.date DESC, t.id DESC
     LIMIT ?;
    """
    return list(conn.execute(q, (like, like, limit)))
