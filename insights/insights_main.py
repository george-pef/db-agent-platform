"""
Insights Agent — Project 3 Entrypoint
======================================

Autonomously explores a documented database, generates analytical goals,
runs them through the Q&A pipeline (real SQL execution), and synthesizes
the findings into a ranked executive briefing.

Usage:
    # Autonomous mode (explores everything):
    python3 insights/insights_main.py

    # Focused mode (concentrates on a specific area):
    python3 insights/insights_main.py "loan payments and risk analysis"
"""

import sys
import os
import json

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
load_dotenv()

from qa.indexing.index_cache import build_or_load_index
from insights.agents.goal_explorer import explore_goals
from insights.agents.insight_runner import run_goals
from insights.agents.insight_synthesizer import synthesize_insights

DOC_PATH = "generated_docs/schema_1_documentation.json"
OUTPUT_DIR = "generated_insights"
N_GOALS = 6


def run_insights(focus: str = "") -> None:
    """Runs the full insights pipeline: explore → execute → synthesize."""

    # 1. Load/build index (cached)
    bundle = build_or_load_index(DOC_PATH)

    # 2. Goal exploration
    print("\n" + "=" * 60)
    print("  STAGE 1-2: GOAL EXPLORATION")
    print("=" * 60)
    goals_result = explore_goals(bundle.doc, n_goals=N_GOALS, focus=focus)

    # 3. Execute goals via Q&A pipeline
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

    # 4-5. Synthesize + self-reflect
    print("\n" + "=" * 60)
    print("  STAGE 4-5: SYNTHESIS & SELF-REFLECTION")
    print("=" * 60)
    summary = synthesize_insights(insight_bundle)

    # 6. Display results
    print("\n" + "=" * 60)
    print("  EXECUTIVE BRIEFING")
    print("=" * 60)
    print(f"\n  📰 {summary.headline}\n")
    print(f"  {summary.summary}\n")

    print("  --- RANKED INSIGHTS ---\n")
    for insight in summary.insights:
        icon = {"opportunity": "💡", "risk": "⚠️", "trend": "📈",
                "anomaly": "🔍", "kpi": "📊"}.get(insight.category, "📋")
        print(f"  {insight.importance}. {icon} {insight.title}")
        print(f"     {insight.finding}")
        print(f"     Impact: {insight.business_impact}")
        print(f"     Chart: {insight.chart_suggestion}")
        print()

    print("  --- RECOMMENDED ACTIONS ---\n")
    for i, action in enumerate(summary.recommended_actions, 1):
        print(f"  {i}. {action}")

    # 7. Save to disk
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    focus_tag = focus.replace(" ", "_")[:30] if focus else "overview"
    output_path = os.path.join(OUTPUT_DIR, f"briefing_{focus_tag}.json")

    output_data = {
        "domain": goals_result.domain,
        "domain_context": goals_result.domain_context,
        "focus": focus or "general overview",
        "headline": summary.headline,
        "summary": summary.summary,
        "insights": [i.model_dump() for i in summary.insights],
        "recommended_actions": summary.recommended_actions,
        "goals_attempted": len(goals_result.goals),
        "goals_successful": len(insight_bundle.successful),
        "goals_failed": len(insight_bundle.failed),
        "raw_results": [
            {
                "question": r.goal.question,
                "perspective": r.goal.perspective,
                "success": r.success,
                "answer": r.answer.answer if r.answer else None,
                "sql": r.answer.sql if r.answer else None,
                "data_preview": r.answer.result.preview(max_rows=5) if r.answer and r.answer.result else None,
                "error": r.error,
            }
            for r in insight_bundle.results
        ],
    }

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(output_data, f, ensure_ascii=False, indent=2)
    print(f"\n  Saved to {output_path}")


def main():
    print("\n" + "=" * 60)
    print("  INSIGHTS AGENT — AUTONOMOUS DATA EXPLORATION")
    print("=" * 60)

    focus = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else ""
    if focus:
        print(f"  Focus: {focus}")
    else:
        print("  Mode: autonomous (no focus specified)")

    run_insights(focus=focus)


if __name__ == "__main__":
    main()