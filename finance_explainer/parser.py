from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re

import pandas as pd
from dateutil import parser as date_parser
from pypdf import PdfReader

from finance_explainer.categories import categorize, normalize_merchant


DATE_PATTERN = r"(?P<date>(?:\d{1,2}[/-]\d{1,2}(?:[/-]\d{2,4})?)|(?:[A-Z][a-z]{2,8}\s+\d{1,2},?\s+\d{2,4}))"
AMOUNT_PATTERN = r"(?P<amount>-?\$?\(?\d{1,3}(?:,\d{3})*(?:\.\d{2})\)?|-?\$?\(?\d+\.\d{2}\)?)"
TRANSACTION_RE = re.compile(rf"^\s*{DATE_PATTERN}\s+(?P<description>.+?)\s+{AMOUNT_PATTERN}\s*$")


@dataclass(frozen=True)
class ParsedLine:
    date: pd.Timestamp
    description: str
    amount: float


def extract_pdf_text(path: Path) -> str:
    reader = PdfReader(str(path))
    pages = []
    for page in reader.pages:
        pages.append(page.extract_text() or "")
    return "\n".join(pages)


def parse_transactions(text: str) -> pd.DataFrame:
    rows: list[ParsedLine] = []
    for raw_line in text.splitlines():
        line = re.sub(r"\s+", " ", raw_line).strip()
        if not line:
            continue
        parsed = parse_transaction_line(line)
        if parsed:
            rows.append(parsed)

    frame = pd.DataFrame([row.__dict__ for row in rows])
    if frame.empty:
        return pd.DataFrame(columns=["date", "description", "merchant", "category", "amount", "is_spend"])

    frame = frame.drop_duplicates()
    frame["merchant"] = frame["description"].map(normalize_merchant)
    frame["category"] = frame["description"].map(categorize)
    frame["is_spend"] = frame["amount"] < 0
    frame["spend"] = frame["amount"].where(frame["amount"] < 0, 0).abs()
    return frame[["date", "description", "merchant", "category", "amount", "spend", "is_spend"]]


def parse_transaction_line(line: str) -> ParsedLine | None:
    match = TRANSACTION_RE.match(line)
    if not match:
        return None

    description = match.group("description").strip(" -")
    if looks_like_non_transaction(description):
        return None

    try:
        date = pd.Timestamp(date_parser.parse(match.group("date"), fuzzy=False, dayfirst=False))
    except (ValueError, OverflowError):
        return None

    amount = parse_amount(match.group("amount"))
    amount = infer_signed_amount(line, description, amount)
    return ParsedLine(date=date, description=description, amount=amount)


def parse_amount(value: str) -> float:
    cleaned = value.replace("$", "").replace(",", "").strip()
    is_parenthesized = cleaned.startswith("(") and cleaned.endswith(")")
    cleaned = cleaned.strip("()")
    amount = float(cleaned)
    if is_parenthesized:
        return -abs(amount)
    return amount


def infer_signed_amount(line: str, description: str, amount: float) -> float:
    lowered = f"{line} {description}".lower()
    credit_markers = ["deposit", "refund", "credit", "salary", "payroll", "interest"]
    debit_markers = ["debit", "purchase", "withdrawal", "payment", "fee", "pos"]

    if amount < 0:
        return amount
    if has_marker(lowered, credit_markers) and not has_marker(lowered, debit_markers):
        return amount
    return -amount


def has_marker(text: str, markers: list[str]) -> bool:
    return any(re.search(rf"\b{re.escape(marker)}\b", text) for marker in markers)


def looks_like_non_transaction(description: str) -> bool:
    lowered = description.lower()
    ignored = ["balance", "statement", "page", "account", "opening", "closing", "total"]
    return any(word in lowered for word in ignored)
