from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
from collections import deque
from qa.indexing.doc_loader import LoadedDocumentation, RelationshipDoc


@dataclass
class JoinStep:
    """One hop in a join path: how to connect two adjacent tables."""
    source_table: str
    source_column: str
    target_table: str
    target_column: str
    relationship_label: str
    relationship_source: str


@dataclass
class JoinGraph:
    """
    An undirected graph of tables connected by documented relationships
    (DB foreign keys, inferred FKs, or human-feedback relationships). Used
    to find how a set of tables selected by schema linking should be joined
    together in the generated SQL.

    In a star schema this finds fact->dimension links directly; in more
    complex schemas, BFS discovers intermediate bridge tables that pure
    vector similarity would miss (Opus's point: graph traversal catches
    join paths semantic search alone can't).
    """
    # adjacency: {table: [(neighbor_table, JoinStep), ...]}
    adjacency: Dict[str, List[Tuple[str, JoinStep]]] = field(default_factory=dict)

    @classmethod
    def build(cls, doc: LoadedDocumentation) -> "JoinGraph":
        """Builds the undirected join graph from documented relationships."""
        adjacency: Dict[str, List[Tuple[str, JoinStep]]] = {t: [] for t in doc.tables}

        for rel in doc.relationships:
            # Forward step: source -> target
            fwd = JoinStep(
                source_table=rel.source_table,
                source_column=rel.source_column,
                target_table=rel.target_table,
                target_column=rel.target_column,
                relationship_label=rel.relationship_label,
                relationship_source=rel.relationship_source,
            )
            # Reverse step: target -> source (same columns, swapped roles)
            rev = JoinStep(
                source_table=rel.target_table,
                source_column=rel.target_column,
                target_table=rel.source_table,
                target_column=rel.source_column,
                relationship_label=rel.relationship_label,
                relationship_source=rel.relationship_source,
            )

            adjacency.setdefault(rel.source_table, [])
            adjacency.setdefault(rel.target_table, [])
            adjacency[rel.source_table].append((rel.target_table, fwd))
            adjacency[rel.target_table].append((rel.source_table, rev))

        print(f"  [join_graph] Built graph: {len(adjacency)} tables, "
              f"{len(doc.relationships)} relationship(s).")
        return cls(adjacency=adjacency)

    def find_path(self, start_table: str, end_table: str) -> Optional[List[JoinStep]]:
        """
        Finds the shortest join path between two tables via BFS. Returns a
        list of JoinSteps to traverse, or None if the tables aren't
        connected. Returns an empty list if start == end (no join needed).
        """
        if start_table == end_table:
            return []
        if start_table not in self.adjacency or end_table not in self.adjacency:
            return None

        visited = {start_table}
        # queue holds (current_table, path_of_steps_so_far)
        queue = deque([(start_table, [])])

        while queue:
            current, path = queue.popleft()
            for neighbor, step in self.adjacency.get(current, []):
                if neighbor in visited:
                    continue
                new_path = path + [step]
                if neighbor == end_table:
                    return new_path
                visited.add(neighbor)
                queue.append((neighbor, new_path))

        return None  # not connected

    def connect_tables(self, tables: List[str]) -> List[JoinStep]:
        """
        Given a set of tables that need to appear in one query, returns the
        join steps needed to connect them all into a single joined structure.

        Strategy: anchor on the first table, then find a path from the
        connected set to each remaining table. Deduplicates steps so the
        same join isn't emitted twice. This is a pragmatic 'connect all
        selected tables' approach, sufficient for the star/snowflake schemas
        this system targets.
        """
        if len(tables) <= 1:
            return []

        connected = {tables[0]}
        all_steps: List[JoinStep] = []
        seen_edges = set()

        for target in tables[1:]:
            if target in connected:
                continue
            # Find a path from any already-connected table to this target.
            best_path = None
            for src in connected:
                path = self.find_path(src, target)
                if path is not None and (best_path is None or len(path) < len(best_path)):
                    best_path = path
            if best_path is None:
                print(f"  [join_graph] WARNING: no join path found to '{target}'.")
                continue
            for step in best_path:
                edge_key = tuple(sorted([
                    f"{step.source_table}.{step.source_column}",
                    f"{step.target_table}.{step.target_column}",
                ]))
                if edge_key not in seen_edges:
                    seen_edges.add(edge_key)
                    all_steps.append(step)
                connected.add(step.target_table)
                connected.add(step.source_table)

        return all_steps