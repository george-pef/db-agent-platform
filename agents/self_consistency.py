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
    Consolidates multiple versions of the SAME table (one per sample) into a single voted version, column by
    column, matching columns by NAME.

    Changed 25/11: columns used to be compared by position, and versions whose column list differed (another
    order, one column missing) were discarded; when all versions differed only the first survived, and a column
    it had skipped ended up "(unresolved)". Now every column that at least one version documented is voted on
    by the versions that contain it.
    """
    order: List[str] = []
    for t in tables:
        for c in t.columns:
            if c.column_name not in order:
                order.append(c.column_name)
    voted_columns = []
    for name in order:
        versions = [c for t in tables for c in t.columns if c.column_name == name]
        # one version per sample (a sample that repeated a column contributes its first occurrence)
        per_sample, seen_samples = [], set()
        for t in tables:
            for c in t.columns:
                if c.column_name == name and id(t) not in seen_samples:
                    per_sample.append(c)
                    seen_samples.add(id(t))
        voted_columns.append(_vote_on_column(per_sample or versions))
    reference = max(tables, key=lambda t: len(t.columns))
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

    # Tables are matched by NAME (changed 25/11). Before, samples whose ordered list of table names differed
    # from the most common one were discarded; when all three differed (another order, one table skipped) only
    # the first sample survived, and a table it had skipped was left entirely "(unresolved)" (dim_branch_2 in
    # the B2 run). Now every table that at least one sample documented is voted on by the samples containing it.
    valid_samples = samples
    order: List[str] = []
    for smp in samples:
        for t in smp.tables:
            if t.table_name not in order:
                order.append(t.table_name)
    voted_tables = []
    for name in order:
        versions = [next(t for t in smp.tables if t.table_name == name) for smp in samples
                    if any(t.table_name == name for t in smp.tables)]
        if len(versions) < len(samples):
            print(f"  [self-consistency] table '{name}' documented by {len(versions)}/{len(samples)} sample(s); kept.")
        voted_tables.append(_vote_on_table(versions) if len(versions) > 1 else versions[0])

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