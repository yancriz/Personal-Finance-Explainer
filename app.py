from __future__ import annotations

from pathlib import Path
import tempfile

import streamlit as st

from finance_explainer.analysis import answer_question, build_spending_summary
from finance_explainer.parser import extract_pdf_text, parse_transactions
from finance_explainer.rag import TransactionRetriever


st.set_page_config(page_title="Personal Finance Explainer", page_icon="$", layout="wide")


def save_upload_to_temp(uploaded_file) -> Path:
    suffix = Path(uploaded_file.name).suffix or ".pdf"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(uploaded_file.getbuffer())
        return Path(tmp.name)


st.title("Personal Finance Explainer")
st.caption("Upload a bank statement PDF, then ask where your money went.")

uploaded = st.file_uploader("Bank statement PDF", type=["pdf"])

if uploaded is None:
    st.info("Upload a PDF bank statement to begin.")
    st.stop()

with st.spinner("Reading statement..."):
    pdf_path = save_upload_to_temp(uploaded)
    raw_text = extract_pdf_text(pdf_path)
    transactions = parse_transactions(raw_text)

if transactions.empty:
    st.error("I could not find transaction rows in this PDF. Try a statement with selectable text rather than a scanned image.")
    with st.expander("Extracted text preview"):
        st.text(raw_text[:5000] or "No text extracted.")
    st.stop()

summary = build_spending_summary(transactions)
retriever = TransactionRetriever.from_transactions(transactions)

metric_cols = st.columns(4)
metric_cols[0].metric("Transactions", f"{len(transactions):,}")
metric_cols[1].metric("Total spend", f"{summary.total_spend:,.2f}")
metric_cols[2].metric("Top category", summary.top_category)
metric_cols[3].metric("Largest purchase", f"{summary.largest_purchase:,.2f}")

left, right = st.columns([0.58, 0.42], gap="large")

with left:
    st.subheader("Ask a question")
    question = st.text_input("Question", value="Where did I overspend?")
    if question:
        with st.spinner("Analyzing spending..."):
            retrieved = retriever.search(question, k=8)
            response = answer_question(question, transactions, retrieved)
        st.markdown(response)

    st.subheader("Transactions")
    st.dataframe(
        transactions.sort_values("date", ascending=False),
        use_container_width=True,
        hide_index=True,
    )

with right:
    st.subheader("Spending by category")
    st.bar_chart(summary.category_totals)

    st.subheader("Top merchants")
    st.dataframe(summary.merchant_totals.head(10), use_container_width=True)

    with st.expander("Retrieved context"):
        for item in retriever.search(question if question else "spending", k=8):
            st.write(item)
