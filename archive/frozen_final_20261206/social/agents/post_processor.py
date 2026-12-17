"""
Post Processor — Stage 3 of the sentiment pipeline.

Takes the outputs of Stage 1 (Krikri) and Stage 2 (GPT-4o-mini ABSA)
and writes them to the social_db MySQL tables:
  - fact_post (one row per tweet)
  - fact_post_aspect (one row per aspect detected)

Also handles lookup of dimension keys (brand, topic, language, date, platform).
"""

from datetime import date, datetime
from typing import Optional
from sqlalchemy import text
import os
from sqlalchemy import create_engine
from social.agents.krikri_analyzer import KrikriAnalysis
from social.agents.absa_analyzer import PostAnalysis


def get_social_db_engine():
    """Separate engine for social_db — does not use the crm_dw connection."""
    user = os.getenv("DB_USER")
    password = os.getenv("DB_PASSWORD")
    host = os.getenv("DB_HOST", "127.0.0.1")
    port = os.getenv("DB_PORT", "3306")
    return create_engine(
        f"mysql+pymysql://{user}:{password}@{host}:{port}/social_db",
        pool_pre_ping=True
    )


def _get_or_none(conn, query: str, params: dict) -> Optional[int]:
    """Executes a lookup query and returns the first column of first row, or None."""
    result = conn.execute(text(query), params).fetchone()
    return result[0] if result else None


def save_post(
    tweet_text: str,
    posted_at: datetime,
    external_post_id: Optional[str],
    author_handle: Optional[str],
    author_followers: int,
    likes_count: int,
    retweets_count: int,
    krikri: KrikriAnalysis,
    analysis: PostAnalysis,
    llm_model: str = "gpt-4o-mini+krikri",
    is_mock: bool = True,
) -> Optional[int]:
    """
    Saves a fully-analyzed tweet to social_db.

    Returns the post_key of the inserted fact_post row, or None if failed.
    The is_mock flag distinguishes synthetic data (True) from real Twitter
    API data (False) — useful for filtering in queries and evaluation.
    """
    engine = get_social_db_engine()

    with engine.begin() as conn:
        # --- Dimension lookups ---

        # Brand
        brand_key = _get_or_none(conn,
            "SELECT brand_key FROM dim_brand WHERE LOWER(brand_name) LIKE LOWER(:name)",
            {"name": f"%{analysis.brand_mentioned}%"}
        )
        if not brand_key:
            print(f"  [post_processor] WARNING: brand '{analysis.brand_mentioned}' not found in dim_brand, skipping.")
            return None

        # Platform (Twitter/X)
        platform_key = _get_or_none(conn,
            "SELECT platform_key FROM dim_platform WHERE platform_code = 'twitter'",
            {}
        )

        # Language
        lang_code = analysis.detected_language or 'el'
        language_key = _get_or_none(conn,
            "SELECT language_key FROM dim_language WHERE language_code = :code",
            {"code": lang_code}
        )

        # Date
        post_date = posted_at.date() if posted_at else date.today()

        # Ensure date exists in dim_date
        existing_date = _get_or_none(conn,
            "SELECT date_key FROM dim_date WHERE date_key = :dk",
            {"dk": post_date}
        )
        if not existing_date:
            conn.execute(text("""
                INSERT IGNORE INTO dim_date (date_key, year, month, day_of_week, quarter, is_weekend)
                VALUES (:dk, :yr, :mo, :dow, :q, :we)
            """), {
                "dk": post_date,
                "yr": post_date.year,
                "mo": post_date.month,
                "dow": post_date.weekday(),
                "q": (post_date.month - 1) // 3 + 1,
                "we": 1 if post_date.weekday() >= 5 else 0
            })

        # --- Insert fact_post ---
        result = conn.execute(text("""
            INSERT INTO fact_post (
                brand_key, platform_key, date_key, language_key,
                external_post_id, author_handle, author_followers,
                post_text, post_url, posted_at,
                likes_count, retweets_count, replies_count, impressions_count,
                sentiment_overall, sentiment_score, confidence,
                processed_at, llm_model, is_mock
            ) VALUES (
                :brand_key, :platform_key, :date_key, :language_key,
                :ext_id, :author, :followers,
                :text, NULL, :posted_at,
                :likes, :retweets, 0, 0,
                :sentiment, :score, :confidence,
                NOW(), :model, :is_mock
            )
        """), {
            "brand_key": brand_key,
            "platform_key": platform_key or 1,
            "date_key": post_date,
            "language_key": language_key or 1,
            "ext_id": external_post_id,
            "author": author_handle,
            "followers": author_followers,
            "text": tweet_text,
            "posted_at": posted_at,
            "likes": likes_count,
            "retweets": retweets_count,
            "sentiment": analysis.overall_sentiment,
            "score": analysis.overall_score,
            "confidence": analysis.overall_confidence,
            "model": llm_model,
            "is_mock": 1 if is_mock else 0,
        })

        post_key = result.lastrowid

        # --- Insert fact_post_aspect (one row per aspect) ---
        for aspect in analysis.aspects:
            # Find topic key
            topic_key = _get_or_none(conn,
                "SELECT topic_key FROM dim_topic WHERE topic_code = :code",
                {"code": aspect.topic}
            )
            if not topic_key:
                continue  # skip unknown topics

            conn.execute(text("""
                INSERT INTO fact_post_aspect (
                    post_key, topic_key, brand_key, date_key,
                    sentiment, sentiment_score, confidence,
                    evidence_text, aspect_term, opinion_term
                ) VALUES (
                    :post_key, :topic_key, :brand_key, :date_key,
                    :sentiment, :score, :confidence,
                    :evidence, :aspect_term, :opinion_term
                )
            """), {
                "post_key": post_key,
                "topic_key": topic_key,
                "brand_key": brand_key,
                "date_key": post_date,
                "sentiment": aspect.sentiment,
                "score": aspect.sentiment_score,
                "confidence": aspect.confidence,
                "evidence": f"{aspect.aspect_term} → {aspect.opinion_term}",
                "aspect_term": aspect.aspect_term,
                "opinion_term": aspect.opinion_term,
            })

        print(f"  [post_processor] Saved post_key={post_key} | brand={analysis.brand_mentioned} | "
              f"sentiment={analysis.overall_sentiment} | aspects={len(analysis.aspects)}")
        return post_key