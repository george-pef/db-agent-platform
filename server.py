"""
FastAPI server that wraps the Q&A and Insights pipelines as REST endpoints,
serving the HTML frontend.

Endpoints:
  GET  /                  → serves the UI (ui/index.html)
  GET  /api/documentation → returns the documentation JSON
  POST /api/qa            → runs a question through the Q&A pipeline
  POST /api/insights      → runs the insights pipeline (autonomous or focused)

Usage:
  python3 server.py
  → opens http://localhost:8000
"""

import os
import sys
import json
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from decimal import Decimal
import json

class DecimalEncoder(json.JSONEncoder):
    """Converts Decimal values to float for JSON serialization."""
    def default(self, obj):
        if isinstance(obj, Decimal):
            return float(obj)
        return super().default(obj)

from fastapi.staticfiles import StaticFiles

from dotenv import load_dotenv
load_dotenv()

from qa.indexing.index_cache import build_or_load_index, IndexBundle
from qa.agents.schema_linker import link_schema
from qa.agents.sql_generator import generate_sql_candidates
from qa.agents.refiner import refine_all_candidates
from qa.agents.candidate_selector import select_best_candidate
from qa.agents.answer_synthesizer import synthesize_answer
from insights.agents.goal_explorer import explore_goals
from insights.agents.insight_runner import run_goals
from insights.agents.insight_synthesizer import synthesize_insights

DOC_PATH = "generated_docs/schema_1_documentation.json"

# Global index bundle — loaded once at startup, shared across all requests.
_bundle: IndexBundle = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load the index bundle once when the server starts."""
    global _bundle
    print("\n[server] Loading index bundle...")
    _bundle = build_or_load_index(DOC_PATH)
    print(f"[server] Ready: {len(_bundle.doc.tables)} tables, "
          f"{len(_bundle.doc.columns)} columns, "
          f"{len(_bundle.doc.relationships)} relationships.\n")
    yield


app = FastAPI(title="Schema Intelligence Platform", lifespan=lifespan)

# Serve static files (the UI)
os.makedirs("ui", exist_ok=True)
app.mount("/ui", StaticFiles(directory="ui"), name="ui")


@app.get("/")
async def serve_ui():
    """Serves the main HTML page."""
    return FileResponse("ui/index.html", headers={"Cache-Control": "no-store, max-age=0"})


@app.get("/api/documentation")
async def get_documentation():
    """Returns the full documentation JSON (for the Documentation tab)."""
    with open(DOC_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)
    return JSONResponse(data)


@app.post("/api/qa")
async def run_qa(request: Request):
    """
    Runs a question through the full Q&A pipeline.

    Request body: {"question": "How many active customers per segment?"}
    Response: {"answer": "...", "sql": "...", "data": {...}, "grounding_passed": true}
    """
    body = await request.json()
    question = body.get("question", "").strip()

    if not question:
        return JSONResponse({"error": "No question provided."}, status_code=400)

    try:
        # Stage 1-2: Schema linking
        linked = link_schema(
            question=question,
            catalog=_bundle.catalog,
            value_index=_bundle.value_index,
            join_graph=_bundle.join_graph,
        )

        if not linked.understanding.is_answerable:
            return JSONResponse({
                "answer": f"I can't answer that from this database. {linked.understanding.unanswerable_reason}",
                "sql": "",
                "columns": [],
                "rows": [],
                "grounding_passed": True,
                "is_answerable": False,
            })

        # Stage 3: SQL generation
        candidates = generate_sql_candidates(question, linked)

        # Stage 4: Execution-guided refinement
        refined = refine_all_candidates(question, linked, candidates)

        # Stage 5: Candidate selection
        outcome = select_best_candidate(refined)

        # Stage 6: Answer synthesis + grounding
        final = synthesize_answer(question, outcome)

        # Serialize result
        result = {
            "answer": final.answer,
            "sql": final.sql,
            "columns": final.result.columns if final.result else [],
            "rows": [list(r) for r in final.result.rows] if final.result else [],
            "row_count": final.result.row_count if final.result else 0,
            "grounding_passed": final.grounding_passed,
            "grounding_issues": final.grounding_issues or [],
            "confidence_note": final.confidence_note,
            "is_answerable": True,
            "agreement": f"{outcome.agreement_count}/{outcome.total_executable}" if outcome else "0/0",
        }
        return JSONResponse(json.loads(json.dumps(result, cls=DecimalEncoder)))

    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


from sqlalchemy import text as sql_text

def get_social_engine():
    """Separate engine for social_db."""
    from sqlalchemy import create_engine
    from dotenv import dotenv_values
    env = dotenv_values(".env")
    user = env.get("DB_USER")
    password = env.get("DB_PASSWORD")
    host = env.get("DB_HOST", "127.0.0.1")
    port = env.get("DB_PORT", "3306")
    return create_engine(
        f"mysql+pymysql://{user}:{password}@{host}:{port}/social_db",
        pool_pre_ping=True
    )


@app.get("/api/social/overview")
async def social_overview():
    """Overall sentiment stats per brand."""
    engine = get_social_engine()
    with engine.connect() as conn:
        rows = conn.execute(sql_text("""
            SELECT
                b.brand_name,
                b.brand_type,
                COUNT(*) as total_posts,
                SUM(CASE WHEN p.sentiment_overall='positive' THEN 1 ELSE 0 END) as positive,
                SUM(CASE WHEN p.sentiment_overall='negative' THEN 1 ELSE 0 END) as negative,
                SUM(CASE WHEN p.sentiment_overall='neutral'  THEN 1 ELSE 0 END) as neutral,
                ROUND(AVG(p.sentiment_score), 3) as avg_score
            FROM fact_post p
            JOIN dim_brand b ON p.brand_key = b.brand_key
            GROUP BY b.brand_name, b.brand_type
            ORDER BY avg_score DESC
        """)).fetchall()
    result = [dict(r._mapping) for r in rows]
    return JSONResponse(json.loads(json.dumps(result, cls=DecimalEncoder)))


@app.get("/api/social/topics/{brand_name}")
async def social_topics(brand_name: str):
    """Sentiment per topic for a specific brand."""
    engine = get_social_engine()
    with engine.connect() as conn:
        rows = conn.execute(sql_text("""
            SELECT
                t.topic_name,
                COUNT(*) as mentions,
                SUM(CASE WHEN a.sentiment='positive' THEN 1 ELSE 0 END) as positive,
                SUM(CASE WHEN a.sentiment='negative' THEN 1 ELSE 0 END) as negative,
                ROUND(AVG(a.sentiment_score), 3) as avg_score
            FROM fact_post_aspect a
            JOIN dim_brand b ON a.brand_key = b.brand_key
            JOIN dim_topic t ON a.topic_key = t.topic_key
            WHERE b.brand_name = :brand
            GROUP BY t.topic_name
            ORDER BY mentions DESC
        """), {"brand": brand_name}).fetchall()
    result = [dict(r._mapping) for r in rows]
    return JSONResponse(json.loads(json.dumps(result, cls=DecimalEncoder)))


@app.get("/api/social/trend/{brand_name}")
async def social_trend(brand_name: str):
    """Daily sentiment trend for a brand."""
    engine = get_social_engine()
    with engine.connect() as conn:
        rows = conn.execute(sql_text("""
            SELECT
                p.date_key,
                COUNT(*) as posts,
                ROUND(AVG(p.sentiment_score), 3) as avg_sentiment
            FROM fact_post p
            JOIN dim_brand b ON p.brand_key = b.brand_key
            WHERE b.brand_name = :brand
            GROUP BY p.date_key
            ORDER BY p.date_key
        """), {"brand": brand_name}).fetchall()
    result = [dict(r._mapping) for r in rows]
    return JSONResponse(json.loads(json.dumps(result, cls=DecimalEncoder)))


@app.get("/api/social/competitive")
async def social_competitive():
    """Topic-level competitive comparison across all brands."""
    engine = get_social_engine()
    with engine.connect() as conn:
        rows = conn.execute(sql_text("""
            SELECT
                t.topic_name,
                b.brand_name,
                ROUND(AVG(a.sentiment_score), 3) as avg_score,
                COUNT(*) as mentions
            FROM fact_post_aspect a
            JOIN dim_brand b ON a.brand_key = b.brand_key
            JOIN dim_topic t ON a.topic_key = t.topic_key
            GROUP BY t.topic_name, b.brand_name
            HAVING mentions >= 3
            ORDER BY t.topic_name, avg_score DESC
        """)).fetchall()
    result = [dict(r._mapping) for r in rows]
    return JSONResponse(json.loads(json.dumps(result, cls=DecimalEncoder)))


@app.post("/api/intelligence")
async def intelligence_endpoint(request: Request):
    """
    Unified Intelligence endpoint with multi-turn conversation support.
    
    Request body:
    {
        "input": "Show me a bar chart of sentiment per brand",
        "schema": "social_db",
        "session_id": "uuid-1234",
        "conversation_history": [
            {"role": "user", "content": "How many posts per brand?"},
            {"role": "assistant", "content": "Company 1 has 155 posts..."}
        ]
    }
    """
    body = await request.json()
    user_input = body.get("input", "").strip()
    schema_name = body.get("schema", "social_db")
    session_id = body.get("session_id", "unknown")
    conversation_history = body.get("conversation_history", [])

    if not user_input:
        return JSONResponse({"error": "No input provided."}, status_code=400)

    print(f"\n[server] session={session_id} | schema={schema_name} | "
          f"history_turns={len(conversation_history)}")

    try:
        from social.pipeline.social_orchestrator import run_intelligence
        result = run_intelligence(
            user_input=user_input,
            schema_name=schema_name,
            conversation_history=conversation_history,
        )

        def item_json(c):
            return {
                "question": c.question,
                "purpose": c.purpose,
                "status": c.status,
                "message": c.message,
                "sql": c.sql,
                "columns": c.columns,
                "rows": c.rows[:500],
                "row_count": len(c.rows),
                "spec": c.spec,
                "title": c.title,
                "insight": c.insight,
                "grounding_passed": c.grounding_passed,
                "issues": (c.grounding_issues or [])[:3],
                "has_chart": c.has_chart,
            }

        output = {
            "input": user_input,
            "session_id": session_id,
            "intent": result.intent.intent,
            "focus": result.intent.focus,
            "explicit_chart_type": result.intent.explicit_chart_type,
            "schema": schema_name,
            "status": result.status,
            "needs_hitl": result.needs_hitl,
            "text_answer": result.text_answer,
            "sql": result.sql,
            "dashboard": ({"title": result.dashboard.title,
                           "not_available": result.dashboard.not_available,
                           "summary": result.dashboard.summary,
                           "summary_grounded": result.dashboard.summary_grounded,
                           "period": result.dashboard.period,
                           "layout": result.dashboard.layout}
                          if result.dashboard else None),
            "kpis": [item_json(k) for k in result.kpis],
            "charts": [item_json(c) for c in result.charts],
            "error": result.error,
        }

        payload = json.loads(json.dumps(
            output,
            default=lambda o: float(o) if isinstance(o, Decimal) else str(o)
        ))
        # Optional record of what the UI showed (06/12, evaluation of the held-out dashboards): with UI_LOG_DIR set,
        # every response (SQL, rows, charts, layout) is saved, so screenshots and graded data come from the same run.
        log_dir = os.environ.get("UI_LOG_DIR")
        if log_dir:
            try:
                from datetime import datetime as _dt
                os.makedirs(log_dir, exist_ok=True)
                with open(os.path.join(log_dir, f"ui_{_dt.now():%Y%m%d_%H%M%S}.json"), "w", encoding="utf-8") as f:
                    json.dump(payload, f, ensure_ascii=False, indent=1)
            except Exception as log_error:
                print(f"[server] UI log not written: {log_error}")
        return JSONResponse(payload)

    except Exception as e:
        import traceback; traceback.print_exc()
        return JSONResponse({"error": str(e)}, status_code=500)


@app.post("/api/feedback")
async def feedback_endpoint(request: Request):
    """
    Golden examples (25/11): the user marks an answer or a chart as correct (verified) or wrong (with a reason).
    Body: {"schema", "question", "sql", "verdict": "correct"|"wrong", "reason", "answer"}
    """
    body = await request.json()
    schema, question = body.get("schema", ""), (body.get("question") or "").strip()
    verdict, sql = body.get("verdict"), body.get("sql") or ""
    if not schema or not question or verdict not in ("correct", "wrong"):
        return JSONResponse({"error": "schema, question and verdict are required"}, status_code=400)
    try:
        from qa import golden
        from social.pipeline.social_orchestrator import _get_doc_path
        doc_path = _get_doc_path(schema)
        sig = ""
        if verdict == "correct" and sql:
            os.environ["DB_NAME"] = schema
            from qa.agents.sql_executor import execute_sql
            r = execute_sql(sql)
            if not r.success:
                return JSONResponse({"error": f"the SQL does not run: {r.error}"}, status_code=400)
            sig = golden.signature(r.columns, r.rows)
        e = golden.add(doc_path, question, sql, verdict, body.get("reason", ""), sig, body.get("answer", ""))
        print(f"[feedback] {verdict}: {question[:70]}")
        return JSONResponse({"ok": True, "verdict": e["verdict"]})
    except Exception as ex:
        return JSONResponse({"error": str(ex)}, status_code=500)


if __name__ == "__main__":
    import uvicorn
    print("\n" + "=" * 50)
    print("  Schema Intelligence Platform")
    print("  http://localhost:8000")
    print("=" * 50 + "\n")
    uvicorn.run(app, host="0.0.0.0", port=8000)