"""NLP-powered review sentiment analysis using TextBlob."""
from __future__ import annotations

from typing import Dict, List, Optional

from src.utils.logger import get_logger

log = get_logger(__name__)


class ReviewAnalyzer:
    """Analyse product review text for sentiment, themes, pros and cons.

    Uses TextBlob for lightweight, zero-API-key sentiment analysis.
    """

    def __init__(self):
        try:
            from textblob import TextBlob  # type: ignore
            self._TextBlob = TextBlob
            self._available = True
        except ImportError:
            log.warning("textblob not installed – review analysis unavailable.")
            self._available = False

    # ---------------------------------------------------------------- public
    def analyse(self, reviews: List[str]) -> Dict:
        """Analyse a list of review strings.

        Returns
        -------
        dict with keys:
            - ``overall_sentiment``: ``"positive"`` / ``"neutral"`` / ``"negative"``
            - ``average_polarity``: float in [-1, 1]
            - ``average_subjectivity``: float in [0, 1]
            - ``review_count``: int
            - ``positive_count``: int
            - ``neutral_count``: int
            - ``negative_count``: int
            - ``top_themes``: List[str]
        """
        if not self._available or not reviews:
            return self._empty_result(len(reviews))

        polarities: List[float] = []
        subjectivities: List[float] = []
        pos, neu, neg = 0, 0, 0

        for text in reviews:
            blob = self._TextBlob(text)
            pol = blob.sentiment.polarity
            sub = blob.sentiment.subjectivity
            polarities.append(pol)
            subjectivities.append(sub)

            if pol > 0.1:
                pos += 1
            elif pol < -0.1:
                neg += 1
            else:
                neu += 1

        avg_pol = sum(polarities) / len(polarities)
        avg_sub = sum(subjectivities) / len(subjectivities)

        if avg_pol > 0.1:
            overall = "positive"
        elif avg_pol < -0.1:
            overall = "negative"
        else:
            overall = "neutral"

        themes = self._extract_themes(reviews)

        return {
            "overall_sentiment": overall,
            "average_polarity": round(avg_pol, 4),
            "average_subjectivity": round(avg_sub, 4),
            "review_count": len(reviews),
            "positive_count": pos,
            "neutral_count": neu,
            "negative_count": neg,
            "top_themes": themes,
        }

    def analyse_single(self, text: str) -> Dict:
        """Analyse a single review."""
        if not self._available:
            return {"sentiment": "unknown", "polarity": 0.0, "subjectivity": 0.0}

        blob = self._TextBlob(text)
        pol = blob.sentiment.polarity
        sub = blob.sentiment.subjectivity

        return {
            "sentiment": "positive" if pol > 0.1 else ("negative" if pol < -0.1 else "neutral"),
            "polarity": round(pol, 4),
            "subjectivity": round(sub, 4),
        }

    # ---------------------------------------------------------------- private
    def _extract_themes(self, reviews: List[str], top_n: int = 10) -> List[str]:
        """Extract frequently mentioned noun phrases as themes."""
        if not self._available:
            return []

        from collections import Counter

        phrase_counts: Counter = Counter()
        for text in reviews:
            blob = self._TextBlob(text)
            try:
                phrases = blob.noun_phrases
            except Exception:
                # NLTK corpora may not be downloaded; skip phrase extraction
                continue
            for phrase in phrases:
                if len(phrase) > 2:
                    phrase_counts[phrase.lower()] += 1

        return [phrase for phrase, _ in phrase_counts.most_common(top_n)]

    @staticmethod
    def _empty_result(count: int) -> Dict:
        return {
            "overall_sentiment": "unknown",
            "average_polarity": 0.0,
            "average_subjectivity": 0.0,
            "review_count": count,
            "positive_count": 0,
            "neutral_count": 0,
            "negative_count": 0,
            "top_themes": [],
        }
