from __future__ import annotations
import csv
import hashlib
import json
from pathlib import Path
from typing import List, Optional, Tuple

from . import db, util

# Possible header names (lowercased for matching)
DATE_COLUMNS = ["date", "transaction date", "posted date", "post date"]
DESC_COLUMNS = ["description", "details", "memo", "transaction", "narrative", "name", "payee"]
PAYEE_COLUMNS = ["payee", "merchant"]
CATEGORY_COLUMNS = ["category"]
AMOUNT_COLUMNS = ["amount", "amount cad"]
DEBIT_COLUMNS = ["debit", "withdrawal", "outflow"]
CREDIT_COLUMNS = ["credit", "deposit", "inflow"]

def _find_column(header: List[str], candidates: List[str]) -> Optional[int]:
    header_lc = [h.strip().lower() for h in header]
    for idx, name in enumerate(header_lc):
        if name in candidates:
            return idx
    return None

def _row_amount_cents(row: List[str], amt_idx: int | None, debit_idx: int | None, credit_idx: int | None) -> int:
    if amt_idx is not None:
        return util.parse_amount_to_cents(row[amt_idx])
    if debit_idx is not None or credit_idx is not None:
        debit = row[debit_idx] if debit_idx is not None else ""
        credit = row[credit_idx] if credit_idx is not None else ""
        d = util.parse_amount_to_cents(debit) if debit.strip() else 0
        c = util.parse_amount_to_cents(credit) if credit.strip() else 0
        # Convention: expenses negative, income positive
        return c - d
    raise ValueError("No amount column found")

def _fingerprint(date: str, account_id: int, description: str, payee: str, amount_cents: int) -> str:
    canon = json.dumps({
        "date": date,
        "account_id": account_id,
        "description": description.strip(),
        "payee": payee.strip(),
        "amount_cents": amount_cents,
    }, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(canon.encode("utf-8")).hexdigest()

def import_csv(db_path: Path | str, account_name: str, csv_path: Path | str, currency: str = "CAD") -> Tuple[int, int]:
    """
    Import a CSV file into the database for the given account.
    Returns (inserted_count, skipped_duplicates).
    """
    conn = db.connect(db_path)
    account_id = db.get_or_create_account(conn, account_name, currency=currency)

    inserted = 0
    skipped = 0

    with open(csv_path, "r", newline="", encoding="utf-8-sig") as f:
        reader = csv.reader(f)
        header = next(reader, None)
        if header is None:
            raise ValueError("CSV file is empty")

        date_idx = _find_column(header, DATE_COLUMNS)
        desc_idx = _find_column(header, DESC_COLUMNS)
        payee_idx = _find_column(header, PAYEE_COLUMNS)
        cat_idx  = _find_column(header, CATEGORY_COLUMNS)
        amt_idx = _find_column(header, AMOUNT_COLUMNS)
        debit_idx = _find_column(header, DEBIT_COLUMNS)
        credit_idx = _find_column(header, CREDIT_COLUMNS)

        if date_idx is None:
            raise ValueError(f"Could not find a date column in header: {header}")

        for row in reader:
            if not row or all((c.strip() == "" for c in row)):
                continue

            # Parse date
            try:
                date = util.parse_date(row[date_idx])
            except Exception:
                # Skip invalid date rows
                continue

            description = row[desc_idx].strip() if desc_idx is not None else ""
            payee = row[payee_idx].strip() if payee_idx is not None else ""

            # Parse amount (either "Amount" or Debit/Credit)
            try:
                amount_cents = _row_amount_cents(row, amt_idx, debit_idx, credit_idx)
            except Exception:
                continue

            # Optional category
            category = row[cat_idx].strip() if cat_idx is not None else ""
            category_id = None
            if category:
                try:
                    category_id = db.get_or_create_category(conn, category)
                except Exception:
                    category_id = None

            fp = _fingerprint(date, account_id, description, payee, amount_cents)

            try:
                conn.execute(
                    """
                    INSERT INTO transactions(date, account_id, category_id, description, payee,
                                             amount_cents, currency, fingerprint, raw)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (date, account_id, category_id, description, payee,
                     amount_cents, currency, fp, json.dumps({"row": row}, ensure_ascii=False))
                )
                inserted += 1
            except Exception:
                # likely duplicate (unique fingerprint)
                skipped += 1

    conn.commit()
    return inserted, skipped
