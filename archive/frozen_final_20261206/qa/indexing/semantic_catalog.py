from dataclasses import dataclass
from typing import List
from core.embeddings import get_embeddings_batch, cosine_similarity
from qa.indexing.doc_loader import ColumnDoc, LoadedDocumentation


@dataclass
class CatalogEntry:
    """
    One searchable entry in the semantic catalog: a column, plus the
    embedding of its business meaning (name + description). Retrieval
    matches a user question against these embeddings to find relevant
    columns even when raw column names are opaque (e.g. 'col_37').
    """
    column: ColumnDoc
    embedding: List[float]

    @property
    def searchable_text(self) -> str:
        return _column_to_text(self.column)


def _column_to_text(col: ColumnDoc) -> str:
    """
    Builds the text that represents a column's *business meaning* for
    embedding. Combines table context, business name, and description —
    NOT the raw column name — so retrieval is driven by semantics, which
    is exactly the advantage the documentation gives us over raw-schema
    text-to-SQL systems.
    """
    parts = [
        f"Table: {col.table_name}",
        f"Field: {col.business_name}",
        col.business_description,
    ]
    # Include a few sample values — they help disambiguate meaning
    # (e.g. distinguishing a 'status' of 'Active/Dormant' from one of
    # 'Deposit/Withdrawal').
    if col.sample_values:
        sample_str = ", ".join(str(s) for s in col.sample_values[:3])
        parts.append(f"Examples: {sample_str}")
    return ". ".join(p for p in parts if p)


class SemanticCatalog:
    """
    An in-memory semantic index over all documented columns. Built once
    (offline) from the documentation artifact; queried per user question
    to retrieve the most relevant columns for schema linking.
    """

    def __init__(self, entries: List[CatalogEntry]):
        self.entries = entries

    @classmethod
    def build(cls, doc: LoadedDocumentation) -> "SemanticCatalog":
        """
        Builds the catalog by embedding every column's business meaning in
        a single batched embeddings call.
        """
        texts = [_column_to_text(col) for col in doc.columns]
        if not texts:
            return cls(entries=[])

        embeddings = get_embeddings_batch(texts)
        entries = [
            CatalogEntry(column=col, embedding=emb)
            for col, emb in zip(doc.columns, embeddings)
        ]
        print(f"  [semantic_catalog] Built catalog with {len(entries)} column entries.")
        return cls(entries=entries)

    def search(self, query: str, top_k: int = 15) -> List[ColumnDoc]:
        """
        Returns the top_k most semantically relevant columns for a natural
        language query, ranked by cosine similarity between the query
        embedding and each column's business-meaning embedding.

        top_k defaults to 15 because schema linking should be generous at
        this stage — better to retrieve a few too many columns (the SQL
        generator can ignore extras) than to miss a needed one. The join
        graph and value linking stages narrow things down afterwards.
        """
        if not self.entries:
            return []

        query_embedding = get_embeddings_batch([query])[0]

        scored = [
            (cosine_similarity(query_embedding, entry.embedding), entry.column)
            for entry in self.entries
        ]
        scored.sort(key=lambda x: x[0], reverse=True)

        return [col for _, col in scored[:top_k]]

    def search_with_scores(self, query: str, top_k: int = 15) -> List[tuple]:
        """Same as search() but returns (score, ColumnDoc) tuples for debugging."""
        if not self.entries:
            return []

        query_embedding = get_embeddings_batch([query])[0]
        scored = [
            (cosine_similarity(query_embedding, entry.embedding), entry.column)
            for entry in self.entries
        ]
        scored.sort(key=lambda x: x[0], reverse=True)
        return scored[:top_k]