"""
Krikri Analyzer — Stage 1 of the sentiment pipeline.

Uses the Krikri-8B Greek LLM (running locally via Ollama) to analyze
Greek tweets for irony, sarcasm, and cultural context BEFORE the
aspect extraction step. This is critical because:
  - Greek irony often inverts the literal sentiment ("πολύ ωραία τιμή 🙄")
  - Greek slang and idioms are misread by multilingual models
  - Emoji usage patterns differ in Greek social media context

Output feeds into the GPT-4o-mini synthesis step as extra context,
ensuring the final sentiment reflects the TRUE meaning of the tweet,
not just the literal words.
"""

import json
import ollama
from dataclasses import dataclass
from pydantic import BaseModel, Field
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate


@dataclass
class KrikriAnalysis:
    """Output of the Krikri irony/context analysis."""
    is_ironic: bool
    is_sarcastic: bool
    true_sentiment: str        # "positive", "negative", "neutral"
    confidence: float          # 0.0 - 1.0
    irony_explanation: str     # why it's ironic (if applicable)
    cultural_notes: str        # any Greek-specific context


class KrikriOutput(BaseModel):
    """Structured output from Krikri — parsed from its response."""
    is_ironic: bool = Field(description="True if the tweet uses irony")
    is_sarcastic: bool = Field(description="True if the tweet uses sarcasm")
    true_sentiment: str = Field(description="The TRUE sentiment after considering irony: positive, negative, or neutral")
    confidence: float = Field(description="Confidence in the analysis, 0.0 to 1.0")
    irony_explanation: str = Field(default="", description="Brief explanation if ironic/sarcastic")
    cultural_notes: str = Field(default="", description="Any Greek-specific cultural context relevant to interpretation")


_KRIKRI_PROMPT = """Αναλύσε το παρακάτω tweet στα ελληνικά και απάντησε ΜΟΝΟ με JSON.

Tweet: "{tweet}"

Απάντησε με αυτό ακριβώς το JSON format (χωρίς markdown, χωρίς εξηγήσεις):
{{
  "is_ironic": true/false,
  "is_sarcastic": true/false,
  "true_sentiment": "positive" ή "negative" ή "neutral",
  "confidence": 0.0-1.0,
  "irony_explanation": "εξήγηση αν υπάρχει ειρωνεία, αλλιώς κενό string",
  "cultural_notes": "ελληνικό πολιτισμικό context αν υπάρχει, αλλιώς κενό string"
}}

Σημαντικό: Πρόσεξε ειρωνικές εκφράσεις όπως "πολύ ωραία", "φανταστικά", "μπράβο τους", 
καθώς και emojis όπως 🙄 😤 🤦 που συχνά δηλώνουν αρνητικό συναίσθημα στα ελληνικά."""


def analyze_with_krikri(tweet: str) -> KrikriAnalysis:
    """
    Sends a Greek tweet to the local Krikri model via Ollama for
    irony/sarcasm detection and cultural context analysis.

    Returns a KrikriAnalysis with the TRUE sentiment (accounting for
    irony) and any relevant cultural notes that should be passed to
    the downstream GPT-4o-mini synthesis step.
    """
    try:
        prompt = _KRIKRI_PROMPT.format(tweet=tweet)

        response = ollama.chat(
            model='krikri',
            messages=[{'role': 'user', 'content': prompt}],
            options={'temperature': 0.0, 'num_predict': 300}
        )

        raw = response['message']['content'].strip()

        # Strip markdown fences if present
        if raw.startswith('```'):
            lines = raw.split('\n')
            raw = '\n'.join(lines[1:-1] if lines[-1].strip() == '```' else lines[1:])

        data = json.loads(raw)

        return KrikriAnalysis(
            is_ironic=bool(data.get('is_ironic', False)),
            is_sarcastic=bool(data.get('is_sarcastic', False)),
            true_sentiment=data.get('true_sentiment', 'neutral'),
            confidence=float(data.get('confidence', 0.5)),
            irony_explanation=data.get('irony_explanation', ''),
            cultural_notes=data.get('cultural_notes', ''),
        )

    except Exception as e:
        print(f"  [krikri] WARNING: analysis failed ({e}), using neutral fallback.")
        return KrikriAnalysis(
            is_ironic=False,
            is_sarcastic=False,
            true_sentiment='neutral',
            confidence=0.3,
            irony_explanation='',
            cultural_notes=f'Analysis failed: {str(e)[:50]}'
        )