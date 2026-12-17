import hashlib
from collections import defaultdict
from dataclasses import dataclass
from typing import List, Optional

from qa.agents.refiner import RefinedCandidate


@dataclass
class SelectionOutcome:
    """The chosen candidate plus context about how the vote went."""
    winner: Optional[RefinedCandidate]
    total_executable: int
    agreement_count: int          # how many candidates produced the winning result
    distinct_result_groups: int   # how many different result sets appeared
    reason: str = ""


def _result_signature(candidate: RefinedCandidate) -> str:
    """
    Builds a hash signature of a candidate's EXECUTION RESULT (not its SQL
    text). Two different SQL queries that return the same rows get the same
    signature — this is the core idea of execution-result self-consistency:
    we vote on what the query *returns*, not how it's written.

    Rows are sorted before hashing so that ordering differences (a query
    without ORDER BY vs one with) don't split otherwise-identical results.
    """
    result = candidate.result
    # Normalize: sort rows by their string representation for order-independence.
    normalized_rows = sorted(
        tuple(str(v) for v in row) for row in result.rows
    )
    payload = repr((sorted(result.columns), normalized_rows))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def select_best_candidate(refined: List[RefinedCandidate]) -> SelectionOutcome:
    """
    Stage 5 — execution-result self-consistency selection.

    Groups all EXECUTABLE candidates by the signature of their result set,
    then picks the largest group (the result the most independent queries
    agree on). Within the winning group, returns the candidate that needed
    the fewest fix attempts (a light preference for the "cleanest" query).

    This reuses the same voting philosophy as project 1's self-consistency:
    independent reasoning paths that converge on the same answer are more
    trustworthy. Two syntactically different SQL queries returning identical
    data count as agreement.

    (Extensible: a pairwise LLM selection agent — the CHASE-SQL SOTA method —
    can later replace or augment this by comparing candidates head-to-head.
    The interface stays the same: List[RefinedCandidate] -> SelectionOutcome.)
    """
    executable = [r for r in refined if r.is_executable]

    if not executable:
        return SelectionOutcome(
            winner=None,
            total_executable=0,
            agreement_count=0,
            distinct_result_groups=0,
            reason="No candidate executed successfully.",
        )

    # Group by execution-result signature.
    groups: dict = defaultdict(list)
    for cand in executable:
        groups[_result_signature(cand)].append(cand)

    # Largest group wins (most agreement). Ties broken by... just take the
    # first largest; within it, prefer fewest fix attempts.
    winning_group = max(groups.values(), key=len)
    winner = min(winning_group, key=lambda c: c.fix_attempts)

    outcome = SelectionOutcome(
        winner=winner,
        total_executable=len(executable),
        agreement_count=len(winning_group),
        distinct_result_groups=len(groups),
        reason=(
            f"{len(winning_group)}/{len(executable)} executable candidates agreed "
            f"on this result ({len(groups)} distinct result group(s))."
        ),
    )

    print(f"  [candidate_selector] {outcome.reason}")
    print(f"  [candidate_selector] Winner strategy: {winner.strategy}, "
          f"fix_attempts: {winner.fix_attempts}")
    return outcome