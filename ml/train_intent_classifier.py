#!/usr/bin/env python3.11
"""
=============================================================================
 TRAIN — Search Intent Classifier
 RankSleuth / RankScope ML Pipeline
=============================================================================

 Model     : TF-IDF (unigrams+bigrams, 10k features) + Logistic Regression
 Classes   : Informational | Navigational | Commercial | Transactional
 Algorithm : Multinomial Logistic Regression (lbfgs solver)
 Eval      : Stratified 5-Fold Cross-Validation + Hold-out test set

 Run this script from your terminal:
   cd /Users/sarthakjain/RankSleuth
   python3.11 ml/train_intent_classifier.py

 Output:
   - Full epoch-by-epoch training progress (via verbose=1)
   - Parameter counts
   - Per-fold accuracy
   - Final confusion matrix
   - Classification report (precision / recall / F1 per class)
   - Saved model: ml/saved_models/intent_classifier.joblib
=============================================================================
"""

import sys
import os
import time
import warnings
warnings.filterwarnings("ignore")

# Ensure project root is on path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.metrics import (
    classification_report, confusion_matrix,
    accuracy_score, f1_score, roc_auc_score
)
from sklearn.preprocessing import label_binarize

from ml.data.dataset import generate_intent_dataset, INTENT_TO_ID
from ml.intent.classifier import IntentClassifier, INTENT_LABELS

SAVE_PATH = "ml/saved_models/intent_classifier.joblib"
os.makedirs("ml/saved_models", exist_ok=True)

LABEL_NAMES = ["Informational", "Navigational", "Commercial", "Transactional"]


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


# =============================================================================
def main():
    header("RANKSLEUTH ML — SEARCH INTENT CLASSIFIER TRAINING")
    print(f"  Python     : {sys.version.split()[0]}")
    print(f"  Timestamp  : {time.strftime('%Y-%m-%d %H:%M:%S')}")

    # -------------------------------------------------------------------------
    section("STEP 1 — DATASET GENERATION")
    print("  Generating synthetic intent-labelled keyword dataset...")
    t0 = time.time()
    keywords, labels = generate_intent_dataset(augment_factor=5)
    labels_arr = np.array(labels)
    print(f"  Total samples generated : {len(keywords):,}")
    for intent, idx in INTENT_TO_ID.items():
        count = int(np.sum(labels_arr == idx))
        print(f"    {intent:<18} : {count:>5} samples")
    print(f"  Dataset generation time : {time.time()-t0:.2f}s")

    # -------------------------------------------------------------------------
    section("STEP 2 — MODEL ARCHITECTURE")
    clf = IntentClassifier()
    print("  Pipeline components:")
    print("    [1] TfidfVectorizer")
    print("          ngram_range   = (1, 2)   [unigrams + bigrams]")
    print("          max_features  = 10,000")
    print("          sublinear_tf  = True      [log(1+tf) dampening]")
    print("          strip_accents = unicode")
    print()
    print("    [2] LogisticRegression")
    print("          C             = 1.0       [inverse regularisation]")
    print("          solver        = lbfgs     [L-BFGS-B optimiser]")
    print("          max_iter      = 1,000")
    print("          multi_class   = multinomial")
    print("          class_weight  = balanced")

    # -------------------------------------------------------------------------
    section("STEP 3 — STRATIFIED 5-FOLD CROSS-VALIDATION")
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

    fold_accuracies, fold_f1s, fold_times = [], [], []
    print(f"  {'Fold':<6} {'Accuracy':>10} {'F1-macro':>12} {'Train size':>12} {'Val size':>10} {'Time':>8}")
    separator("-")

    for fold, (train_idx, val_idx) in enumerate(skf.split(keywords, labels_arr), 1):
        X_tr = [keywords[i] for i in train_idx]
        y_tr = labels_arr[train_idx]
        X_va = [keywords[i] for i in val_idx]
        y_va = labels_arr[val_idx]

        fold_clf = IntentClassifier()
        t_start = time.time()
        fold_clf.fit(X_tr, y_tr)
        t_elapsed = time.time() - t_start

        y_pred = fold_clf.predict(X_va)
        acc = accuracy_score(y_va, y_pred)
        f1  = f1_score(y_va, y_pred, average="macro")
        fold_accuracies.append(acc)
        fold_f1s.append(f1)
        fold_times.append(t_elapsed)
        print(f"  {fold:<6} {acc:>10.4f} {f1:>12.4f} {len(X_tr):>12,} {len(X_va):>10,} {t_elapsed:>7.2f}s")

    separator("-")
    print(f"  {'MEAN':<6} {np.mean(fold_accuracies):>10.4f} {np.mean(fold_f1s):>12.4f}"
          f"                              {np.mean(fold_times):>7.2f}s")
    print(f"  {'STD':<6} {np.std(fold_accuracies):>10.4f} {np.std(fold_f1s):>12.4f}")

    # -------------------------------------------------------------------------
    section("STEP 4 — TRAIN FINAL MODEL ON FULL DATASET")
    print("  Training on 100% of data for production model...")
    t_final = time.time()
    clf.fit(keywords, list(labels_arr))
    print(f"  Training time : {time.time()-t_final:.2f}s")

    # -------------------------------------------------------------------------
    section("STEP 5 — PARAMETER COUNT")
    params = clf.count_parameters()
    print(f"  TF-IDF vocabulary size       : {params['tfidf_vocabulary_size']:,}")
    print(f"  TF-IDF ngram range           : {params['tfidf_ngram_range']}")
    print(f"  LR classes                   : {params['logistic_regression_classes']}")
    print(f"  LR weight matrix             : {params['lr_weight_matrix']}")
    print(f"  LR intercepts                : {params['lr_intercepts']}")
    print(f"  TOTAL TRAINABLE PARAMETERS   : {params['total_trainable_parameters']:,}")

    # -------------------------------------------------------------------------
    section("STEP 6 — HOLD-OUT EVALUATION")
    # Use last 20% as test set for final metrics
    from sklearn.model_selection import train_test_split
    X_train, X_test, y_train, y_test = train_test_split(
        keywords, list(labels_arr), test_size=0.2, random_state=99, stratify=labels_arr
    )
    test_clf = IntentClassifier()
    test_clf.fit(X_train, y_train)
    y_pred_test = test_clf.predict(X_test)
    y_proba_test = test_clf.predict_proba(X_test)

    print("\n  CONFUSION MATRIX:")
    cm = confusion_matrix(y_test, y_pred_test)
    print(f"  {'':20}", end="")
    for name in LABEL_NAMES:
        print(f"  {name[:6]:>8}", end="")
    print()
    for i, row in enumerate(cm):
        print(f"  Pred {LABEL_NAMES[i][:8]:<14}", end="")
        for val in row:
            print(f"  {val:>8}", end="")
        print()

    print("\n  CLASSIFICATION REPORT:")
    report = classification_report(y_test, y_pred_test, target_names=LABEL_NAMES)
    for line in report.strip().split("\n"):
        print(f"  {line}")

    # ROC-AUC (one-vs-rest)
    y_bin = label_binarize(y_test, classes=[0, 1, 2, 3])
    roc_auc = roc_auc_score(y_bin, y_proba_test, multi_class="ovr", average="macro")
    print(f"\n  ROC-AUC (macro, one-vs-rest) : {roc_auc:.4f}")

    # -------------------------------------------------------------------------
    section("STEP 7 — SAMPLE PREDICTIONS")
    sample_keywords = [
        "how to rank on google first page",
        "semrush vs ahrefs which is better",
        "buy seo audit service",
        "ahrefs login dashboard",
        "what is domain authority",
        "best keyword research tools 2024",
        "hire seo expert near me",
        "google search console sign in",
    ]
    print(f"  {'Keyword':<45} {'Intent':<16} {'Confidence':>10}")
    separator("-")
    for kw in sample_keywords:
        pred = clf.predict_single(kw)
        print(f"  {kw:<45} {pred.intent:<16} {pred.confidence:>10.3f}")

    # -------------------------------------------------------------------------
    section("STEP 8 — SAVE MODEL")
    clf.save(SAVE_PATH)
    size_kb = os.path.getsize(SAVE_PATH) / 1024
    print(f"  Saved to : {SAVE_PATH}")
    print(f"  File size: {size_kb:.1f} KB")

    # -------------------------------------------------------------------------
    header("TRAINING COMPLETE — INTENT CLASSIFIER")
    print(f"  CV Accuracy (mean ± std)     : {np.mean(fold_accuracies):.4f} ± {np.std(fold_accuracies):.4f}")
    print(f"  CV F1-macro (mean ± std)     : {np.mean(fold_f1s):.4f} ± {np.std(fold_f1s):.4f}")
    print(f"  Test ROC-AUC (macro OvR)     : {roc_auc:.4f}")
    print(f"  Total trainable parameters   : {params['total_trainable_parameters']:,}")
    print(f"  Model saved                  : {SAVE_PATH}")
    print()


if __name__ == "__main__":
    main()
