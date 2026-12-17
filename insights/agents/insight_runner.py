from dataclasses import dataclass, field
from typing import List, Optional
from qa.indexing.doc_loader import LoadedDocumentation
from qa.indexing.semantic_catalog import SemanticCatalog
from qa.indexing.value_index import ValueIndex
from qa.indexing.join_graph import JoinGraph
from qa.agents.schema_linker import link_schema
from qa.agents.sql_generator import generate_sql_candidates
from qa.agents.refiner import refine_all_candidates
from qa.agents.candidate_selector import select_best_candidate
from qa.agents.answer_synthesizer import synthesize_answer, FinalAnswer
from insights.agents.goal_explorer import AnalyticalGoal


@dataclass
class InsightResult:
    """One executed insight: the original goal + the Q&A pipeline's answer."""
    goal: AnalyticalGoal
    answer: Optional[FinalAnswer]
    success: bool
    error: Optional[str] = None


@dataclass
class InsightBundle:
    """All executed insights, ready for synthesis and dashboard rendering."""
    domain: str
    domain_context: str
    focus: str
    results: List[InsightResult] = field(default_factory=list)

    @property
    def successful(self) -> List[InsightResult]:
        return [r for r in self.results if r.success]

    @property
    def failed(self) -> List[InsightResult]:
        return [r for r in self.results if not r.success]


def run_goals(
    goals: List[AnalyticalGoal],
    catalog: SemanticCatalog,
    value_index: ValueIndex,
    join_graph: JoinGraph,
    domain: str = "",
    domain_context: str = "",
    focus: str = "",
) -> InsightBundle:
    """
    Stage 3 of the insights pipeline: Execution via Q&A.

    Takes the analytical goals from the goal explorer and runs EACH one
    through the full Q&A pipeline (schema linking → SQL generation →
    execution-guided refinement → candidate selection → answer synthesis).

    This is where Principle 2 is enforced: every number in every insight
    comes from actual SQL execution against the live database, never from
    LLM imagination. The insights agent doesn't "think up" answers — it
    asks the Q&A system, which asks the database.

    Failed goals (unanswerable, no executable SQL, empty results) are
    recorded but don't stop the pipeline — the remaining insights are
    still valuable.
    """
    bundle = InsightBundle(
        domain=domain,
        domain_context=domain_context,
        focus=focus,
    )

    print(f"  [insight_runner] Running {len(goals)} goal(s) through Q&A pipeline...")

    for i, goal in enumerate(goals, 1):
        print(f"\n  [insight_runner] Goal {i}/{len(goals)}: {goal.question[:70]}...")

        try:
            # Stage 1-2: Schema linking
            linked = link_schema(
                question=goal.question,
                catalog=catalog,
                value_index=value_index,
                join_graph=join_graph,
                top_k_columns=12,
            )

            if not linked.understanding.is_answerable:
                bundle.results.append(InsightResult(
                    goal=goal, answer=None, success=False,
                    error=f"Not answerable: {linked.understanding.unanswerable_reason}"
                ))
                print(f"    [SKIP] Not answerable: {linked.understanding.unanswerable_reason}")
                continue

            # Stage 3: SQL generation
            candidates = generate_sql_candidates(goal.question, linked)

            # Stage 4: Execution-guided refinement
            refined = refine_all_candidates(goal.question, linked, candidates)

            # Stage 5: Candidate selection
            outcome = select_best_candidate(refined)

            # Stage 6: Answer synthesis + grounding
            final = synthesize_answer(goal.question, outcome)

            if final.answer and final.grounding_passed:
                bundle.results.append(InsightResult(
                    goal=goal, answer=final, success=True
                ))
                print(f"    [OK] {final.answer[:80]}...")
            else:
                error_msg = "Grounding check failed" if not final.grounding_passed else "No answer produced"
                bundle.results.append(InsightResult(
                    goal=goal, answer=final, success=False, error=error_msg
                ))
                print(f"    [WARN] {error_msg}")

        except Exception as e:
            bundle.results.append(InsightResult(
                goal=goal, answer=None, success=False, error=str(e)
            ))
            print(f"    [ERROR] {str(e)[:80]}")

    print(f"\n  [insight_runner] Done: {len(bundle.successful)}/{len(goals)} successful.")
    return bundle