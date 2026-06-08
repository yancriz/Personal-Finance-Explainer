from __future__ import annotations

import re


CATEGORY_RULES: dict[str, list[str]] = {
    "Food & Dining": [
        "restaurant",
        "cafe",
        "coffee",
        "starbucks",
        "mcdonald",
        "burger",
        "pizza",
        "swiggy",
        "zomato",
        "doordash",
        "ubereats",
    ],
    "Groceries": [
        "grocery",
        "supermarket",
        "mart",
        "walmart",
        "target",
        "costco",
        "aldi",
        "whole foods",
    ],
    "Transport": [
        "uber",
        "lyft",
        "taxi",
        "metro",
        "rail",
        "fuel",
        "gas",
        "shell",
        "chevron",
        "parking",
    ],
    "Shopping": [
        "amazon",
        "flipkart",
        "store",
        "retail",
        "mall",
        "shop",
        "best buy",
        "etsy",
    ],
    "Bills & Utilities": [
        "electric",
        "utility",
        "water",
        "internet",
        "phone",
        "mobile",
        "comcast",
        "verizon",
        "at&t",
    ],
    "Subscriptions": [
        "netflix",
        "spotify",
        "prime",
        "subscription",
        "apple.com",
        "google",
        "hulu",
        "disney",
    ],
    "Health": [
        "pharmacy",
        "medical",
        "clinic",
        "hospital",
        "doctor",
        "cvs",
        "walgreens",
    ],
    "Travel": [
        "hotel",
        "airline",
        "flight",
        "airbnb",
        "booking",
        "expedia",
        "train",
    ],
    "Cash & Transfers": [
        "atm",
        "withdrawal",
        "transfer",
        "zelle",
        "venmo",
        "paypal",
        "cash app",
    ],
}


def categorize(description: str) -> str:
    normalized = description.lower()
    for category, keywords in CATEGORY_RULES.items():
        if any(re.search(rf"\b{re.escape(keyword)}\b", normalized) for keyword in keywords):
            return category
    return "Other"


def normalize_merchant(description: str) -> str:
    cleaned = re.sub(r"\b(pos|debit|credit|card|purchase|payment|online|ach|upi)\b", " ", description, flags=re.I)
    cleaned = re.sub(r"[^A-Za-z0-9&.\- ]+", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    parts = cleaned.split()
    if not parts:
        return "Unknown"
    return " ".join(parts[:4]).title()
