#!/usr/bin/env python3.11
"""
=============================================================================
 TRAIN — Keyword Clusterer (TF-IDF + KMeans)
 RankSleuth / RankScope ML Pipeline
=============================================================================

 Model     : TF-IDF (1,2)-grams + KMeans (k-means++ init)
 Task      : Unsupervised keyword grouping into topic clusters
 Eval      : Inertia curve (elbow method), Silhouette score, cluster preview

 Run this script from your terminal:
   cd /Users/sarthakjain/RankSleuth
   python3.11 ml/train_keyword_clusterer.py

 Output:
   - Vocabulary size (TF-IDF parameters)
   - KMeans inertia per iteration (--max_iter=300)
   - Silhouette score
   - Elbow curve across K values (K=5..30)
   - Top keywords per cluster
   - Full parameter count
   - Saved model: ml/saved_models/keyword_clusterer.joblib
=============================================================================
"""

import sys
import os
import time
import warnings
warnings.filterwarnings("ignore")

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score

from ml.data.dataset import SEO_KEYWORDS_FOR_CLUSTERING
from ml.clustering.keyword_clusterer import KeywordClustererTFIDF

SAVE_PATH = "ml/saved_models/keyword_clusterer.joblib"
os.makedirs("ml/saved_models", exist_ok=True)


def separator(char="─", width=70):
    print(char * width)

def header(title):
    separator("═")
    print(f"  {title}")
    separator("═")

def section(title):
    print()
    separator()
    print(f"  {title}")
    separator()


def main():
    header("RANKSLEUTH ML — KEYWORD CLUSTERER TRAINING")
    print(f"  Python    : {sys.version.split()[0]}")
    print(f"  Timestamp : {time.strftime('%Y-%m-%d %H:%M:%S')}")

    # -------------------------------------------------------------------------
    section("STEP 1 — KEYWORD DATASET")
    keywords = SEO_KEYWORDS_FOR_CLUSTERING
    # Augment: add variations to make it more realistic
    augmented = []
    prefixes = ["best ", "top ", "how to ", "what is ", "guide to ", ""]
    suffixes = [" 2024", " 2025", " tool", " software", " free", ""]
    rng = np.random.default_rng(42)
    for kw in keywords:
        augmented.append(kw)
        p = rng.choice(prefixes)
        s = rng.choice(suffixes)
        augmented.append(f"{p}{kw}{s}".strip())

    keywords = list(set(augmented))  # deduplicate
    print(f"  Total keywords in dataset : {len(keywords):,}")
    print(f"  Sample keywords:")
    for kw in keywords[:8]:
        print(f"    • {kw}")

    # -------------------------------------------------------------------------
    section("STEP 2 — TF-IDF VECTORIZATION")
    print("  Fitting TF-IDF vectorizer...")
    t0 = time.time()
    vectorizer = TfidfVectorizer(
        ngram_range=(1, 2),
        max_features=8_000,
        min_df=1,
        sublinear_tf=True,
        strip_accents="unicode",
    )
    X = vectorizer.fit_transform(keywords)
    print(f"  Vocabulary size     : {len(vectorizer.vocabulary_):,} terms")
    print(f"  Feature matrix      : {X.shape[0]:,} keywords × {X.shape[1]:,} features")
    print(f"  Matrix density      : {X.nnz / (X.shape[0] * X.shape[1]):.4%}")
    print(f"  Vectorization time  : {time.time()-t0:.2f}s")

    # -------------------------------------------------------------------------
    section("STEP 3 — ELBOW METHOD (K = 5 to 30)")
    print("  Finding optimal number of clusters via inertia (elbow curve)...")
    print(f"  {'K':>5} {'Inertia':>14} {'Δ Inertia':>14} {'Silhouette':>12} {'Time':>8}")
    separator("-")

    K_range = list(range(5, 31, 5))
    inertias, silhouettes = [], []
    prev_inertia = None

    for k in K_range:
        t_k = time.time()
        km = KMeans(n_clusters=k, init="k-means++", n_init=5,
                    max_iter=100, random_state=42)
        km.fit(X)
        inertia = km.inertia_
        sil = silhouette_score(X, km.labels_, metric="cosine",
                               sample_size=min(2000, len(keywords)))
        inertias.append(inertia)
        silhouettes.append(sil)
        delta = f"{(inertia - prev_inertia):+.1f}" if prev_inertia else "    —"
        print(f"  {k:>5} {inertia:>14.1f} {delta:>14} {sil:>12.4f} {time.time()-t_k:>7.2f}s")
        prev_inertia = inertia

    best_k_idx = int(np.argmax(silhouettes))
    best_k = K_range[best_k_idx]
    print(f"\n  Best K by silhouette score: K = {best_k} (score = {silhouettes[best_k_idx]:.4f})")

    # -------------------------------------------------------------------------
    section(f"STEP 4 — TRAIN FINAL MODEL (K = {best_k}, max_iter = 300)")
    print(f"  Training KMeans with K={best_k}, n_init=10, max_iter=300 ...")
    print("  (KMeans verbose — showing inertia per 10 iterations)\n")

    final_km = KMeans(
        n_clusters=best_k,
        init="k-means++",
        n_init=10,
        max_iter=300,
        random_state=42,
        verbose=1,       # ← shows iteration progress
        tol=1e-4,
    )
    t_final = time.time()
    final_km.fit(X)
    print(f"\n  Training time  : {time.time()-t_final:.2f}s")
    print(f"  Converged in   : {final_km.n_iter_} iterations")
    print(f"  Final inertia  : {final_km.inertia_:.2f}")

    # -------------------------------------------------------------------------
    section("STEP 5 — PARAMETER COUNT")
    n_features = len(vectorizer.vocabulary_)
    n_clusters = final_km.n_clusters
    centroid_params = n_clusters * n_features
    print(f"  TF-IDF vocabulary size             : {n_features:,}")
    print(f"  TF-IDF ngram range                 : (1, 2)")
    print(f"  KMeans clusters (K)                : {n_clusters}")
    print(f"  KMeans centroid matrix             : {n_clusters} × {n_features:,} = {centroid_params:,}")
    print(f"  TOTAL TRAINABLE PARAMETERS         : {centroid_params:,}")
    print(f"  KMeans iterations to convergence   : {final_km.n_iter_}")
    final_sil = silhouette_score(X, final_km.labels_, metric="cosine",
                                  sample_size=min(3000, len(keywords)))
    print(f"  Final Silhouette score             : {final_sil:.4f}  (range: -1 to +1, higher=better)")
    print(f"  Final Inertia                      : {final_km.inertia_:.2f}")

    # -------------------------------------------------------------------------
    section("STEP 6 — CLUSTER PREVIEW")
    feature_names = vectorizer.get_feature_names_out()
    labels = final_km.labels_
    cluster_sizes = []
    print(f"  {'Cluster':<10} {'Size':>6} {'Top terms (centroid)':>10}")
    separator("-")
    for c_id in range(n_clusters):
        center = final_km.cluster_centers_[c_id]
        top_idx = center.argsort()[::-1][:5]
        top_terms = " | ".join(feature_names[top_idx])
        size = int(np.sum(labels == c_id))
        cluster_sizes.append(size)
        print(f"  Cluster {c_id:<4} {size:>6}   {top_terms}")

    print(f"\n  Cluster size statistics:")
    print(f"    Min  : {min(cluster_sizes)}")
    print(f"    Max  : {max(cluster_sizes)}")
    print(f"    Mean : {np.mean(cluster_sizes):.1f}")
    print(f"    Std  : {np.std(cluster_sizes):.1f}")

    # -------------------------------------------------------------------------
    section("STEP 7 — SAVE MODEL")
    clusterer = KeywordClustererTFIDF(n_clusters=best_k)
    result_df = clusterer.fit_predict(keywords)
    clusterer.save(SAVE_PATH)
    size_kb = os.path.getsize(SAVE_PATH) / 1024
    print(f"  Saved to  : {SAVE_PATH}")
    print(f"  File size : {size_kb:.1f} KB")

    # -------------------------------------------------------------------------
    header("TRAINING COMPLETE — KEYWORD CLUSTERER")
    print(f"  Keywords clustered           : {len(keywords):,}")
    print(f"  Optimal K (silhouette)       : {best_k}")
    print(f"  Final silhouette score       : {final_sil:.4f}")
    print(f"  Final inertia                : {final_km.inertia_:.2f}")
    print(f"  TF-IDF parameters            : {n_features:,}")
    print(f"  KMeans centroid parameters   : {centroid_params:,}")
    print(f"  TOTAL parameters trained     : {centroid_params:,}")
    print(f"  Model saved                  : {SAVE_PATH}")
    print()


if __name__ == "__main__":
    main()
