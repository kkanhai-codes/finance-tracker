# Personal Finance Tracker (Python + SQLite + CSV Import)

A lightweight, dependency-free personal finance tracker. Import bank CSV statements, store them in SQLite, and run everyday reports (cashflow, category spend, balances, top payees, search).

- **Stack:** Python 3.8+ standard library only (`sqlite3`, `csv`, `argparse`, `datetime`, `decimal`)
- **Runs on:** Windows, macOS, Linux
- **Best for:** Quick local tracking, scripting, and easily backing up a single file (`finance.db`)

---

## Features

- **CSV Importer** with heuristics for common bank headers:
  - `Amount` (signed) **or** `Debit`/`Credit` pair
  - Robust date parsing: `YYYY-MM-DD`, `DD/MM/YYYY`, `MM/DD/YYYY`, `YYYY/MM/DD`, `DD Mon YYYY`
  - Handles `$`, commas, and accounting negatives `(1,234.56)`
- **SQLite schema** with indexes and a **dedupe fingerprint** (safe to re-import the same CSV)
- **Everyday reports** via CLI:
  - Monthly cashflow by account
  - Spend by category (for a month)
  - Cashflow over a date range
  - Balances (all-time or as-of date)
  - Top payees
  - Text search across transactions
- **Simple categorization tools** (create categories, bulk-tag by text match)
- **No external packages** to install

