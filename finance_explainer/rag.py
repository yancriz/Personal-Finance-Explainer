from __future__ import annotations

from dataclasses import dataclass

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


@dataclass
class TransactionRetriever:
    documents: list[str]
    vectorizer: TfidfVectorizer
    matrix: object

    @classmethod
    def from_transactions(cls, transactions: pd.DataFrame) -> "TransactionRetriever":
        documents = [
            (
                f"{row.date.date()} | {row.category} | {row.merchant} | "
                f"{row.description} | amount {row.amount:.2f} | spend {row.spend:.2f}"
            )
            for row in transactions.itertuples()
        ]
        vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
        matrix = vectorizer.fit_transform(documents or ["empty"])
        return cls(documents=documents, vectorizer=vectorizer, matrix=matrix)

    def search(self, query: str, k: int = 6) -> list[str]:
        if not self.documents:
            return []
        query_vector = self.vectorizer.transform([query])
        scores = cosine_similarity(query_vector, self.matrix).ravel()
        top_indexes = scores.argsort()[::-1][:k]
        return [self.documents[index] for index in top_indexes if scores[index] > 0]
