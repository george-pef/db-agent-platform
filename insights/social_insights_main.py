"""
Social Insights — Autonomous sentiment analysis insights for social_db.

Runs the full insights pipeline (goal exploration → Q&A execution →
synthesis with autonomous ChartSpec) on the social media sentiment database.

Usage:
    python3 insights/social_insights_main.py
    python3 insights/social_insights_main.py "Company 1 vs competitors pricing"
"""

import sys
import os
import json
from decimal import Decimal

class DecimalEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, Decimal):
            return float(obj)
        return super().default(obj)

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
load_dotenv()

# Point to social_db
os.environ['DB_NAME'] = 'social_db'

from qa.indexing.index_cache import build_or_load_index
from qa.graph.qa_workflow import set_index_bundle
from insights.agents.goal_explorer import explore_goals
from insights.agents.insight_runner import run_goals
from insights.agents.insight_synthesizer import synthesize_insights

DOC_PATH = "generated_docs/social_db_documentation.json"
OUTPUT_DIR = "generated_insights"
N_GOALS = 6


def run_social_insights(focus: str = "") -> dict:
    """Runs the full autonomous insights pipeline on social_db."""

    bundle = build_or_load_index(DOC_PATH)
    set_index_bundle(bundle)

    print("\n" + "=" * 60)
    print("  STAGE 1-2: GOAL EXPLORATION (social_db)")
    print("=" * 60)
    goals_result = explore_goals(bundle.doc, n_goals=N_GOALS, focus=focus)

    print("\n" + "=" * 60)
    print("  STAGE 3: EXECUTING GOALS VIA Q&A PIPELINE")
    print("=" * 60)
    insight_bundle = run_goals(
        goals=goals_result.goals,
        catalog=bundle.catalog,
        value_index=bundle.value_index,
        join_graph=bundle.join_graph,
        domain=goals_result.domain,
        domain_context=goals_result.domain_context,
        focus=focus,
    )

    print("\n" + "=" * 60)
    print("  STAGE 4-5: SYNTHESIS + AUTONOMOUS CHART SPECS")
    print("=" * 60)
    summary = synthesize_insights(insight_bundle)

    # Display
    print("\n" + "=" * 60)
    print("  EXECUTIVE BRIEFING")
    print("=" * 60)
    print(f"\n  {summary.headline}\n")
    print(f"  {summary.summary}\n")

    print("  --- RANKED INSIGHTS + CHART SPECS ---\n")
    for ins in summary.insights:
        print(f"  {ins.importance}. {ins.title}")
        print(f"     {ins.finding}")
        if ins.chart_spec:
            cs = ins.chart_spec
            print(f"     Chart: {cs.chart_type} | x={cs.x_column} | y={cs.y_column} | color_by_value={cs.color_by_value}")
            print(f"     Reasoning: {cs.reasoning}")
        print()

    print("  --- RECOMMENDED ACTIONS ---\n")
    for i, action in enumerate(summary.recommended_actions, 1):
        print(f"  {i}. {action}")

    # Save JSON
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    focus_tag = focus.replace(" ", "_")[:30] if focus else "social_overview"
    output_path = os.path.join(OUTPUT_DIR, f"social_briefing_{focus_tag}.json")

    output_data = {
        "domain": goals_result.domain,
        "focus": focus or "social media sentiment overview",
        "headline": summary.headline,
        "summary": summary.summary,
        "insights": [
            {
                **i.model_dump(exclude={"chart_spec"}),
                "chart_spec": i.chart_spec.model_dump() if i.chart_spec else None,
            }
            for i in summary.insights
        ],
        "recommended_actions": summary.recommended_actions,
        "goals_attempted": len(goals_result.goals),
        "goals_successful": len(insight_bundle.successful),
        "raw_results": [
            {
                "question": r.goal.question,
                "perspective": r.goal.perspective,
                "success": r.success,
                "answer": r.answer.answer if r.answer else None,
                "sql": r.answer.sql if r.answer else None,
                "columns": r.answer.result.columns if r.answer and r.answer.result else [],
                "rows": [list(row) for row in r.answer.result.rows[:10]] if r.answer and r.answer.result else [],
                "chart_spec": next(
                    (i.chart_spec.model_dump() if i.chart_spec else None
                     for i in summary.insights
                     if r.goal.question[:50] in i.source_question
                     or i.source_question[:50] in r.goal.question),
                    None
                ),
                "error": r.error,
            }
            for r in insight_bundle.results
        ],
    }

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(output_data, f, ensure_ascii=False, indent=2, cls=DecimalEncoder)
    print(f"\n  Saved to {output_path}")

    return output_data


def main():
    print("\n" + "=" * 60)
    print("  SOCIAL INSIGHTS — AUTONOMOUS BRAND SENTIMENT ANALYSIS")
    print("=" * 60)

    focus = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else ""
    if focus:
        print(f"  Focus: {focus}")
    else:
        print("  Mode: autonomous (general social media overview)")

    run_social_insights(focus=focus)


if __name__ == "__main__":
    main()