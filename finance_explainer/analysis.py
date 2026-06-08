from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class SpendingSummary:
    total_spend: float
    top_category: str
    largest_purchase: float
    category_totals: pd.Series
    merchant_totals: pd.DataFrame


def build_spending_summary(transactions: pd.DataFrame) -> SpendingSummary:
    spend = transactions[transactions["spend"] > 0].copy()
    category_totals = spend.groupby("category")["spend"].sum().sort_values(ascending=False)
    merchant_totals = (
        spend.groupby(["merchant", "category"], as_index=False)["spend"]
        .sum()
        .sort_values("spend", ascending=False)
        .rename(columns={"spend": "total_spend"})
    )

    return SpendingSummary(
        total_spend=float(spend["spend"].sum()),
        top_category=str(category_totals.index[0]) if not category_totals.empty else "None",
        largest_purchase=float(spend["spend"].max()) if not spend.empty else 0.0,
        category_totals=category_totals,
        merchant_totals=merchant_totals,
    )


def answer_question(question: str, transactions: pd.DataFrame, retrieved_context: list[str]) -> str:
    lowered = question.lower()
    spend = transactions[transactions["spend"] > 0].copy()

    if spend.empty:
        return "I found transactions, but none look like spending items."

    if any(term in lowered for term in ["overspend", "too much", "over spend", "where did"]):
        return explain_overspending(spend, retrieved_context)
    if "biggest" in lowered or "largest" in lowered:
        return explain_biggest_transactions(spend, retrieved_context)
    if "category" in lowered:
        return explain_categories(spend, retrieved_context)
    if "merchant" in lowered or "unusual" in lowered:
        return explain_merchants(spend, retrieved_context)

    return explain_overspending(spend, retrieved_context)


def explain_overspending(spend: pd.DataFrame, retrieved_context: list[str]) -> str:
    category_totals = spend.groupby("category")["spend"].agg(["sum", "count", "mean"]).sort_values("sum", ascending=False)
    merchant_totals = spend.groupby(["merchant", "category"])["spend"].sum().sort_values(ascending=False)
    weekly = spend.assign(week=spend["date"].dt.to_period("W").astype(str)).groupby("week")["spend"].sum().sort_values(ascending=False)

    median_category = float(category_totals["sum"].median()) if len(category_totals) else 0.0
    overspend_categories = category_totals[category_totals["sum"] >= max(median_category * 1.35, category_totals["sum"].max() * 0.55)]

    lines = ["### Where you likely overspent", ""]
    for category, row in overspend_categories.head(4).iterrows():
        lines.append(
            f"- **{category}**: {row['sum']:.2f} across {int(row['count'])} transactions "
            f"(average {row['mean']:.2f})."
        )

    lines.extend(["", "### Main drivers"])
    for (merchant, category), total in merchant_totals.head(5).items():
        lines.append(f"- **{merchant}** ({category}): {total:.2f}")

    lines.extend(["", "### Highest-spend week"])
    if not weekly.empty:
        lines.append(f"- **{weekly.index[0]}**: {weekly.iloc[0]:.2f}")

    if retrieved_context:
        lines.extend(["", "### Statement evidence"])
        lines.extend(f"- {item}" for item in retrieved_context[:5])

    return "\n".join(lines)


def explain_biggest_transactions(spend: pd.DataFrame, retrieved_context: list[str]) -> str:
    biggest = spend.sort_values("spend", ascending=False).head(10)
    lines = ["### Biggest transactions", ""]
    for row in biggest.itertuples():
        lines.append(f"- **{row.spend:.2f}** on {row.date.date()} at **{row.merchant}** ({row.category})")
    return "\n".join(lines)


def explain_categories(spend: pd.DataFrame, retrieved_context: list[str]) -> str:
    category_totals = spend.groupby("category")["spend"].sum().sort_values(ascending=False)
    total = float(category_totals.sum())
    lines = ["### Category breakdown", ""]
    for category, amount in category_totals.items():
        share = amount / total * 100 if total else 0
        lines.append(f"- **{category}**: {amount:.2f} ({share:.1f}%)")
    return "\n".join(lines)


def explain_merchants(spend: pd.DataFrame, retrieved_context: list[str]) -> str:
    merchant_totals = spend.groupby(["merchant", "category"])["spend"].agg(["sum", "count"]).sort_values("sum", ascending=False)
    lines = ["### Merchant patterns", ""]
    for (merchant, category), row in merchant_totals.head(10).iterrows():
        lines.append(f"- **{merchant}** ({category}): {row['sum']:.2f} across {int(row['count'])} transactions")
    return "\n".join(lines)
