"""
ABSA Analyzer — Stage 2 of the sentiment pipeline.

Uses GPT-4o-mini with structured output to perform:
  1. Translation (Greek → English, preserving sentiment nuance)
  2. Aspect-Based Sentiment Analysis (ABSA)
  3. Final synthesis incorporating Krikri's irony/context analysis

NOTE: We originally planned to use InstructABSA (HuggingFace) for the
aspect extraction step, but PyABSA has critical incompatibilities with
Python 3.12 and the current transformers/Keras versions (no GPU on macOS
makes it even harder). GPT-4o-mini with structured prompting achieves
comparable results for our use case, especially when combined with
Krikri's Greek-native irony detection as additional context — which a
standalone InstructABSA call would not have.

Architecture (hybrid local + cloud):
  Krikri (local, free) handles what it does best: Greek irony/sarcasm.
  GPT-4o-mini handles what it does best: structured multilingual ABSA.
"""

from typing import List, Optional
from pydantic import BaseModel, Field
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from social.agents.krikri_analyzer import KrikriAnalysis


# Topics we track for hair product brands
# These map to dim_topic entries in social_db
TRACKED_TOPICS = [
    "pricing",        # τιμή, κόστος, ακριβό, φθηνό
    "quality",        # ποιότητα, αποτέλεσμα, αποτελεσματικό
    "packaging",      # συσκευασία, μπουκάλι, design
    "scent",          # μυρωδιά, άρωμα
    "ingredients",    # συστατικά, χημικά, φυσικά
    "availability",   # διαθεσιμότητα, να βρεθεί, αγορά
    "customer_service",# εξυπηρέτηση, επιστροφή
    "brand_image",    # brand, εικόνα, φήμη
]


class AspectSentiment(BaseModel):
    """Sentiment analysis for one specific aspect/topic."""
    topic: str = Field(description="The topic from the tracked list that this aspect relates to")
    aspect_term: str = Field(description="The exact term/phrase in the tweet that refers to this aspect (in original language)")
    opinion_term: str = Field(description="The opinion expression about this aspect (e.g. 'too expensive', 'amazing scent')")
    sentiment: str = Field(description="positive, negative, or neutral")
    sentiment_score: float = Field(description="Sentiment score: -1.0 (very negative) to +1.0 (very positive)")
    confidence: float = Field(description="Confidence in this aspect analysis, 0.0 to 1.0")


class PostAnalysis(BaseModel):
    """Complete analysis of one social media post."""
    # Translation
    english_translation: str = Field(description="Natural English translation of the original tweet")

    # Brand detection
    brand_mentioned: str = Field(
        description="The brand name mentioned (one of the brands to detect, or 'unknown')"
    )

    # Overall sentiment (incorporating irony from Krikri)
    overall_sentiment: str = Field(description="positive, negative, or neutral — the TRUE sentiment after considering irony")
    overall_score: float = Field(description="Overall sentiment score: -1.0 to +1.0")
    overall_confidence: float = Field(description="Confidence in overall sentiment, 0.0 to 1.0")

    # Aspect-level analysis
    aspects: List[AspectSentiment] = Field(
        description="List of aspect-sentiment pairs found in the tweet. Can be empty if no specific aspects detected.",
        default_factory=list
    )

    # Language detection
    detected_language: str = Field(default="el", description="ISO language code: 'el' for Greek, 'en' for English")

    # Final irony decision (verify mode: the analyser decides, Krikri only suggests)
    is_ironic: bool = Field(default=False, description="True only if the post is really ironic or sarcastic, i.e. "
                                                       "its literal words say the opposite of what the author means")


IRONY_MODE = "verify"          # "trust": Krikri's irony is an order (until 30/11); "verify": a hint the analyser checks


def analyze_aspects(
    tweet: str,
    krikri_analysis: KrikriAnalysis,
    brands: List[str],
    irony_mode: str = None,
) -> PostAnalysis:
    """
    Stage 2: Performs aspect-based sentiment analysis on a tweet,
    incorporating the irony/context analysis from Krikri (Stage 1).

    The Krikri analysis is passed explicitly as context so GPT-4o-mini
    knows BEFORE analyzing that a tweet may be ironic — preventing it
    from taking ironic statements at face value.

    Args:
        tweet: The raw tweet text (Greek or English)
        krikri_analysis: Output from Stage 1 (Krikri irony detection)
        brands: List of brand names to watch for

    Returns:
        PostAnalysis with overall sentiment + per-aspect breakdown
    """
    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
    structured_llm = llm.with_structured_output(PostAnalysis)

    # Build irony context string from Krikri output
    irony_mode = irony_mode or IRONY_MODE
    irony_context = ""
    if (krikri_analysis.is_ironic or krikri_analysis.is_sarcastic) and irony_mode == "verify":
        # A second model's opinion is evidence, not an order (the same principle as the deterministic checks of the
        # Q&A: one model never blindly trusts another). Krikri over-flags irony (evaluation on real comments, 30/11).
        irony_context = f"""
POSSIBLE IRONY (suggested by a Greek language model, confidence {krikri_analysis.confidence}):
- It thinks the post may be {'ironic' if krikri_analysis.is_ironic else 'sarcastic'}, true sentiment {krikri_analysis.true_sentiment}.
- Its reason: {krikri_analysis.irony_explanation}
Decide YOURSELF. Treat the post as ironic only if the literal words clearly say the opposite of what the author
means (e.g. praise for something bad, exaggerated delight about a failure). Affectionate, enthusiastic or polite
posts, emojis of love or laughter, wishes and questions are NOT irony. Set is_ironic accordingly."""
    elif krikri_analysis.is_ironic or krikri_analysis.is_sarcastic:
        irony_context = f"""
IMPORTANT IRONY ALERT (detected by Greek language model):
- This tweet IS {'ironic' if krikri_analysis.is_ironic else 'sarcastic'}.
- TRUE sentiment is: {krikri_analysis.true_sentiment.upper()} (not what the words literally say)
- Explanation: {krikri_analysis.irony_explanation}
- Confidence: {krikri_analysis.confidence}
You MUST use this irony information to determine the correct sentiment.
Do NOT take the literal words at face value."""
    else:
        irony_context = f"No irony detected (confidence: {krikri_analysis.confidence}). Analyze the tweet literally."

    if krikri_analysis.cultural_notes:
        irony_context += f"\nCultural context: {krikri_analysis.cultural_notes}"

    prompt = ChatPromptTemplate.from_messages([
        ("system", """You are an expert multilingual Aspect-Based Sentiment Analyzer 
        specializing in social media posts about consumer products.

        Your job: analyze a social media post (may be in Greek or English) and extract:
        1. A natural English translation
        2. Which brand is mentioned (from the provided list)
        3. Overall sentiment (considering any irony alert below)
        4. Per-aspect sentiment for any product attributes mentioned

        TRACKED TOPICS (use these exact strings in the 'topic' field):
        {topics}

        BRANDS TO DETECT: {brands}

        For aspect analysis, use the Triplet format:
        (aspect_term, opinion_term, sentiment) — the standard ASTE approach.
        Only extract aspects that are clearly present in the text.

        {neutral_rule}
        """),
        ("human", """Tweet: {tweet}

{irony_context}

Analyze this tweet and return the structured analysis.""")
    ])

    chain = prompt | structured_llm
    result: PostAnalysis = chain.invoke({
        "tweet": tweet,
        "irony_context": irony_context,
        "topics": ", ".join(TRACKED_TOPICS),
        "brands": ", ".join(brands),
        # SemEval ABSA guideline: no opinion -> neutral (only in verify mode, so "trust" reproduces the old system)
        "neutral_rule": ("Overall sentiment is NEUTRAL when the post expresses no opinion about a product or brand: "
                         "questions, requests (where to buy, how to use), greetings, thanks or giveaway entries."
                         if irony_mode == "verify" else ""),
    })
    if irony_mode != "verify":
        result.is_ironic = bool(krikri_analysis.is_ironic or krikri_analysis.is_sarcastic)

    return result