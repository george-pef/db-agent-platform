import os
import pickle
import hashlib
from dataclasses import dataclass
from typing import Optional

from qa.indexing.doc_loader import load_documentation, LoadedDocumentation
from qa.indexing.semantic_catalog import SemanticCatalog
from qa.indexing.value_index import ValueIndex
from qa.indexing.join_graph import JoinGraph

CACHE_DIR = "qa_cache"


@dataclass
class IndexBundle:
    """All three indexing structures bundled together for convenience."""
    doc: LoadedDocumentation
    catalog: SemanticCatalog
    value_index: ValueIndex
    join_graph: JoinGraph
    table_stats: dict = None  # {table_name: row_count} — populated at build time


def _doc_hash(json_path: str) -> str:
    """
    Returns a hash of the documentation JSON file's contents. If the
    documentation changes (schema re-documented, feedback applied), the
    cache is automatically invalidated and rebuilt.
    """
    with open(json_path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:16]


def _cache_path(json_path: str) -> str:
    """Derives a cache file path from the documentation JSON path + content hash."""
    base = os.path.splitext(os.path.basename(json_path))[0]
    doc_hash = _doc_hash(json_path)
    os.makedirs(CACHE_DIR, exist_ok=True)
    return os.path.join(CACHE_DIR, f"{base}_{doc_hash}.pkl")


def build_or_load_index(json_path: str, force_rebuild: bool = False) -> IndexBundle:
    """
    Loads the three indexing structures from cache if available, otherwise
    builds them from the documentation JSON and caches the result.

    Cache invalidation is automatic: the cache filename includes a hash of
    the documentation file's contents, so any change to the documentation
    (re-run of project 1, human feedback applied, schema change) produces a
    new hash and triggers a fresh build. Old cache files are left in place
    (harmless, can be cleaned up manually).

    The value_index requires a live DB connection at build time (it queries
    DISTINCT values), so the first build is slower. Subsequent loads from
    cache skip the DB entirely — only the documentation JSON is needed.

    Args:
        json_path: path to the project-1 documentation JSON artifact.
        force_rebuild: if True, ignores existing cache and rebuilds from scratch.
    """
    cache_file = _cache_path(json_path)

    if not force_rebuild and os.path.exists(cache_file):
        print(f"  [index_cache] Loading cached index from {cache_file}")
        try:
            with open(cache_file, "rb") as f:
                bundle = pickle.load(f)
            print(f"  [index_cache] Loaded: {len(bundle.doc.tables)} tables, "
                  f"{len(bundle.catalog.entries)} catalog entries, "
                  f"{len(bundle.value_index.value_map)} indexed values, "
                  f"{len(bundle.doc.relationships)} relationships.")
            return bundle
        except Exception as e:
            print(f"  [index_cache] Cache load failed ({e}), rebuilding...")

    # Build from scratch
    print(f"  [index_cache] Building index from {json_path}...")
    doc = load_documentation(json_path)
    catalog = SemanticCatalog.build(doc)
    value_index = ValueIndex.build(doc)
    join_graph = JoinGraph.build(doc)

    # Build table stats — row counts per table (schema-agnostic)
    table_stats = {}
    try:
        from sqlalchemy import create_engine, text
        from dotenv import dotenv_values
        env = dotenv_values(".env")
        db_name = os.environ.get('DB_NAME', env.get('DB_NAME', ''))
        engine = create_engine(
            f"mysql+pymysql://{env['DB_USER']}:{env['DB_PASSWORD']}"
            f"@{env.get('DB_HOST','127.0.0.1')}:{env.get('DB_PORT','3306')}/{db_name}"
        )
        with engine.connect() as conn:
            for table_name in doc.tables:
                try:
                    result = conn.execute(text(f"SELECT COUNT(*) FROM `{table_name}`"))
                    table_stats[table_name] = result.scalar()
                except Exception:
                    table_stats[table_name] = 0
        print(f"  [index_cache] Table stats: { {k:v for k,v in sorted(table_stats.items(), key=lambda x:-x[1])} }")
    except Exception as e:
        print(f"  [index_cache] WARNING: could not build table stats ({e})")

    bundle = IndexBundle(
        doc=doc,
        catalog=catalog,
        value_index=value_index,
        join_graph=join_graph,
        table_stats=table_stats,
    )

    try:
        with open(cache_file, "wb") as f:
            pickle.dump(bundle, f)
        print(f"  [index_cache] Cached to {cache_file}")
    except Exception as e:
        print(f"  [index_cache] WARNING: could not save cache ({e}). Will rebuild next time.")

    return bundle