"""
Search Intent Classifier
========================
Classifies SEO keywords into 4 intent categories:

  I  — Informational   : "how to", "what is", "guide", "tutorial"
  N  — Navigational    : brand names, "login", "official"
  C  — Commercial      : "best", "top 10", "vs", "review", "comparison"
  T  — Transactional   : "buy", "price", "cost", "hire", "near me", "book"

Pipeline (3 stages):
  Stage 1: Rule-based heuristics         (zero compute, instant)
  Stage 2: TF-IDF + Logistic Regression  (< 1 second)
  Stage 3: Fine-tuned transformer        (requires GPU or patience — optional)

This module implements Stage 1 + Stage 2 and exposes a unified predict() API.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List, Optional, Tuple

import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

INTENT_LABELS = {
    0: "Informational",
    1: "Navigational",
    2: "Commercial",
    3: "Transactional",
}
INTENT_LABEL_TO_ID = {v: k for k, v in INTENT_LABELS.items()}

# Rule-based keyword lists (Stage 1)
INFORMATIONAL_SIGNALS = [
    r"\bhow\s+to\b", r"\bwhat\s+is\b", r"\bwhat\s+are\b", r"\bwhy\s+is\b",
    r"\bwhen\s+is\b", r"\bwhere\s+is\b", r"\bwho\s+is\b", r"\bwhich\b",
    r"\bguide\b", r"\btutorial\b", r"\blearn\b", r"\bexplain\b",
    r"\bdefinition\b", r"\bmeaning\b", r"\bexample\b", r"\btips\b",
    r"\badvice\b", r"\bideas\b", r"\bbenefits\b", r"\bdifference\b",
]

NAVIGATIONAL_SIGNALS = [
    r"\blogin\b", r"\bsign\s+in\b", r"\bofficial\s+site\b", r"\bwebsite\b",
    r"\bhomepage\b", r"\bportal\b", r"\baccount\b", r"\bdashboard\b",
    r"\bapp\b", r"\bdownload\b",
]

COMMERCIAL_SIGNALS = [
    r"\bbest\b", r"\btop\s+\d+\b", r"\btop\b", r"\breview\b", r"\breviews\b",
    r"\bvs\b", r"\bversus\b", r"\bcompare\b", r"\bcomparison\b",
    r"\balternative\b", r"\brated\b", r"\branked\b", r"\brecommended\b",
    r"\bpros\s+and\s+cons\b", r"\bworth\s+it\b",
]

TRANSACTIONAL_SIGNALS = [
    r"\bbuy\b", r"\bpurchase\b", r"\border\b", r"\bshop\b", r"\bget\b",
    r"\bprice\b", r"\bcost\b", r"\bcheap\b", r"\bdiscount\b", r"\bdeal\b",
    r"\baffordable\b", r"\bhire\b", r"\bbook\b", r"\bschedule\b",
    r"\bnear\s+me\b", r"\bservice\b", r"\bquote\b", r"\bplan\b",
    r"\bsubscribe\b", r"\bfree\s+trial\b",
]


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------

@dataclass
class IntentPrediction:
    keyword: str
    intent: str
    confidence: float
    stage: str          # "rules" or "ml"
    probabilities: dict  # {label: probability}


# ---------------------------------------------------------------------------
# Stage 1 — Rule-based classifier
# ---------------------------------------------------------------------------

def _match_signals(text: str, patterns: List[str]) -> int:
    """Count how many signal patterns match in `text`."""
    t = text.lower()
    return sum(1 for p in patterns if re.search(p, t))


def classify_intent_rules(keyword: str) -> Tuple[str, float]:
    """
    Stage 1: Fast rule-based intent classifier.

    Returns:
        (intent_label, confidence)  — confidence is 0.9 if unambiguous, 0.6 if tied
    """
    text = keyword.strip().lower()
    scores = {
        "Informational": _match_signals(text, INFORMATIONAL_SIGNALS),
        "Navigational":  _match_signals(text, NAVIGATIONAL_SIGNALS),
        "Commercial":    _match_signals(text, COMMERCIAL_SIGNALS),
        "Transactional": _match_signals(text, TRANSACTIONAL_SIGNALS),
    }
    max_score = max(scores.values())
    if max_score == 0:
        return "Informational", 0.5   # default fallback
    top = [k for k, v in scores.items() if v == max_score]
    if len(top) == 1:
        return top[0], 0.90
    return top[0], 0.60   # tie


# ---------------------------------------------------------------------------
# Stage 2 — ML classifier (TF-IDF + Logistic Regression)
# ---------------------------------------------------------------------------

class IntentClassifier:
    """
    TF-IDF + Logistic Regression search intent classifier.

    Parameters trained:
      - TfidfVectorizer: unigrams + bigrams, up to 10,000 features
      - LogisticRegression: C=1.0, max_iter=1000, solver='lbfgs', multi_class='multinomial'

    Training data: synthetic + pattern-augmented keywords (see ml/data/intent_dataset.py)
    """

    def __init__(self):
        from sklearn.pipeline import Pipeline
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.linear_model import LogisticRegression

        self.pipeline = Pipeline([
            ("tfidf", TfidfVectorizer(
                ngram_range=(1, 2),
                max_features=10_000,
                min_df=1,
                strip_accents="unicode",
                analyzer="word",
                token_pattern=r"\b[a-zA-Z][a-zA-Z0-9\s]{1,}\b",
                sublinear_tf=True,
            )),
            ("clf", LogisticRegression(
                C=1.0,
                max_iter=1000,
                solver="lbfgs",
                # multi_class removed in scikit-learn 1.5 — lbfgs handles
                # multiclass natively via softmax (was multinomial by default)
                class_weight="balanced",
                random_state=42,
            )),
        ])
        self.is_trained = False
        self.classes_ = list(INTENT_LABELS.values())

    def count_parameters(self) -> dict:
        """Return a human-readable parameter count after training."""
        if not self.is_trained:
            return {"status": "not trained"}
        tfidf = self.pipeline.named_steps["tfidf"]
        clf = self.pipeline.named_steps["clf"]
        n_features = len(tfidf.vocabulary_)
        n_classes = len(clf.classes_)
        # LR weight matrix: n_features × n_classes
        coef_params = clf.coef_.size       # n_classes × n_features
        intercept_params = clf.intercept_.size  # n_classes
        total = coef_params + intercept_params
        return {
            "tfidf_vocabulary_size": n_features,
            "tfidf_ngram_range": "(1, 2)",
            "logistic_regression_classes": n_classes,
            "lr_weight_matrix": f"{n_classes} × {n_features} = {coef_params:,}",
            "lr_intercepts": intercept_params,
            "total_trainable_parameters": total,
        }

    def fit(self, X: List[str], y: List[int]) -> "IntentClassifier":
        self.pipeline.fit(X, y)
        self.is_trained = True
        return self

    def predict(self, keywords: List[str]) -> np.ndarray:
        return self.pipeline.predict(keywords)

    def predict_proba(self, keywords: List[str]) -> np.ndarray:
        return self.pipeline.predict_proba(keywords)

    def predict_single(self, keyword: str, use_rules_fallback: bool = True) -> IntentPrediction:
        """
        Predict intent for a single keyword.
        Uses ML model if trained, otherwise falls back to rule-based classifier.
        """
        if self.is_trained:
            proba = self.pipeline.predict_proba([keyword])[0]
            label_id = int(np.argmax(proba))
            label = INTENT_LABELS[label_id]
            probs = {INTENT_LABELS[i]: round(float(p), 3) for i, p in enumerate(proba)}
            return IntentPrediction(
                keyword=keyword,
                intent=label,
                confidence=round(float(proba[label_id]), 3),
                stage="ml",
                probabilities=probs,
            )
        # Fallback to rules
        label, confidence = classify_intent_rules(keyword)
        return IntentPrediction(
            keyword=keyword,
            intent=label,
            confidence=confidence,
            stage="rules",
            probabilities={label: confidence},
        )

    def save(self, path: str):
        import joblib
        joblib.dump(self.pipeline, path)

    @classmethod
    def load(cls, path: str) -> "IntentClassifier":
        import joblib
        obj = cls()
        obj.pipeline = joblib.load(path)
        obj.is_trained = True
        return obj
