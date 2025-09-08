from __future__ import annotations
import argparse
from pathlib import Path
from typing import Optional

from . import db, importer, queries
from .util import fmt_money

def print_rows(rows, headers):
    widths = [len(h) for h in headers]
    data = []
    for r in rows:
        row_vals = []
        for h in headers:
            v = r[h]
            if h.endswith("_cents") or h == "balance_cents" or h == "amount_cents" or h == "spend_cents":
                v = fmt_money(v)
            row_vals.append(str(v))
        widths = [max(widths[i], len(row_vals[i])) for i in range(len(headers))]
        data.append(row_vals)

    header_line = " | ".join(h.ljust(widths[i]) for i, h in enumerate(headers))
    sep = "-+-".join("-" * widths[i] for i in range(len(headers)))
    print(header_line)
    print(sep)
    for row in data:
        print(" | ".join(row[i].ljust(widths[i]) for i in range(len(headers))))

def cmd_init_db(args):
    db.init_db(args.db)
    print(f"Initialized database at {args.db}")

def cmd_import_csv(args):
    inserted, skipped = importer.import_csv(args.db, args.account, args.csv, currency=args.currency)
    print(f"Imported: {inserted} new; Skipped duplicates: {skipped}")

def cmd_report_monthly(args):
    conn = db.connect(args.db)
    rows = queries.monthly_cashflow(conn, args.month)
    if not rows:
        print("No data for that month.")
        return
    print_rows(rows, ["account", "income_cents", "expense_cents", "net_cents"])

def cmd_report_categories(args):
    conn = db.connect(args.db)
    rows = queries.spend_by_category_for_month(conn, args.month)
    if not rows:
        print("No spending for that month.")
        return
    print_rows(rows, ["category", "spend_cents", "tx_count"])

def cmd_report_cashflow(args):
    conn = db.connect(args.db)
    rows = queries.cashflow_range(conn, args.from_date, args.to_date)
    if not rows:
        print("No data in that range.")
        return
    print_rows(rows, ["account", "income_cents", "expense_cents", "net_cents"])

def cmd_report_balances(args):
    conn = db.connect(args.db)
    rows = queries.balances(conn, as_of=args.as_of)
    if not rows:
        print("No accounts yet.")
        return
    print_rows(rows, ["account", "balance_cents"])

def cmd_report_payees(args):
    conn = db.connect(args.db)
    rows = queries.biggest_payees(conn, top=args.top)
    if not rows:
        print("No payees yet.")
        return
    print_rows(rows, ["payee", "spend_cents", "tx_count"])

def cmd_search(args):
    conn = db.connect(args.db)
    rows = queries.search(conn, text=args.text, limit=args.limit)
    if not rows:
        print("No matches.")
        return
    print_rows(rows, ["id", "date", "account", "payee", "description", "amount_cents"])

def cmd_categories_add(args):
    conn = db.connect(args.db)
    cat_id = db.get_or_create_category(conn, args.name)
    print(f"Category id={cat_id}: {args.name}")

def cmd_categories_set(args):
    conn = db.connect(args.db)
    updated = db.set_category_for_matching_text(conn, args.match, args.category)
    print(f"Updated {updated} transactions matching {args.match!r} to category {args.category!r}")

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="finance-tracker", description="Personal Finance Tracker (SQLite + CSV)")
    p.add_argument("--db", type=Path, default=Path("finance.db"), help="SQLite database file (default: finance.db)")

    sub = p.add_subparsers(dest="cmd", required=True)

    sp = sub.add_parser("init-db", help="Create or upgrade the database schema")
    sp.set_defaults(func=cmd_init_db)

    sp = sub.add_parser("import-csv", help="Import a CSV file into an account")
    sp.add_argument("--account", required=True, help="Account name (will be created if missing)")
    sp.add_argument("--currency", default="CAD", help="Currency code, default CAD")
    sp.add_argument("csv", type=Path, help="Path to CSV file to import")
    sp.set_defaults(func=cmd_import_csv)

    rpt = sub.add_parser("report", help="Run standard reports")
    rpt_sub = rpt.add_subparsers(dest="report_cmd", required=True)

    sp = rpt_sub.add_parser("monthly", help="Monthly cashflow by account")
    sp.add_argument("--month", required=True, help="YYYY-MM")
    sp.set_defaults(func=cmd_report_monthly)

    sp = rpt_sub.add_parser("categories", help="Spend by category for a month")
    sp.add_argument("--month", required=True, help="YYYY-MM")
    sp.set_defaults(func=cmd_report_categories)

    sp = rpt_sub.add_parser("cashflow", help="Cashflow across a date range")
    sp.add_argument("--from", dest="from_date", required=True, help="YYYY-MM-DD")
    sp.add_argument("--to", dest="to_date", required=True, help="YYYY-MM-DD")
    sp.set_defaults(func=cmd_report_cashflow)

    sp = rpt_sub.add_parser("balances", help="Account balances (all-time or as-of date)")
    sp.add_argument("--as-of", help="YYYY-MM-DD (optional)")
    sp.set_defaults(func=cmd_report_balances)

    sp = rpt_sub.add_parser("payees", help="Top spend by payee")
    sp.add_argument("--top", type=int, default=10, help="How many to show (default 10)")
    sp.set_defaults(func=cmd_report_payees)

    sp = sub.add_parser("search", help="Search transactions by text")
    sp.add_argument("--text", required=True, help="Text to search in payee/description")
    sp.add_argument("--limit", type=int, default=50)
    sp.set_defaults(func=cmd_search)

    cat = sub.add_parser("categories", help="Add or set categories")
    cat_sub = cat.add_subparsers(dest="cat_cmd", required=True)

    sp = cat_sub.add_parser("add", help="Create a category")
    sp.add_argument("--name", required=True, help="Category name")
    sp.set_defaults(func=cmd_categories_add)

    sp = cat_sub.add_parser("set", help="Set category for all transactions whose text matches")
    sp.add_argument("--match", required=True, help="Case-insensitive substring to match in description/payee")
    sp.add_argument("--category", required=True, help="Category to apply")
    sp.set_defaults(func=cmd_categories_set)

    return p

def main(argv: Optional[list[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    args.func(args)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
