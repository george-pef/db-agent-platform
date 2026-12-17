"""
Isolated test for the FAN-TRAP check of qa/agents/sql_lint.py (no LLM, no DB).

Cases are the real SQL produced by the P4 baseline / after_doc runs (24/10),
plus a false-positive guard: every gold SQL of the P2 evaluation (crm_dw, 45
questions) must pass the check, i.e. the new rule never fires on correct SQL.

Run:  PYTHONPATH=. python3proj tests/test_sql_lint_fantrap.py
"""
import json

from qa.indexing.doc_loader import load_documentation
from qa.agents.sql_lint import lint_sql, check_join_traps, _Columns

SOCIAL = load_documentation("generated_docs/social_db_documentation.json")
CRM = load_documentation("generated_docs/schema_1_documentation.json")

passed = failed = 0


def fan(sql, doc):
    return [i for i in check_join_traps(sql, _Columns(doc.columns), doc.relationships)]


def expect(name, sql, doc, should_fire, must_contain=None):
    global passed, failed
    issues = fan(sql, doc)
    ok = bool(issues) == should_fire and (must_contain is None or any(must_contain in i for i in issues))
    print(f"{'PASS' if ok else 'FAIL'}  {name}")
    if not ok:
        print("      issues:", issues)
    passed += ok
    failed += not ok


# ---------------- must FIRE (real wrong SQL from the runs)
expect("S3-4 aspect + post joined through dim_brand",
       """SELECT dim_brand.brand_name, dim_topic.topic_name, COUNT(*) AS negative_count
          FROM fact_post_aspect JOIN dim_brand ON fact_post_aspect.brand_key = dim_brand.brand_key
          JOIN fact_post ON dim_brand.brand_key = fact_post.brand_key
          JOIN dim_topic ON fact_post_aspect.topic_key = dim_topic.topic_key
          WHERE fact_post.sentiment_overall = 'negative'
          GROUP BY dim_brand.brand_name, dim_topic.topic_name""",
       SOCIAL, True, must_contain="fact_post_aspect.post_key = fact_post.post_key")

expect("S1-2 daily summary + post joined through dim_brand",
       """SELECT dim_brand.brand_name, AVG(fact_post.sentiment_score) AS s,
                 DATE_FORMAT(fact_sentiment_daily.date_key, '%Y-%m') AS month
          FROM dim_brand JOIN fact_sentiment_daily ON dim_brand.brand_key = fact_sentiment_daily.brand_key
          JOIN fact_post ON dim_brand.brand_key = fact_post.brand_key
          GROUP BY dim_brand.brand_name, month""",
       SOCIAL, True, must_contain="pre-aggregated summary of fact_post")   # 22/11: was the generic "drill-across"

expect("S3-3 direct join on shared brand_key (no dimension in between)",
       """SELECT t.topic_name, COUNT(*) FROM fact_post_aspect a
          JOIN fact_post p ON a.brand_key = p.brand_key
          JOIN dim_topic t ON a.topic_key = t.topic_key
          WHERE p.sentiment_overall = 'negative' GROUP BY t.topic_name""",
       SOCIAL, True, must_contain="shared key")

expect("lint_sql() reports it too (wired into the pipeline)",
       """SELECT b.brand_name, COUNT(*) FROM fact_post_aspect a JOIN dim_brand b ON a.brand_key = b.brand_key
          JOIN fact_post p ON b.brand_key = p.brand_key GROUP BY b.brand_name""",
       SOCIAL, True)
issues = lint_sql("""SELECT b.brand_name, COUNT(*) FROM fact_post_aspect a JOIN dim_brand b ON a.brand_key = b.brand_key
                     JOIN fact_post p ON b.brand_key = p.brand_key GROUP BY b.brand_name""",
                  "negative posts per brand", SOCIAL.columns, SOCIAL.relationships)
ok = any(i.startswith(("FAN-TRAP", "CHASM-TRAP")) for i in issues)
print(f"{'PASS' if ok else 'FAIL'}  lint_sql returns FAN-TRAP"); passed += ok; failed += not ok

# ---------------- must NOT fire (correct SQL)
expect("aspect joined to post on its own key post_key",
       """SELECT b.brand_name, t.topic_name, COUNT(*) FROM fact_post_aspect a
          JOIN fact_post p ON a.post_key = p.post_key
          JOIN dim_brand b ON a.brand_key = b.brand_key
          JOIN dim_topic t ON a.topic_key = t.topic_key
          WHERE p.sentiment_overall = 'negative' GROUP BY b.brand_name, t.topic_name""",
       SOCIAL, False)

expect("one fact + several dimensions (star join)",
       """SELECT b.brand_name, DATE_FORMAT(d.date_key, '%Y-%m') m, AVG(p.sentiment_score)
          FROM fact_post p JOIN dim_brand b ON p.brand_key = b.brand_key
          JOIN dim_date d ON p.date_key = d.date_key GROUP BY b.brand_name, m""",
       SOCIAL, False)

expect("drill-across: two facts aggregated separately, then joined",
       """SELECT x.brand_name, x.posts, y.mentions FROM
          (SELECT dim_brand.brand_name, COUNT(*) posts FROM fact_post
             JOIN dim_brand ON fact_post.brand_key = dim_brand.brand_key GROUP BY dim_brand.brand_name) x
          JOIN
          (SELECT dim_brand.brand_name, COUNT(*) mentions FROM fact_post_aspect
             JOIN dim_brand ON fact_post_aspect.brand_key = dim_brand.brand_key GROUP BY dim_brand.brand_name) y
          ON x.brand_name = y.brand_name""",
       SOCIAL, False)

expect("CTE drill-across",
       """WITH a AS (SELECT brand_key, COUNT(*) n FROM fact_post GROUP BY brand_key),
               s AS (SELECT brand_key, SUM(post_count) m FROM fact_sentiment_daily GROUP BY brand_key)
          SELECT b.brand_name, a.n, s.m FROM dim_brand b JOIN a ON a.brand_key = b.brand_key
          JOIN s ON s.brand_key = b.brand_key""",
       SOCIAL, False)

# crm_dw snowflake chain: fact -> dim_account -> dim_branch -> dim_geography (many->one->one)
expect("crm chain fact_transaction -> dim_account -> dim_branch",
       """SELECT g.region, SUM(t.amount) FROM fact_transaction t
          JOIN dim_account a ON t.account_key = a.account_key
          JOIN dim_branch br ON a.branch_key = br.branch_key
          JOIN dim_geography g ON br.geography_key = g.geography_key GROUP BY g.region""",
       CRM, False)

# ---------------- FAN-TRAP (additive aggregate on the ONE side)
expect("FAN: AVG(post sentiment) after joining aspects (posts with 3 aspects weigh 3x)",
       """SELECT t.topic_name, AVG(p.sentiment_score) FROM fact_post_aspect a
          JOIN fact_post p ON a.post_key = p.post_key
          JOIN dim_topic t ON a.topic_key = t.topic_key GROUP BY t.topic_name""",
       SOCIAL, True, must_contain="FAN-TRAP: AVG(fact_post.sentiment_score)")
expect("FAN: SUM(likes) after joining aspects",
       """SELECT b.brand_name, SUM(fact_post.likes_count) FROM fact_post
          JOIN fact_post_aspect ON fact_post_aspect.post_key = fact_post.post_key
          JOIN dim_brand b ON fact_post.brand_key = b.brand_key GROUP BY b.brand_name""",
       SOCIAL, True, must_contain="FAN-TRAP: SUM(fact_post.likes_count)")
expect("no FAN: COUNT(DISTINCT post) after joining aspects",
       """SELECT t.topic_name, COUNT(DISTINCT p.post_key) FROM fact_post_aspect a
          JOIN fact_post p ON a.post_key = p.post_key
          JOIN dim_topic t ON a.topic_key = t.topic_key
          WHERE p.sentiment_overall = 'negative' GROUP BY t.topic_name""",
       SOCIAL, False)
expect("no FAN: aspect-level measure AVG(a.sentiment_score)",
       """SELECT t.topic_name, AVG(a.sentiment_score) FROM fact_post_aspect a
          JOIN dim_topic t ON a.topic_key = t.topic_key GROUP BY t.topic_name""",
       SOCIAL, False)

# ---------------- false-positive guard: all gold SQL of the P2 evaluation
gold = json.load(open("evaluation/qa_gold_crm_dw.json", encoding="utf-8"))
fired = [(g["id"], fan(g["gold_sql"], CRM)) for g in gold if g.get("gold_sql")]
fired = [(i, f) for i, f in fired if f]
ok = not fired
print(f"{'PASS' if ok else 'FAIL'}  gold SQL crm_dw: FAN-TRAP fires on {len(fired)}/"
      f"{sum(1 for g in gold if g.get('gold_sql'))}")
for i, f in fired:
    print("     ", i, f[0][:160])
passed += ok
failed += not ok

# 22/11 (Phase 7, H-S3): daily summary joined with the detailed fact -> say which table to use alone
expect("summary table + its detailed fact → 'use fact_post alone'",
       """SELECT b.brand_name, MONTH(p.date_key), SUM(s.negative_count) / SUM(s.post_count)
          FROM fact_sentiment_daily s JOIN dim_brand b ON s.brand_key = b.brand_key
          JOIN fact_post p ON p.brand_key = s.brand_key AND p.date_key = s.date_key
          GROUP BY b.brand_name, MONTH(p.date_key)""",
       SOCIAL, True, "pre-aggregated summary of fact_post")

print(f"\n{passed}/{passed + failed} passed")
raise SystemExit(1 if failed else 0)
