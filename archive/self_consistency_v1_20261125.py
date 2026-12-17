from collections import Counter
from typing import List
import numpy as np

from core.embeddings import get_embeddings_batch, cosine_similarity
from models.schemas import DocumentationOutput, TableDocumentation, ColumnAnalysis

# Columns whose semantic name/description are clustered via embeddings
SIMILARITY_THRESHOLD = 0.85  # cosine similarity above this = "same cluster"


def _majority_vote_bool(values: List[bool]) -> bool:
    """Simple majority vote on a list of booleans. Ties default to True (safer to ask)."""
    counts = Counter(values)
    if counts[True] >= counts[False]:
        return True
    return False


def _cluster_by_semantic_similarity(texts: List[str]) -> List[List[int]]:
    """
    Clusters a list of texts by semantic similarity using embeddings.
    Greedy single-pass clustering: each text either joins the first cluster
    whose centroid is similar enough, or starts a new cluster.

    Returns a list of clusters, where each cluster is a list of indices into `texts`.
    """
    if len(texts) == 1:
        return [[0]]

    embeddings = get_embeddings_batch(texts)
    clusters: List[List[int]] = []
    cluster_centroids: List[np.ndarray] = []

    for i, emb in enumerate(embeddings):
        emb_arr = np.array(emb)
        placed = False

        for c_idx, centroid in enumerate(cluster_centroids):
            sim = cosine_similarity(emb_arr.tolist(), centroid.tolist())
            if sim >= SIMILARITY_THRESHOLD:
                clusters[c_idx].append(i)
                # Update centroid as running mean
                members = clusters[c_idx]
                cluster_centroids[c_idx] = np.mean(
                    [np.array(embeddings[m]) for m in members], axis=0
                )
                placed = True
                break

        if not placed:
            clusters.append([i])
            cluster_centroids.append(emb_arr)

    return clusters


def _pick_representative_index(texts: List[str], cluster: List[int]) -> int:
    """
    Within a winning cluster, returns the INDEX (into the original texts list)
    of the entry closest to the cluster's centroid. Returning the index (not just
    the text) lets the caller pull other paired fields from the SAME sample,
    avoiding mismatched name/description combinations.
    """
    if len(cluster) == 1:
        return cluster[0]

    cluster_texts = [texts[i] for i in cluster]
    embeddings = get_embeddings_batch(cluster_texts)
    centroid = np.mean([np.array(e) for e in embeddings], axis=0)

    best_local_idx = 0
    best_sim = -1.0
    for local_idx, emb in enumerate(embeddings):
        sim = cosine_similarity(emb, centroid.tolist())
        if sim > best_sim:
            best_sim = sim
            best_local_idx = local_idx

    # Map back from local cluster index to original index in `texts`
    return cluster[best_local_idx]


def _pick_representative(texts: List[str], cluster: List[int]) -> str:
    """Convenience wrapper: returns the representative TEXT (not index)."""
    idx = _pick_representative_index(texts, cluster)
    return texts[idx]


def _vote_on_column(columns: List[ColumnAnalysis]) -> ColumnAnalysis:
    """
    Given k versions of the same column (one per self-consistency sample),
    produces a single consolidated ColumnAnalysis:
      - needs_human_feedback: majority vote (boolean)
      - inferred_business_name + business_description: clustered TOGETHER by name
        similarity, then BOTH fields are taken from the SAME winning sample index.
        This avoids pairing a name from one sample with a description from another
        (which would be internally inconsistent, e.g. name says "Account ID" but
        description says "represents a date field").
      - sample_values / data_type: taken from the first sample (these are deterministic,
        derived from the live DB profiler, not LLM reasoning)
      - feedback_question: kept from the first sample that has needs_human_feedback=True,
        if the majority vote is True
    """
    needs_feedback_votes = [c.needs_human_feedback for c in columns]
    final_needs_feedback = _majority_vote_bool(needs_feedback_votes)

    # Cluster by NAME only, then pull the matching description from the SAME sample
    names = [c.inferred_business_name for c in columns]
    name_clusters = _cluster_by_semantic_similarity(names)
    largest_name_cluster = max(name_clusters, key=len)
    winning_idx = _pick_representative_index(names, largest_name_cluster)

    final_name = columns[winning_idx].inferred_business_name
    final_description = columns[winning_idx].business_description

    final_question = None
    if final_needs_feedback:
        for c in columns:
            if c.needs_human_feedback and c.feedback_question:
                final_question = c.feedback_question
                break

    return ColumnAnalysis(
        column_name=columns[0].column_name,
        inferred_business_name=final_name,
        data_type=columns[0].data_type,
        sample_values=columns[0].sample_values,
        business_description=final_description,
        needs_human_feedback=final_needs_feedback,
        feedback_question=final_question
    )


def _vote_on_table(tables: List[TableDocumentation]) -> TableDocumentation:
    """
    Consolidates multiple versions of the SAME table (one per sample) into
    a single voted version, column by column.

    Defensive column-count guard: occasionally a sample returns a different
    number of columns for the same table (e.g. dropping a column). Comparing
    columns by index across samples would then break, so we keep only the
    samples whose column-name signature matches the majority before voting.
    """
    # Group table-versions by their column-name signature, keep the majority.
    def _col_signature(t: TableDocumentation) -> tuple:
        return tuple(c.column_name for c in t.columns)

    signature_counts = Counter(_col_signature(t) for t in tables)
    majority_signature, _ = signature_counts.most_common(1)[0]

    valid_tables = [t for t in tables if _col_signature(t) == majority_signature]

    if len(valid_tables) < len(tables):
        discarded = len(tables) - len(valid_tables)
        print(f"  [self-consistency] WARNING: Discarded {discarded} version(s) of table "
              f"'{tables[0].table_name}' with mismatched column structure before column voting.")

    # If somehow nothing matches (shouldn't happen), fall back to the first version as-is.
    if not valid_tables:
        return tables[0]

    reference = valid_tables[0]
    num_columns = len(reference.columns)

    voted_columns = []
    for col_idx in range(num_columns):
        column_versions = [t.columns[col_idx] for t in valid_tables]
        voted_columns.append(_vote_on_column(column_versions))

    return TableDocumentation(
        table_name=reference.table_name,
        inferred_business_entity=reference.inferred_business_entity,
        table_description=reference.table_description,
        columns=voted_columns
    )


def apply_self_consistency(samples: List[DocumentationOutput]) -> DocumentationOutput:
    """
    Main entry point: takes k DocumentationOutput samples (from k independent
    LLM calls on the same input) and consolidates them into a single,
    stabilized DocumentationOutput using:
      - Majority voting for boolean flags (needs_human_feedback)
      - Semantic clustering + centroid-representative selection for free text
        (names, descriptions) to avoid penalizing valid paraphrases

    This directly addresses LLM non-determinism: a column that flips between
    "correctly identified" and "ambiguous" across runs will now be stabilized
    by the majority of k independent reasoning paths.

    Defensive validation: occasionally one LLM sample may return a different
    number of tables (e.g. accidentally dropping a table), which would break
    index-based comparison across samples. Any such malformed samples are
    discarded before voting, keeping only samples that match the majority
    table-count/structure.
    """
    if len(samples) == 1:
        return samples[0]

    # Group samples by their table-name signature (order + names), keep only
    # the samples matching the most common signature.
    def _signature(sample: DocumentationOutput) -> tuple:
        return tuple(t.table_name for t in sample.tables)

    signature_counts = Counter(_signature(s) for s in samples)
    majority_signature, _ = signature_counts.most_common(1)[0]

    valid_samples = [s for s in samples if _signature(s) == majority_signature]
    discarded_count = len(samples) - len(valid_samples)

    if discarded_count > 0:
        print(f"  [self-consistency] WARNING: Discarded {discarded_count} malformed "
              f"sample(s) with mismatched table structure before voting.")

    if len(valid_samples) == 1:
        return valid_samples[0]

    num_tables = len(valid_samples[0].tables)
    voted_tables = []
    for table_idx in range(num_tables):
        table_versions = [s.tables[table_idx] for s in valid_samples]
        voted_tables.append(_vote_on_table(table_versions))

    summaries = [s.overall_summary for s in valid_samples]
    summary_clusters = _cluster_by_semantic_similarity(summaries)
    largest_summary_cluster = max(summary_clusters, key=len)
    final_summary = _pick_representative(summaries, largest_summary_cluster)

    final_requires_feedback = any(
        col.needs_human_feedback
        for table in voted_tables
        for col in table.columns
    )

    # Vote on relationships: keep only those appearing in majority of samples (>= half).
    # A relationship is identified by its (source_table, source_column, target_table, target_column) key.
    relationship_counts: Counter = Counter()
    relationship_objects: dict = {}
    for sample in valid_samples:
        seen_in_this_sample = set()
        for rel in sample.relationships:
            key = (rel.source_table, rel.source_column, rel.target_table, rel.target_column)
            if key not in seen_in_this_sample:
                relationship_counts[key] += 1
                relationship_objects[key] = rel  # keep any one instance (fields are deterministic)
                seen_in_this_sample.add(key)

    majority_threshold = len(valid_samples) / 2  # strict majority: > half
    final_relationships = [
        relationship_objects[key]
        for key, count in relationship_counts.items()
        if count > majority_threshold
    ]

    return DocumentationOutput(
        tables=voted_tables,
        overall_summary=final_summary,
        requires_human_feedback=final_requires_feedback,
        relationships=final_relationships
    )