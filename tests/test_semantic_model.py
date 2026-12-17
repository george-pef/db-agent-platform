"""
Isolated test for dashboard/semantic_model.py (no LLM, no DB: uses the cached
index bundles in qa_cache/ for the distinct values).

Run:  PYTHONPATH=. python3proj tests/test_semantic_model.py
"""
import pickle

from dashboard.semantic_model import build_semantic_model
from qa.indexing.index_cache import _cache_path

passed = failed = 0


def check(name, cond, detail=""):
    global passed, failed
    print(f"{'PASS' if cond else 'FAIL'}  {name}" + (f"   ({detail})" if not cond and detail else ""))
    passed += bool(cond)
    failed += not cond


def model(doc_path):
    b = pickle.load(open(_cache_path(doc_path), "rb"))
    return build_semantic_model(b.doc, b.value_index.values_by_column(), b.table_stats)


def role(sm, t, c):
    col = sm.column(t, c)
    return col.role if col else None


# ---------------- social_db (curated doc)
S = model("generated_docs/social_db_documentation.json")
check("social: 3 fact tables", {t.name for t in S.facts()} == {"fact_post", "fact_post_aspect", "fact_sentiment_daily"},
      [t.name for t in S.facts()])
check("social: sentiment_score is an AVG measure", role(S, "fact_post", "sentiment_score") == "measure"
      and S.column("fact_post", "sentiment_score").aggregation == "avg")
check("social: likes is a SUM measure", S.column("fact_post", "likes_count").aggregation == "sum")
check("social: replies/impressions/reach are unusable",
      all(role(S, "fact_post", c) == "unusable" for c in ("replies_count", "impressions_count", "reach_score")))
check("social: daily topic_key unusable (always NULL)", role(S, "fact_sentiment_daily", "topic_key") == "unusable")
check("social: brand_key is a key", role(S, "fact_post", "brand_key") == "key")
check("social: date_key is time", role(S, "fact_post", "date_key") == "time")
check("social: processed_at / llm_model / is_mock technical",
      all(role(S, "fact_post", c) == "technical" for c in ("processed_at", "llm_model", "is_mock")))
check("social: brand_name is a category with the 5 brands",
      role(S, "dim_brand", "brand_name") == "category" and len(S.column("dim_brand", "brand_name").values) == 5)
check("social: brand_handle is not a grouping dimension", role(S, "dim_brand", "brand_handle") == "text")
check("social: industry (single value) is constant", role(S, "dim_brand", "industry") == "constant")
check("social: Topic reachable only from aspects",
      "dim_topic" in S.tables["fact_post_aspect"].reachable and "dim_topic" not in S.tables["fact_post"].reachable)
check("social: negative_pct flagged as percent", S.column("fact_sentiment_daily", "negative_pct").is_percent)
check("social: daily summary is pre-aggregated, posts are not",
      S.tables["fact_sentiment_daily"].pre_aggregated and not S.tables["fact_post"].pre_aggregated)
check("social: aspect grain is short", S.tables["fact_post_aspect"].grain == "aspect mention", S.tables["fact_post_aspect"].grain)
ea = S.entity_attributes()
check("social: Brand -> Brand Name, Topic -> Topic Name", ea.get("Brand") == "Brand Name" and ea.get("Topic") == "Topic Name", ea)
p = S.to_prompt()
check("social prompt lists NOT AVAILABLE with Replies", "NOT AVAILABLE" in p and "Replies" in p)
check("social prompt hides the pre-aggregated daily summary", "Sentiment Daily" not in p and "(daily)" not in p)
check("social prompt has no table/column names", "fact_post" not in p and "brand_key" not in p)

# ---------------- crm_dw, Condition A
A = model("generated_docs/schema_1_documentation.json")
check("crm A: 6 fact tables", len(A.facts()) == 6, [t.name for t in A.facts()])
check("crm A: transaction amount SUM", A.column("fact_transaction", "amount").aggregation == "sum")
check("crm A: balance_after AVG (semi-additive)", A.column("fact_transaction", "balance_after").aggregation == "avg")
check("crm A: int date_key into dim_date is time", role(A, "fact_transaction", "date_key") == "time")
check("crm A: is_late is a flag", role(A, "fact_loan_payment", "is_late") == "flag")
check("crm A: Geography reachable from transactions (snowflake via branch)",
      "dim_geography" in A.tables["fact_transaction"].reachable)
check("crm A: scd_version technical", role(A, "dim_customer", "scd_version") == "technical")
pa = A.to_prompt()
check("crm A: no fact marked pre-aggregated", not any(t.pre_aggregated for t in A.facts()))
eaA = A.entity_attributes()
check("crm A: Customer Segment -> Segment Name, Channel -> Channel Name",
      eaA.get("Customer Segment") == "Segment Name" and eaA.get("Channel") == "Channel Name", eaA)
check("crm A prompt has no social terms", not any(w in pa.lower() for w in ("brand", "sentiment", "topic")))
check("crm A prompt < 9000 chars", len(pa) < 9000, len(pa))

# ---------------- crm_dw, Condition B2 (column_N) — same logic, only doc metadata
B = model("generated_docs/crm_dw_anonymized_2_documentation.json")
check("crm B2: 6 fact tables", len(B.facts()) == 6, [t.name for t in B.facts()])
check("crm B2: entity names drop the _2 suffix", "Transaction" in [t.entity for t in B.facts()])
check("crm B2: '(unresolved)' columns are not dimensions",
      not any(c.role == "category" and "unresolved" in c.label.lower()
              for t in B.tables.values() for c in t.columns))

# schema_1_updated (legal processes): several dates are named for the planner
U = model("generated_docs/schema_1_updated_documentation.json")
pu = U.to_prompt()
check("updated: fact with 3 dates lists them by name", "Dates: " in pu and "Deadline Date" in pu and "Initiated Date" in pu)
check("updated: steps reach the legal action through the process", "dim_legal_action" in U.tables["fact_process_step"].reachable)
check("updated: overdue definition reaches the planner in business terms",
      "Defined conditions" in pu and "overdue when Completed Date > Deadline Date" in pu, [l for l in pu.splitlines() if "Defined" in l])
check("crm A / social: no false definitions", "Defined conditions" not in pa, [l for l in pa.splitlines() if "Defined" in l])
check("updated: step number is not a measure", U.column("fact_process_step", "step_number").role != "measure")

# 22/11: identifiers reach the planner (author handle), free text does not (post text)
ps = S.to_prompt() if "S" in dir() else ""
idl = [l for l in ps.splitlines() if "Identifiers" in l]
check("social: Author Handle listed as identifier, post text not", idl and "Author" in idl[0] and "Text" not in idl[0], idl)

# D6 (29/11): "customers by segment and region" counted account relationships; entities are counted in their table
_u = model("generated_docs/schema_1_updated_documentation.json").to_prompt()
_cnt = [l.split("(")[0].strip(" -") for l in _u.splitlines() if "counted here" in l]
check("Customer is countable in its own table, via Customer Segment and Geography",
      "Customer" in _cnt and any("Customer (" in l and "Customer Segment" in l and "Geography" in l
                                 for l in _u.splitlines() if "counted here" in l), _cnt)
check("look-ups (Date, Geography) are not offered as counts", "Date" not in _cnt and "Geography" not in _cnt, _cnt)

print(f"\n{passed}/{passed + failed} passed")
raise SystemExit(1 if failed else 0)
