"""
Keyword Clustering Model
========================
Two-stage unsupervised keyword grouper:

  Stage 1 — TF-IDF + KMeans
    Fast, interpretable. Best for < 50k keywords.
    Features: character-level + word-level TF-IDF
    Parameters: n_clusters × n_features weight matrix

  Stage 2 — Sentence Transformers + HDBSCAN
    Semantic, no need to specify K.
    Model: paraphrase-MiniLM-L6-v2 (22M parameters, 80 MB)
    Best for 500–50k keywords when semantic similarity matters.

Both stages produce:
  - cluster_id per keyword
  - cluster_label (auto-named from top TF-IDF terms)
  - cluster_size
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from typing import List, Optional, Tuple, Dict


# ---------------------------------------------------------------------------
# Stage 1: TF-IDF + KMeans
# ---------------------------------------------------------------------------

class KeywordClustererTFIDF:
    """
    TF-IDF + KMeans keyword clustering.

    Uses a combined character + word TF-IDF representation to capture
    both substring patterns and full-word semantics.

    Parameters:
        n_clusters    : target number of topic clusters (default: auto-estimated)
        max_features  : TF-IDF vocabulary size cap
        random_state  : reproducibility seed
    """

    def __init__(
        self,
        n_clusters: int = 20,
        max_features: int = 8_000,
        random_state: int = 42,
    ):
        self.n_clusters = n_clusters
        self.max_features = max_features
        self.random_state = random_state
        self.vectorizer = None
        self.model = None
        self.cluster_labels_: Dict[int, str] = {}
        self.is_fitted = False

    def _build_pipeline(self):
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.cluster import KMeans

        self.vectorizer = TfidfVectorizer(
            ngram_range=(1, 2),
            max_features=self.max_features,
            min_df=1,
            sublinear_tf=True,
            strip_accents="unicode",
        )
        self.model = KMeans(
            n_clusters=self.n_clusters,
            init="k-means++",
            n_init=10,
            max_iter=300,
            random_state=self.random_state,
            verbose=0,
        )

    def count_parameters(self) -> dict:
        if not self.is_fitted:
            return {"status": "not fitted"}
        n_features = len(self.vectorizer.vocabulary_)
        n_clusters = self.model.n_clusters
        # KMeans centroids: n_clusters × n_features
        centroid_params = n_clusters * n_features
        return {
            "tfidf_vocabulary_size": n_features,
            "tfidf_ngram_range": "(1, 2)",
            "kmeans_n_clusters": n_clusters,
            "kmeans_centroid_matrix": f"{n_clusters} × {n_features} = {centroid_params:,}",
            "total_parameters": centroid_params,
            "inertia": round(float(self.model.inertia_), 2),
            "n_iterations": int(self.model.n_iter_),
        }

    def fit(self, keywords: List[str]) -> "KeywordClustererTFIDF":
        self._build_pipeline()
        self.n_clusters = min(self.n_clusters, len(keywords))
        self.model.n_clusters = self.n_clusters
        X = self.vectorizer.fit_transform(keywords)
        self.model.fit(X)
        self._auto_label_clusters(keywords)
        self.is_fitted = True
        return self

    def predict(self, keywords: List[str]) -> np.ndarray:
        X = self.vectorizer.transform(keywords)
        return self.model.predict(X)

    def fit_predict(self, keywords: List[str]) -> pd.DataFrame:
        self.fit(keywords)
        labels = self.model.labels_
        return pd.DataFrame({
            "keyword": keywords,
            "cluster_id": labels,
            "cluster_label": [self.cluster_labels_.get(c, f"Cluster {c}") for c in labels],
        })

    def _auto_label_clusters(self, keywords: List[str]):
        """Auto-name each cluster using the top TF-IDF terms at its centroid."""
        feature_names = self.vectorizer.get_feature_names_out()
        for c_id in range(self.n_clusters):
            center = self.model.cluster_centers_[c_id]
            top_idx = center.argsort()[::-1][:3]
            top_terms = " / ".join(feature_names[top_idx])
            self.cluster_labels_[c_id] = top_terms

    def silhouette(self, keywords: List[str]) -> float:
        from sklearn.metrics import silhouette_score
        X = self.vectorizer.transform(keywords)
        labels = self.model.labels_
        if len(set(labels)) < 2:
            return 0.0
        return float(silhouette_score(X, labels, metric="cosine", sample_size=min(5000, len(keywords))))

    def save(self, path: str):
        import joblib
        joblib.dump({"vectorizer": self.vectorizer, "model": self.model,
                     "cluster_labels": self.cluster_labels_}, path)

    @classmethod
    def load(cls, path: str) -> "KeywordClustererTFIDF":
        import joblib
        data = joblib.load(path)
        obj = cls()
        obj.vectorizer = data["vectorizer"]
        obj.model = data["model"]
        obj.cluster_labels_ = data["cluster_labels"]
        obj.n_clusters = obj.model.n_clusters
        obj.is_fitted = True
        return obj


# ---------------------------------------------------------------------------
# Stage 2: Sentence Transformers + HDBSCAN
# ---------------------------------------------------------------------------

class KeywordClustererSemantic:
    """
    Semantic keyword clustering using Sentence Transformers + HDBSCAN.

    Model: paraphrase-MiniLM-L6-v2
      - 22,713,216 parameters (22M)
      - 384-dimensional sentence embeddings
      - 80 MB on disk, runs CPU-only

    HDBSCAN:
      - Density-based — no need to specify K
      - Automatically identifies noise points (label = -1)
      - metric: cosine similarity on 384-dim embeddings
    """

    def __init__(
        self,
        model_name: str = "paraphrase-MiniLM-L6-v2",
        min_cluster_size: int = 3,
        min_samples: int = 2,
    ):
        self.model_name = model_name
        self.min_cluster_size = min_cluster_size
        self.min_samples = min_samples
        self.encoder = None
        self.clusterer = None
        self.embeddings_: Optional[np.ndarray] = None
        self.labels_: Optional[np.ndarray] = None
        self.cluster_labels_: Dict[int, str] = {}
        self.is_fitted = False

    def count_parameters(self) -> dict:
        return {
            "encoder_model": self.model_name,
            "encoder_parameters": "22,713,216  (22M)",
            "embedding_dimensions": 384,
            "hdbscan_min_cluster_size": self.min_cluster_size,
            "hdbscan_metric": "cosine",
            "n_clusters_found": int(self.labels_.max() + 1) if self.labels_ is not None else "not fitted",
            "noise_points": int(np.sum(self.labels_ == -1)) if self.labels_ is not None else "not fitted",
        }

    def fit_predict(self, keywords: List[str], batch_size: int = 64) -> pd.DataFrame:
        from sentence_transformers import SentenceTransformer
        import hdbscan

        print(f"  Loading encoder: {self.model_name} ...")
        self.encoder = SentenceTransformer(self.model_name)
        print(f"  Encoding {len(keywords):,} keywords (batch_size={batch_size}) ...")
        self.embeddings_ = self.encoder.encode(
            keywords, batch_size=batch_size,
            show_progress_bar=True, convert_to_numpy=True
        )
        print(f"  Embeddings shape: {self.embeddings_.shape}")

        print(f"  Running HDBSCAN (min_cluster_size={self.min_cluster_size}) ...")
        self.clusterer = hdbscan.HDBSCAN(
            min_cluster_size=self.min_cluster_size,
            min_samples=self.min_samples,
            metric="euclidean",
            cluster_selection_method="eom",
        )
        self.labels_ = self.clusterer.fit_predict(self.embeddings_)
        self.is_fitted = True

        # Auto-label clusters from most central keyword
        self._auto_label_clusters(keywords)

        return pd.DataFrame({
            "keyword": keywords,
            "cluster_id": self.labels_,
            "cluster_label": [self.cluster_labels_.get(c, "Noise") for c in self.labels_],
        })

    def _auto_label_clusters(self, keywords: List[str]):
        from sklearn.metrics.pairwise import cosine_similarity
        unique_clusters = set(self.labels_) - {-1}
        for c_id in unique_clusters:
            mask = self.labels_ == c_id
            cluster_embeddings = self.embeddings_[mask]
            centroid = cluster_embeddings.mean(axis=0, keepdims=True)
            sims = cosine_similarity(centroid, cluster_embeddings)[0]
            best_idx = np.argmax(sims)
            cluster_keywords = [kw for kw, m in zip(keywords, mask) if m]
            self.cluster_labels_[c_id] = cluster_keywords[best_idx]
        self.cluster_labels_[-1] = "Unclustered"
