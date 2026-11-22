"""
ML models package for RankSleuth.

Modules:
  - ml.intent          : Search intent classifier (Informational / Navigational / Commercial / Transactional)
  - ml.clustering      : Keyword clustering (TF-IDF + KMeans, Sentence Transformers + HDBSCAN)
  - ml.opportunity     : Ranking opportunity predictor (XGBoost / Random Forest)
  - ml.data            : Synthetic and real training dataset utilities
  - ml.saved_models    : Persisted model artefacts (.joblib files)
"""
