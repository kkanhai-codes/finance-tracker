from __future__ import annotations
import re
from decimal import Decimal, ROUND_HALF_UP
from datetime import datetime

ACCOUNTING_NEG_RE = re.compile(r"^\(\s*\$?([\d,]+(?:\.\d+)?)\s*\)$")

def parse_amount_to_cents(text: str) -> int:
    """
    Convert currency string to integer cents.
    Handles $ signs, commas, parentheses for negatives.
    Examples:
      "123.45" -> 12345
      "$1,234.56" -> 123456
      "(1,234.56)" -> -123456
      "-12" -> -1200
    """
    if text is None:
        raise ValueError("amount text is None")
    s = text.strip()
    if not s:
        raise ValueError("empty amount string")

    m = ACCOUNTING_NEG_RE.match(s)
    negative = False
    if m:
        s = m.group(1)
        negative = True
    else:
        # Strip wrappers, symbols, and sign
        if s.startswith("(") and s.endswith(")"):
            s = s[1:-1]
            negative = True
        s = s.replace("$", "").replace(",", "")
        if s.startswith("+"):
            s = s[1:]
        if s.startswith("-"):
            negative = True
            s = s[1:]

    dec = Decimal(s).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    cents = int(dec * 100)
    return -cents if negative else cents

DATE_FORMATS = [
    "%Y-%m-%d",
    "%d/%m/%Y",
    "%m/%d/%Y",
    "%Y/%m/%d",
    "%d %b %Y",
    "%d-%b-%Y",
]

def parse_date(text: str) -> str:
    """
    Try multiple common date formats and return canonical 'YYYY-MM-DD'.
    """
    s = text.strip()
    for fmt in DATE_FORMATS:
        try:
            d = datetime.strptime(s, fmt)
            return d.strftime("%Y-%m-%d")
        except ValueError:
            continue
    raise ValueError(f"Unrecognized date format: {text!r}")

def fmt_money(cents: int, currency: str = "CAD") -> str:
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    dollars = cents // 100
    rem = cents % 100
    return f"{sign}{currency} {dollars:,}.{rem:02d}"
