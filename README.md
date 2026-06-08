# Personal Finance Explainer

Upload a bank statement PDF and ask questions like "where did I overspend?" The app extracts statement text, parses transactions, builds a lightweight retrieval index, and combines retrieved statement context with simple spending analysis.

## Features

- PDF text extraction with `pypdf`
- Transaction parsing for common bank statement table formats
- Merchant/category inference
- RAG-style retrieval over transaction snippets using TF-IDF
- Overspending analysis by category, merchant, and week
- Streamlit UI for uploads and chat-style questions

## Quick Start

```bash
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

Then open the local Streamlit URL in your browser.

## Example Questions

- Where did I overspend?
- Which category cost me the most?
- What were my biggest transactions?
- Did I spend too much on food?
- Show unusual merchants.

## Notes

Bank statements vary a lot. This project uses resilient heuristics for common PDF text layouts, but some statements may need a custom parser. It works best when statement lines include a date, description, and amount.
