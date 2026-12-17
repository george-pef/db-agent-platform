"""
Human-in-the-loop curation of the social_db documentation (Project 1 output).

Plays the role of the human_feedback step: corrects descriptions that were
wrong or incomplete in the automatically generated JSON, based on profiling
the real data (22/10/2026). Keeps the exact JSON format of Project 1, so the
Q&A loader (qa/indexing/doc_loader.py) reads it unchanged.

What it does:
  - sample_values: filled from the live DB (top distinct values) for every
    non-key, non-free-text column (the generated doc had them mostly empty).
  - business_description / inferred_business_name: corrected per column
    (grain of each fact table, scales, formulas, columns that are always
    NULL/0 and must not be used). The Q&A loader reads ONLY column fields,
    not table_description, so table-level facts are repeated in the columns.
  - relationships: removes fact_sentiment_daily.topic_key -> dim_topic
    (declared FK, but topic_key is NULL in all 380 rows → joins return nothing).

Usage (from project root):
  PYTHONPATH=. python3proj evaluation/curate_social_db_doc.py --out <path>
  (default --out: generated_docs/social_db_documentation.json; the original is
   copied once to generated_docs/archive/social_db_documentation_orig.json)
"""

import argparse
import json
import os
import shutil

from dotenv import dotenv_values
from sqlalchemy import create_engine, text

SRC = "generated_docs/social_db_documentation.json"
ARCHIVE = "generated_docs/archive/social_db_documentation_orig.json"

# Columns that get no sample values (keys, free text, technical ids).
NO_SAMPLES = {
    "brand_key", "platform_key", "topic_key", "language_key", "post_key", "aspect_key",
    "summary_key", "external_post_id", "post_url", "processed_at", "created_at",
}
FREE_TEXT = {"post_text", "evidence_text", "aspect_term", "opinion_term", "author_handle"}

UNUSED = " Currently {what} for ALL rows (not collected) — do NOT use in analysis."

TABLES = {
    "dim_brand": "Monitored hair-care brands: the client's own brand (Company 1) and its competitors (Company 3, Company 2, Company 4, Company 5). One row per brand.",
    "dim_platform": "Social networks the posts were collected from. Currently only Twitter/X.",
    "dim_topic": "Business aspect categories that opinions in posts are about (Pricing, Quality, Scent, ...). Used only through fact_post_aspect.",
    "dim_date": "Calendar dimension, one row per day from 2026-06-07 to 2026-10-11.",
    "dim_language": "Languages of posts (Greek, English). All current posts are Greek.",
    "fact_post": "One row per social media post about a brand, with its overall sentiment (ABSA model) and engagement counts. 753 posts. NOTE: synthetic (AI-generated mock) data.",
    "fact_post_aspect": "One row per aspect mention extracted from a post by aspect-based sentiment analysis (a post can have 0..n aspects). 950 rows from 739 posts. The only table that links sentiment to topics.",
    "fact_sentiment_daily": "Pre-aggregated daily summary of fact_post: one row per brand per day with at least one post (380 rows). NOT broken down by topic (topic_key always NULL).",
}

# column -> (business_name or None to keep, description). Keyed by (table, column).
COLS = {
    # ---------------- dim_brand
    ("dim_brand", "brand_key"): (None, "Surrogate key of the brand (PK). Join key from fact_post, fact_post_aspect and fact_sentiment_daily. Not a metric — group and display by brand_name."),
    ("dim_brand", "brand_name"): (None, "Name of the monitored brand: Company 1, Company 3, Company 2, Company 4, Company 5. Use this (not brand_key) to group, filter and label brands."),
    ("dim_brand", "brand_handle"): ("Brand Social Handle", "Official Twitter/X handle of the brand, e.g. @company3."),
    ("dim_brand", "brand_type"): ("Brand Role (Own / Competitor)", "Role of the brand from the client's perspective: 'own' = the client's brand (Company 1), 'competitor' = competing brand. Use for own-vs-competitors comparisons. ('neutral' exists in the type but is not used.)"),
    ("dim_brand", "country"): ("Brand Country of Origin", "Country of origin of the brand company (France, USA, UK). NOT the country of the post authors."),
    ("dim_brand", "created_at"): ("Record Created At", "Technical timestamp when the brand record was inserted. Not a business date."),
    ("dim_brand", "industry"): (None, "Industry of the brand. All brands are 'Hair Care' (no variation)."),
    ("dim_brand", "is_active"): ("Is Monitored", "1 = brand is currently monitored. All brands are 1."),
    # ---------------- dim_platform
    ("dim_platform", "platform_key"): (None, "Surrogate key of the platform (PK), referenced by fact_post.platform_key."),
    ("dim_platform", "platform_name"): (None, "Social network where the posts were collected. Currently only 'Twitter/X', so platform comparisons are not possible."),
    ("dim_platform", "platform_code"): (None, "Machine code of the platform ('twitter')."),
    ("dim_platform", "base_url"): (None, "Base URL of the platform."),
    ("dim_platform", "is_active"): (None, "1 = platform currently collected. All platforms are 1."),
    # ---------------- dim_topic
    ("dim_topic", "topic_key"): (None, "Surrogate key of the topic (PK), referenced by fact_post_aspect.topic_key. (fact_sentiment_daily.topic_key is always NULL.)"),
    ("dim_topic", "topic_name"): (None, "Business aspect the opinion is about: Pricing, Quality, Packaging, Scent, Ingredients, Availability, Customer Service, Brand Image. Topic-level sentiment must be computed from fact_post_aspect joined to dim_topic."),
    ("dim_topic", "topic_category"): (None, "Group of topics: 'product' (Pricing, Quality, Packaging, Scent, Ingredients), 'service' (Availability, Customer Service), 'brand' (Brand Image)."),
    ("dim_topic", "topic_code"): (None, "Machine code of the topic, e.g. 'customer_service'."),
    ("dim_topic", "description"): ("Topic Description (empty)", "Free-text description of the topic." + UNUSED.format(what="NULL")),
    ("dim_topic", "is_active"): (None, "1 = topic currently tracked. All topics are 1."),
    # ---------------- dim_date
    ("dim_date", "date_key"): ("Calendar Date", "Calendar date (DATE, PK) referenced by date_key in all fact tables. Range 2026-06-07 to 2026-10-11. For monthly trends group by DATE_FORMAT(date_key, '%Y-%m') (or year+month); for weekly use YEARWEEK(date_key)."),
    ("dim_date", "day_name"): ("Day Name (empty)", "Name of the weekday." + UNUSED.format(what="NULL") + " Use DAYNAME(date_key) instead."),
    ("dim_date", "day_of_week"): (None, "Day of the week as a number: 0 = Monday, 1 = Tuesday, ..., 5 = Saturday, 6 = Sunday."),
    ("dim_date", "is_weekend"): (None, "1 = Saturday or Sunday, 0 = weekday."),
    ("dim_date", "month"): ("Month Number", "Month number 1-12. Data covers June (6) to October (10) 2026; June and October are partial months."),
    ("dim_date", "month_name"): ("Month Name (empty)", "Name of the month." + UNUSED.format(what="NULL") + " Use MONTHNAME(date_key) or the month number."),
    ("dim_date", "quarter"): (None, "Calendar quarter 1-4 (data: Q2 partial, Q3, Q4 partial)."),
    ("dim_date", "week"): ("Week Number (empty)", "Week number of the year." + UNUSED.format(what="NULL") + " Use WEEK(date_key) instead."),
    ("dim_date", "year"): (None, "Calendar year. All data is in 2026."),
    # ---------------- dim_language
    ("dim_language", "language_key"): (None, "Surrogate key of the language (PK): 1 = Greek, 2 = English. All current posts have language_key = 1 (Greek)."),
    ("dim_language", "language_name"): (None, "Language name: Greek or English. All current posts are Greek, so language comparisons are not meaningful."),
    ("dim_language", "language_code"): (None, "ISO code of the language ('el', 'en')."),
    # ---------------- fact_post
    ("fact_post", "post_key"): ("Post ID", "Primary key — one row per social media post (753 posts). COUNT(*) on fact_post = number of posts (mentions / volume)."),
    ("fact_post", "brand_key"): (None, "Brand the post is about (FK to dim_brand). Join to dim_brand to get brand_name."),
    ("fact_post", "platform_key"): (None, "Platform of the post (FK to dim_platform). All posts are Twitter/X."),
    ("fact_post", "date_key"): ("Post Date", "Date the post was published (FK to dim_date; equals DATE(posted_at)). Use for daily/monthly trends."),
    ("fact_post", "language_key"): (None, "Language of the post (FK to dim_language). All posts are Greek (1)."),
    ("fact_post", "post_text"): (None, "Full text of the post, mostly in Greek. Free text — not for grouping."),
    ("fact_post", "author_handle"): (None, "Pseudonymous handle of the post author (e.g. @user_2707). Almost unique per post."),
    ("fact_post", "author_followers"): (None, "Number of followers of the author (17-4,989). Measure of author influence and the best available proxy for potential reach: SUM = potential audience, AVG = typical author size."),
    ("fact_post", "likes_count"): ("Likes", "Number of likes the post received (0-200). Engagement measure: SUM = total likes, AVG = likes per post."),
    ("fact_post", "retweets_count"): ("Retweets / Reposts", "Number of reposts of the post (0-50). Engagement measure: SUM or AVG."),
    ("fact_post", "replies_count"): ("Replies (not collected)", "Number of replies to the post." + UNUSED.format(what="0")),
    ("fact_post", "impressions_count"): ("Impressions (not collected)", "Number of impressions of the post." + UNUSED.format(what="0")),
    ("fact_post", "reach_score"): ("Reach Score (not computed)", "Reach score of the post." + UNUSED.format(what="NULL") + " Use author_followers as a reach proxy."),
    ("fact_post", "sentiment_overall"): ("Overall Sentiment Label", "Overall sentiment label of the post from the ABSA model: 'positive', 'negative' or 'neutral'. COUNT posts per label for sentiment distribution / share of positive or negative posts."),
    ("fact_post", "sentiment_score"): ("Overall Sentiment Score", "Overall sentiment score of the post on a -1 to +1 scale (-1 very negative, 0 neutral, +1 very positive; observed -0.9 to 1.0). Main sentiment measure: AVG(sentiment_score) per brand / period. Consistent with sentiment_overall (positive 0.5..1.0, negative -0.9..-0.2, neutral 0)."),
    ("fact_post", "confidence"): ("Sentiment Model Confidence", "Confidence of the sentiment model for this post, 0-1 (observed 0.3-1.0). Data-quality indicator, not a business metric."),
    ("fact_post", "external_post_id"): ("External Post ID (empty)", "Id of the post on the source platform." + UNUSED.format(what="NULL")),
    ("fact_post", "post_url"): ("Post URL (empty)", "Link to the original post." + UNUSED.format(what="NULL")),
    ("fact_post", "posted_at"): ("Posted At (timestamp)", "Exact timestamp the post was published; its date equals date_key. Use HOUR(posted_at) for time-of-day analysis."),
    ("fact_post", "processed_at"): ("Processed At", "Technical timestamp when the sentiment model processed the post. Not a business date."),
    ("fact_post", "llm_model"): ("Sentiment Model", "Model pipeline that produced the sentiment ('gpt-4o-mini+krikri'). Technical."),
    ("fact_post", "is_mock"): ("Is Synthetic Post", "1 = synthetic (AI-generated) post. Currently ALL posts are synthetic mock data. Technical flag — do not filter or group by it."),
    # ---------------- fact_post_aspect
    ("fact_post_aspect", "aspect_key"): ("Aspect Mention ID", "Primary key — one row per aspect mention extracted from a post by aspect-based sentiment analysis (950 rows from 739 posts; a post can have several). COUNT(*) = number of aspect mentions, NOT number of posts (use COUNT(DISTINCT post_key) for posts)."),
    ("fact_post_aspect", "post_key"): (None, "Post the aspect was extracted from (FK to fact_post)."),
    ("fact_post_aspect", "brand_key"): (None, "Brand of the post (FK to dim_brand)."),
    ("fact_post_aspect", "date_key"): ("Post Date", "Date of the post (FK to dim_date)."),
    ("fact_post_aspect", "topic_key"): (None, "Topic of this aspect mention (FK to dim_topic). This is the ONLY link between sentiment and topics: for sentiment per topic join fact_post_aspect to dim_topic."),
    ("fact_post_aspect", "aspect_term"): (None, "Word or phrase in the post that the opinion targets (e.g. 'κρέμα', 'τιμές'), mostly Greek free text."),
    ("fact_post_aspect", "opinion_term"): (None, "Opinion word expressed about the aspect (e.g. 'τέλεια'), free text."),
    ("fact_post_aspect", "evidence_text"): (None, "Snippet from the post supporting the sentiment, with an English gloss (e.g. 'μυρίζει τέλεια → perfect')."),
    ("fact_post_aspect", "sentiment"): ("Aspect Sentiment Label", "Sentiment of this aspect mention: 'positive', 'negative' or 'neutral'. COUNT per label for topic-level sentiment distribution."),
    ("fact_post_aspect", "sentiment_score"): ("Aspect Sentiment Score", "Aspect-level sentiment score on a -1 to +1 scale (observed -0.9 to 1.0). AVG(sentiment_score) per topic / brand = topic sentiment."),
    ("fact_post_aspect", "confidence"): ("Aspect Model Confidence", "Confidence of the model for this aspect, 0-1. Data-quality indicator, not a business metric."),
    # ---------------- fact_sentiment_daily
    ("fact_sentiment_daily", "summary_key"): ("Daily Summary ID", "Primary key — one row per brand per day with at least one post (380 rows). Pre-aggregated from fact_post. When aggregating over several days, weight by post_count (do not average percentages or averages directly)."),
    ("fact_sentiment_daily", "brand_key"): (None, "Brand of the daily summary (FK to dim_brand)."),
    ("fact_sentiment_daily", "date_key"): ("Summary Date", "Day of the summary (FK to dim_date)."),
    ("fact_sentiment_daily", "topic_key"): ("Topic Key (unused)", "Topic of the summary." + UNUSED.format(what="NULL") + " The daily summary is NOT broken down by topic; never join it to dim_topic. For topics use fact_post_aspect."),
    ("fact_sentiment_daily", "post_count"): ("Posts (daily)", "Number of posts of the brand on that day (1-6). SUM(post_count) = number of posts in a period."),
    ("fact_sentiment_daily", "positive_count"): ("Positive Posts (daily)", "Number of positive posts of the brand on that day. SUM for a period."),
    ("fact_sentiment_daily", "negative_count"): ("Negative Posts (daily)", "Number of negative posts of the brand on that day. SUM for a period."),
    ("fact_sentiment_daily", "neutral_count"): ("Neutral Posts (daily)", "Number of neutral posts of the brand on that day. SUM for a period."),
    ("fact_sentiment_daily", "positive_pct"): ("Positive Share % (daily)", "Percentage (0-100, not 0-1) of the brand's posts that day that were positive. Over a period do NOT average it: recompute 100 * SUM(positive_count) / SUM(post_count)."),
    ("fact_sentiment_daily", "negative_pct"): ("Negative Share % (daily)", "Percentage (0-100) of the brand's posts that day that were negative. Over a period recompute 100 * SUM(negative_count) / SUM(post_count)."),
    ("fact_sentiment_daily", "neutral_pct"): ("Neutral Share % (daily)", "Percentage (0-100) of the brand's posts that day that were neutral. Over a period recompute 100 * SUM(neutral_count) / SUM(post_count)."),
    ("fact_sentiment_daily", "net_sentiment"): ("Net Sentiment % (daily)", "Net sentiment of the brand-day = positive_pct - negative_pct, range -100 to +100. Over a period recompute 100 * (SUM(positive_count) - SUM(negative_count)) / SUM(post_count)."),
    ("fact_sentiment_daily", "avg_sentiment_score"): ("Average Sentiment Score (daily)", "Average sentiment_score (-1 to +1) of the brand's posts that day. Over a period use SUM(avg_sentiment_score * post_count) / SUM(post_count), or AVG(fact_post.sentiment_score)."),
    ("fact_sentiment_daily", "avg_confidence"): ("Average Model Confidence (daily)", "Average sentiment-model confidence (0-1) of the brand's posts that day. Data-quality indicator."),
    ("fact_sentiment_daily", "total_reach"): ("Total Reach (not collected)", "Total reach of the brand's posts that day." + UNUSED.format(what="0")),
}

OVERALL = (
    "Star schema for social media brand-sentiment monitoring of hair-care brands on Twitter/X "
    "(own brand Company 1 vs competitors Company 3, Company 2, Company 4, Company 5), 2026-06-07 to 2026-10-11. "
    "Facts: fact_post (one row per post, overall sentiment + engagement), fact_post_aspect (one row per "
    "aspect mention, the only link to topics), fact_sentiment_daily (pre-aggregated per brand per day, no topic). "
    "Sentiment scores are on a -1..+1 scale; percentage columns are 0..100. All posts are synthetic (mock) Greek posts. "
    "replies_count, impressions_count, reach_score, total_reach are not collected (0/NULL)."
)

DROP_RELATIONSHIPS = {("fact_sentiment_daily", "topic_key", "dim_topic")}


def _samples(conn, table, col, data_type):
    if col in NO_SAMPLES:
        return []
    limit = 2 if col in FREE_TEXT else 5
    rows = conn.execute(text(
        f"SELECT `{col}`, COUNT(*) n FROM `{table}` WHERE `{col}` IS NOT NULL "
        f"GROUP BY `{col}` ORDER BY n DESC LIMIT {limit}"
    )).fetchall()
    out = []
    for v, _ in rows:
        s = str(v)
        out.append(s[:80] if col in FREE_TEXT else s)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=SRC)
    args = ap.parse_args()

    if not os.path.exists(ARCHIVE):
        os.makedirs(os.path.dirname(ARCHIVE), exist_ok=True)
        shutil.copy(SRC, ARCHIVE)
        print(f"Original archived → {ARCHIVE}")
    doc = json.load(open(ARCHIVE, encoding="utf-8"))  # always curate from the original

    env = dotenv_values(".env")
    engine = create_engine(
        f"mysql+pymysql://{env['DB_USER']}:{env['DB_PASSWORD']}"
        f"@{env.get('DB_HOST', '127.0.0.1')}:{env.get('DB_PORT', '3306')}/social_db"
    )

    missing = set(COLS)
    with engine.connect() as conn:
        for t in doc["tables"]:
            tn = t["table_name"]
            if tn in TABLES:
                t["table_description"] = TABLES[tn]
            for c in t["columns"]:
                key = (tn, c["column_name"])
                if key in COLS:
                    name, desc = COLS[key]
                    if name:
                        c["inferred_business_name"] = name
                    c["business_description"] = desc
                    missing.discard(key)
                c["sample_values"] = _samples(conn, tn, c["column_name"], c["data_type"])
                c["needs_human_feedback"] = False
                c["feedback_question"] = None

    if missing:
        print(f"WARNING: curated columns not found in doc: {sorted(missing)}")

    before = len(doc["relationships"])
    doc["relationships"] = [
        r for r in doc["relationships"]
        if (r["source_table"], r["source_column"], r["target_table"]) not in DROP_RELATIONSHIPS
    ]
    doc["overall_summary"] = OVERALL
    doc["requires_human_feedback"] = False
    doc["curation"] = {
        "date": "2026-10-22",
        "method": "human-in-the-loop curation from data profiling (evaluation/curate_social_db_doc.py)",
        "columns_curated": len(COLS) - len(missing),
        "relationships_removed": before - len(doc["relationships"]),
    }

    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2)
    n_cols = sum(len(t["columns"]) for t in doc["tables"])
    print(f"Written → {args.out}: {len(doc['tables'])} tables, {n_cols} columns, "
          f"{len(COLS) - len(missing)} curated, relationships {before} → {len(doc['relationships'])}")


if __name__ == "__main__":
    main()
