"""
Sentiment Pipeline Orchestrator — Project 4.

Coordinates the three-stage hybrid sentiment analysis pipeline:
  Stage 1: Krikri (local Ollama) — Greek irony/sarcasm detection
  Stage 2: GPT-4o-mini — Translation + Aspect-Based Sentiment Analysis
  Stage 3: Post Processor — Save to social_db MySQL

This is the single entry point for analyzing a tweet. Both the mock
data generator and (later) the live Twitter API ingestion call this.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional, List
from social.agents.krikri_analyzer import analyze_with_krikri
from social.agents.absa_analyzer import analyze_aspects, TRACKED_TOPICS
from social.agents.post_processor import save_post


# BRANDS = ["Company 1", "Company 2", "Company 3", "Company 4", "Company 5"]
BRANDS = ["Company 2", "Company 3", "Company 4", "Company 5"]

@dataclass
class PipelineResult:
    """Result of running one tweet through the full pipeline."""
    tweet_text: str
    brand: str
    overall_sentiment: str
    overall_score: float
    is_ironic: bool
    aspects_count: int
    post_key: Optional[int]
    success: bool
    error: Optional[str] = None


def analyze_tweet(
    tweet_text: str,
    posted_at: Optional[datetime] = None,
    external_post_id: Optional[str] = None,
    author_handle: Optional[str] = None,
    author_followers: int = 0,
    likes_count: int = 0,
    retweets_count: int = 0,
    is_mock: bool = True,
    verbose: bool = True,
) -> PipelineResult:
    """
    Runs one tweet through all three pipeline stages and saves
    the result to social_db.

    Args:
        tweet_text: Raw tweet content (Greek or English)
        posted_at: When the tweet was posted (defaults to now)
        external_post_id: Twitter tweet ID (None for mock data)
        author_handle: Twitter @handle
        author_followers: Follower count at time of posting
        likes_count: Number of likes
        retweets_count: Number of retweets
        is_mock: True for synthetic data, False for real Twitter data
        verbose: Print progress to console

    Returns:
        PipelineResult with outcome of the analysis
    """
    if posted_at is None:
        posted_at = datetime.now()

    try:
        # Stage 1: Krikri irony detection
        if verbose:
            print(f"  [pipeline] Stage 1 — Krikri analysis...")
        krikri = analyze_with_krikri(tweet_text)
        if verbose and krikri.is_ironic:
            print(f"  [pipeline] ⚠️  Irony detected! True sentiment: {krikri.true_sentiment}")

        # Stage 2: GPT-4o-mini ABSA
        if verbose:
            print(f"  [pipeline] Stage 2 — Aspect extraction (GPT-4o-mini)...")
        analysis = analyze_aspects(tweet_text, krikri, BRANDS)
        if verbose:
            print(f"  [pipeline] Brand: {analysis.brand_mentioned} | "
                  f"Sentiment: {analysis.overall_sentiment} ({analysis.overall_score:+.2f}) | "
                  f"Aspects: {len(analysis.aspects)}")

        # Stage 3: Save to MySQL
        if verbose:
            print(f"  [pipeline] Stage 3 — Saving to social_db...")
        post_key = save_post(
            tweet_text=tweet_text,
            posted_at=posted_at,
            external_post_id=external_post_id,
            author_handle=author_handle,
            author_followers=author_followers,
            likes_count=likes_count,
            retweets_count=retweets_count,
            krikri=krikri,
            analysis=analysis,
            is_mock=is_mock,
        )

        return PipelineResult(
            tweet_text=tweet_text,
            brand=analysis.brand_mentioned,
            overall_sentiment=analysis.overall_sentiment,
            overall_score=analysis.overall_score,
            is_ironic=krikri.is_ironic,
            aspects_count=len(analysis.aspects),
            post_key=post_key,
            success=post_key is not None,
        )

    except Exception as e:
        if verbose:
            print(f"  [pipeline] ERROR: {e}")
        return PipelineResult(
            tweet_text=tweet_text,
            brand="unknown",
            overall_sentiment="neutral",
            overall_score=0.0,
            is_ironic=False,
            aspects_count=0,
            post_key=None,
            success=False,
            error=str(e),
        )