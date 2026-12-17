from dataclasses import dataclass
from typing import List
from core.embeddings import get_embeddings_batch, cosine_similarity


@dataclass
class DocChunk:
    """A single retrievable piece of supplementary documentation."""
    text: str
    source_file: str
    embedding: List[float]


def chunk_text(text: str, source_file: str) -> List[str]:
    """
    Splits raw document text into paragraph-level chunks.
    A "paragraph" is any block of text separated by one or more blank lines.
    Very short chunks (e.g. stray newlines, single words) are filtered out
    since they carry little retrievable meaning on their own.
    """
    raw_paragraphs = text.split("\n\n")
    chunks = []
    for para in raw_paragraphs:
        cleaned = para.strip()
        if len(cleaned) >= 10:  # skip near-empty fragments
            chunks.append(cleaned)
    return chunks


def build_vector_store(docs_by_file: dict) -> List[DocChunk]:
    """
    Builds an in-memory vector store from supplementary documentation.

    Args:
        docs_by_file: dict mapping {filename: raw_text_content}

    Returns:
        A list of DocChunk objects, each with its own embedding, ready
        for similarity search via retrieve_relevant_chunks().
    """
    all_chunk_texts = []
    all_chunk_sources = []

    for filename, content in docs_by_file.items():
        for chunk in chunk_text(content, filename):
            all_chunk_texts.append(chunk)
            all_chunk_sources.append(filename)

    if not all_chunk_texts:
        return []

    embeddings = get_embeddings_batch(all_chunk_texts)

    store = [
        DocChunk(text=t, source_file=s, embedding=e)
        for t, s, e in zip(all_chunk_texts, all_chunk_sources, embeddings)
    ]
    return store


def retrieve_relevant_chunks(
    query: str,
    store: List[DocChunk],
    top_k: int = 3,
    min_similarity: float = 0.3
) -> List[DocChunk]:
    """
    Retrieves the top_k most relevant chunks from the vector store for a
    given query (e.g. a table/column name list), using cosine similarity.

    Chunks below min_similarity are excluded entirely — if nothing in the
    docs is meaningfully related to this query, we return nothing rather
    than forcing in irrelevant text.
    """
    if not store:
        return []

    query_embedding = get_embeddings_batch([query])[0]

    scored = [
        (cosine_similarity(query_embedding, chunk.embedding), chunk)
        for chunk in store
    ]
    scored.sort(key=lambda x: x[0], reverse=True)

    relevant = [chunk for score, chunk in scored if score >= min_similarity]
    return relevant[:top_k]


def format_chunks_for_prompt(chunks: List[DocChunk]) -> str:
    """
    Formats a list of retrieved chunks into a single string block,
    suitable for inserting into an LLM prompt. Includes source filenames
    for traceability.
    """
    if not chunks:
        return "No relevant supplementary documentation found."

    lines = []
    for chunk in chunks:
        lines.append(f"[From {chunk.source_file}]: {chunk.text}")
    return "\n".join(lines)