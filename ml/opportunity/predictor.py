"""
Ranking Opportunity Predictor
==============================
Predicts which tracked keywords are most likely to improve their
Google ranking position with targeted SEO effort.

Target label:
  1 = High opportunity (keyword likely to improve ranking)
  0 = Low opportunity

Features (11 total):
  1. current_position        : current average ranking position (1–100)
  2. search_volume           : monthly search volume
  3. keyword_difficulty      : 0–100 difficulty score
  4. ctr                     : current click-through rate (%)
  5. impressions             : monthly impressions
  6. clicks                  : monthly clicks from GSC
  7. position_trend          : delta position over last 30 days (negative = improving)
  8. content_length          : word count of ranking page
  9. backlinks               : number of backlinks to ranking page
  10. page_speed_score       : PageSpeed Insights score (0–100)
  11. keyword_length         : number of words in keyword

Models:
  - Random Forest (interpretable, fast, baseline)
  - XGBoost      (gradient boosting, higher accuracy)

Evaluation:
  - Stratified 5-fold cross-validation
  - Metrics: Accuracy, Precision, Recall, F1, ROC-AUC
  - Feature importances
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from dataclasses import dataclass
from typing import List, Optional, Dict, Any


FEATURE_NAMES = [
    "current_position",
    "search_volume",
    "keyword_difficulty",
    "ctr",
    "impressions",
    "clicks",
    "position_trend",
    "content_length",
    "backlinks",
    "page_speed_score",
    "keyword_length",
]


@dataclass
class OpportunityPrediction:
    keyword: str
    opportunity_score: float    # 0.0 – 1.0 probability
    is_opportunity: bool
    confidence: str             # "High" / "Medium" / "Low"
    top_factors: List[str]


class RankingOpportunityPredictor:
    """
    XGBoost-based ranking opportunity predictor.

    Input features: 11 SEO metrics per tracked keyword
    Output: probability [0, 1] that the keyword is a ranking opportunity

    Parameters:
      Random Forest: n_estimators=200, max_depth=8, min_samples_leaf=5
      XGBoost:       n_estimators=300, max_depth=6, learning_rate=0.1,
                     subsample=0.8, colsample_bytree=0.8
    """

    def __init__(self, model_type: str = "xgboost"):
        """
        Args:
            model_type: "xgboost" (recommended) or "random_forest"
        """
        assert model_type in ("xgboost", "random_forest"), \
            "model_type must be 'xgboost' or 'random_forest'"
        self.model_type = model_type
        self.model = None
        self.scaler = None
        self.feature_importances_: Optional[np.ndarray] = None
        self.is_trained = False

    def _build_model(self):
        from sklearn.preprocessing import StandardScaler

        self.scaler = StandardScaler()

        if self.model_type == "xgboost":
            from xgboost import XGBClassifier
            self.model = XGBClassifier(
                n_estimators=300,
                max_depth=6,
                learning_rate=0.1,
                subsample=0.8,
                colsample_bytree=0.8,
                use_label_encoder=False,
                eval_metric="logloss",
                random_state=42,
                verbosity=1,
            )
        else:
            from sklearn.ensemble import RandomForestClassifier
            self.model = RandomForestClassifier(
                n_estimators=200,
                max_depth=8,
                min_samples_leaf=5,
                class_weight="balanced",
                random_state=42,
                n_jobs=-1,
                verbose=1,
            )

    def count_parameters(self) -> dict:
        if not self.is_trained:
            return {"status": "not trained"}
        if self.model_type == "xgboost":
            n_estimators = self.model.n_estimators
            max_depth = self.model.max_depth
            # XGBoost: each tree has up to 2^depth - 1 nodes, each node stores
            # feature index + threshold + leaf value = 3 values
            max_nodes_per_tree = (2 ** max_depth) - 1
            estimated_params = n_estimators * max_nodes_per_tree * 3
            return {
                "model_type": "XGBoost",
                "n_estimators": n_estimators,
                "max_depth": max_depth,
                "learning_rate": self.model.learning_rate,
                "subsample": self.model.subsample,
                "colsample_bytree": self.model.colsample_bytree,
                "n_features": len(FEATURE_NAMES),
                "estimated_parameters": f"~{estimated_params:,}",
                "feature_names": FEATURE_NAMES,
            }
        else:
            n_estimators = self.model.n_estimators
            # RF: sum of actual node counts across all trees
            total_nodes = sum(t.tree_.node_count for t in self.model.estimators_)
            # Each node: feature + threshold + value = 3 params
            return {
                "model_type": "Random Forest",
                "n_estimators": n_estimators,
                "max_depth": self.model.max_depth,
                "total_nodes_across_trees": total_nodes,
                "estimated_parameters": f"~{total_nodes * 3:,}",
                "n_features": len(FEATURE_NAMES),
                "feature_names": FEATURE_NAMES,
            }

    def fit(self, X: np.ndarray, y: np.ndarray) -> "RankingOpportunityPredictor":
        self._build_model()
        X_scaled = self.scaler.fit_transform(X)
        self.model.fit(X_scaled, y)
        if hasattr(self.model, "feature_importances_"):
            self.feature_importances_ = self.model.feature_importances_
        self.is_trained = True
        return self

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        X_scaled = self.scaler.transform(X)
        return self.model.predict_proba(X_scaled)[:, 1]

    def predict(self, X: np.ndarray, threshold: float = 0.5) -> np.ndarray:
        return (self.predict_proba(X) >= threshold).astype(int)

    def top_opportunities(self, df: pd.DataFrame, top_n: int = 20) -> pd.DataFrame:
        """
        Score a DataFrame of keyword features and return the top N opportunities.

        Args:
            df: DataFrame with columns matching FEATURE_NAMES
            top_n: how many opportunities to return

        Returns:
            DataFrame sorted by opportunity_score descending
        """
        X = df[FEATURE_NAMES].values
        proba = self.predict_proba(X)
        result = df.copy()
        result["opportunity_score"] = proba
        result["is_opportunity"] = proba >= 0.5
        result["confidence"] = pd.cut(
            proba,
            bins=[0, 0.4, 0.65, 0.80, 1.0],
            labels=["Low", "Medium", "High", "Very High"]
        )
        return result.sort_values("opportunity_score", ascending=False).head(top_n)

    def feature_importance_df(self) -> pd.DataFrame:
        if self.feature_importances_ is None:
            return pd.DataFrame()
        return (
            pd.DataFrame({
                "feature": FEATURE_NAMES,
                "importance": self.feature_importances_,
            })
            .sort_values("importance", ascending=False)
            .reset_index(drop=True)
        )

    def save(self, path: str):
        import joblib
        joblib.dump({"model": self.model, "scaler": self.scaler,
                     "model_type": self.model_type}, path)

    @classmethod
    def load(cls, path: str) -> "RankingOpportunityPredictor":
        import joblib
        data = joblib.load(path)
        obj = cls(model_type=data["model_type"])
        obj.model = data["model"]
        obj.scaler = data["scaler"]
        if hasattr(obj.model, "feature_importances_"):
            obj.feature_importances_ = obj.model.feature_importances_
        obj.is_trained = True
        return obj
