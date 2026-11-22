#!/usr/bin/env python3.11
"""
=============================================================================
 TRAIN — Ranking Opportunity Predictor
 RankSleuth / RankScope ML Pipeline
=============================================================================

 Models    : Random Forest  (baseline, interpretable)
             XGBoost        (production, higher accuracy)
 Task      : Binary classification — is this keyword a ranking opportunity?
 Features  : 11 SEO metrics per tracked keyword
 Eval      : Stratified 5-Fold CV + hold-out test set

 Run this script from your terminal:
   cd /Users/sarthakjain/RankSleuth
   python3.11 ml/train_opportunity_predictor.py

 Output:
   - Full per-fold metrics table
   - XGBoost training log (eval metric per boosting round)
   - Feature importance ranking
   - Confusion matrix + classification report
   - ROC-AUC score
   - Full parameter count (n_estimators, n_nodes, n_parameters)
   - Saved model: ml/saved_models/opportunity_predictor.joblib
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
from sklearn.model_selection import StratifiedKFold, train_test_split
from sklearn.metrics import (
    classification_report, confusion_matrix,
    accuracy_score, f1_score, roc_auc_score, precision_score, recall_score
)
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestClassifier
from xgboost import XGBClassifier

from ml.data.dataset import generate_opportunity_dataset
from ml.opportunity.predictor import RankingOpportunityPredictor, FEATURE_NAMES

SAVE_PATH = "ml/saved_models/opportunity_predictor.joblib"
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


def print_metrics_row(label, acc, prec, rec, f1, auc, time_s):
    print(f"  {label:<10} {acc:>8.4f} {prec:>10.4f} {rec:>9.4f} {f1:>8.4f} {auc:>9.4f} {time_s:>7.2f}s")


def main():
    header("RANKSLEUTH ML — RANKING OPPORTUNITY PREDICTOR TRAINING")
    print(f"  Python    : {sys.version.split()[0]}")
    print(f"  Timestamp : {time.strftime('%Y-%m-%d %H:%M:%S')}")

    # -------------------------------------------------------------------------
    section("STEP 1 — DATASET GENERATION")
    print("  Generating synthetic SEO feature dataset (2,000 samples)...")
    t0 = time.time()
    df = generate_opportunity_dataset(n_samples=2000)
    X_all = df[FEATURE_NAMES].values
    y_all = df["is_opportunity"].values
    n_pos = int(y_all.sum())
    n_neg = int((1 - y_all).sum())
    print(f"  Total samples           : {len(df):,}")
    print(f"  Opportunity=1 (positive): {n_pos:,} ({100*n_pos/len(df):.1f}%)")
    print(f"  Opportunity=0 (negative): {n_neg:,} ({100*n_neg/len(df):.1f}%)")
    print(f"  Feature count           : {len(FEATURE_NAMES)}")
    print(f"  Features                : {', '.join(FEATURE_NAMES)}")
    print(f"  Generation time         : {time.time()-t0:.2f}s")

    print("\n  Feature statistics:")
    desc = df[FEATURE_NAMES].describe().loc[["mean","std","min","max"]]
    for feat in FEATURE_NAMES:
        print(f"    {feat:<22} mean={desc[feat]['mean']:>10.2f}  std={desc[feat]['std']:>10.2f}  "
              f"min={desc[feat]['min']:>8.1f}  max={desc[feat]['max']:>10.1f}")

    # -------------------------------------------------------------------------
    section("STEP 2 — MODEL ARCHITECTURE")
    print("  MODEL A: Random Forest (baseline)")
    print("    n_estimators   = 200")
    print("    max_depth      = 8")
    print("    min_samples_leaf = 5")
    print("    class_weight   = balanced")
    print()
    print("  MODEL B: XGBoost (production)")
    print("    n_estimators   = 300  [boosting rounds]")
    print("    max_depth      = 6")
    print("    learning_rate  = 0.1  [shrinkage / eta]")
    print("    subsample      = 0.8  [row sampling per tree]")
    print("    colsample_bytree = 0.8 [feature sampling per tree]")
    print("    eval_metric    = logloss")

    # Train/test split
    X_train, X_test, y_train, y_test = train_test_split(
        X_all, y_all, test_size=0.2, random_state=42, stratify=y_all
    )
    scaler = StandardScaler()
    X_train_sc = scaler.fit_transform(X_train)
    X_test_sc  = scaler.transform(X_test)

    # -------------------------------------------------------------------------
    section("STEP 3 — STRATIFIED 5-FOLD CROSS-VALIDATION")
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

    print("  === Random Forest ===")
    print(f"  {'Fold':<10} {'Accuracy':>8} {'Precision':>10} {'Recall':>9} {'F1':>8} {'ROC-AUC':>9} {'Time':>8}")
    separator("-")
    rf_accs, rf_f1s, rf_aucs = [], [], []
    for fold, (tr_idx, va_idx) in enumerate(skf.split(X_train_sc, y_train), 1):
        t_f = time.time()
        rf = RandomForestClassifier(n_estimators=200, max_depth=8, min_samples_leaf=5,
                                     class_weight="balanced", random_state=42, n_jobs=-1)
        rf.fit(X_train_sc[tr_idx], y_train[tr_idx])
        y_pred = rf.predict(X_train_sc[va_idx])
        y_proba = rf.predict_proba(X_train_sc[va_idx])[:, 1]
        acc  = accuracy_score(y_train[va_idx], y_pred)
        prec = precision_score(y_train[va_idx], y_pred, zero_division=0)
        rec  = recall_score(y_train[va_idx], y_pred, zero_division=0)
        f1   = f1_score(y_train[va_idx], y_pred, zero_division=0)
        auc  = roc_auc_score(y_train[va_idx], y_proba)
        rf_accs.append(acc); rf_f1s.append(f1); rf_aucs.append(auc)
        print_metrics_row(f"  Fold {fold}", acc, prec, rec, f1, auc, time.time()-t_f)
    separator("-")
    print_metrics_row("  MEAN", np.mean(rf_accs), 0, 0, np.mean(rf_f1s), np.mean(rf_aucs), 0)
    print_metrics_row("  STD ", np.std(rf_accs),  0, 0, np.std(rf_f1s),  np.std(rf_aucs),  0)

    print()
    print("  === XGBoost ===")
    print(f"  {'Fold':<10} {'Accuracy':>8} {'Precision':>10} {'Recall':>9} {'F1':>8} {'ROC-AUC':>9} {'Time':>8}")
    separator("-")
    xgb_accs, xgb_f1s, xgb_aucs = [], [], []
    for fold, (tr_idx, va_idx) in enumerate(skf.split(X_train_sc, y_train), 1):
        t_f = time.time()
        xgb = XGBClassifier(n_estimators=300, max_depth=6, learning_rate=0.1,
                             subsample=0.8, colsample_bytree=0.8,
                             eval_metric="logloss", random_state=42, verbosity=0)
        xgb.fit(X_train_sc[tr_idx], y_train[tr_idx],
                eval_set=[(X_train_sc[va_idx], y_train[va_idx])],
                verbose=False)
        y_pred = xgb.predict(X_train_sc[va_idx])
        y_proba = xgb.predict_proba(X_train_sc[va_idx])[:, 1]
        acc  = accuracy_score(y_train[va_idx], y_pred)
        prec = precision_score(y_train[va_idx], y_pred, zero_division=0)
        rec  = recall_score(y_train[va_idx], y_pred, zero_division=0)
        f1   = f1_score(y_train[va_idx], y_pred, zero_division=0)
        auc  = roc_auc_score(y_train[va_idx], y_proba)
        xgb_accs.append(acc); xgb_f1s.append(f1); xgb_aucs.append(auc)
        print_metrics_row(f"  Fold {fold}", acc, prec, rec, f1, auc, time.time()-t_f)
    separator("-")
    print_metrics_row("  MEAN", np.mean(xgb_accs), 0, 0, np.mean(xgb_f1s), np.mean(xgb_aucs), 0)
    print_metrics_row("  STD ", np.std(xgb_accs),  0, 0, np.std(xgb_f1s),  np.std(xgb_aucs),  0)

    # -------------------------------------------------------------------------
    section("STEP 4 — TRAIN FINAL XGBOOST MODEL (VERBOSE BOOSTING LOG)")
    print("  Training XGBoost on full training set with eval log every 50 rounds...\n")
    final_xgb = XGBClassifier(
        n_estimators=300,
        max_depth=6,
        learning_rate=0.1,
        subsample=0.8,
        colsample_bytree=0.8,
        eval_metric="logloss",
        random_state=42,
        verbosity=1,
    )
    t_final = time.time()
    final_xgb.fit(
        X_train_sc, y_train,
        eval_set=[(X_train_sc, y_train), (X_test_sc, y_test)],
        verbose=50,         # ← prints every 50th boosting round
    )
    print(f"\n  Final XGBoost training time : {time.time()-t_final:.2f}s")
    print(f"  Trees trained               : {final_xgb.get_booster().num_boosted_rounds()} (all rounds — no early stopping)")

    # -------------------------------------------------------------------------
    section("STEP 5 — PARAMETER COUNT")
    n_estimators = final_xgb.n_estimators
    max_depth = final_xgb.max_depth
    # Estimate: each tree has at most 2^depth - 1 nodes, each node stores
    # feature_index + threshold + gain + leaf_weight = ~4 values
    max_nodes = (2 ** max_depth) - 1
    estimated_params = n_estimators * max_nodes * 4

    print(f"  XGBoost n_estimators (trees)         : {n_estimators}")
    print(f"  XGBoost max_depth                    : {max_depth}")
    print(f"  Max nodes per tree                   : {max_nodes}")
    print(f"  Estimated parameter slots            : {n_estimators} × {max_nodes} × 4 = {estimated_params:,}")
    print(f"  Input features                       : {len(FEATURE_NAMES)}")
    print(f"  Feature names                        :")
    for i, f in enumerate(FEATURE_NAMES, 1):
        print(f"    {i:>2}. {f}")

    print()
    print("  Random Forest comparison (200 trees):")
    rf_final = RandomForestClassifier(n_estimators=200, max_depth=8, min_samples_leaf=5,
                                       class_weight="balanced", random_state=42, n_jobs=-1)
    rf_final.fit(X_train_sc, y_train)
    total_nodes_rf = sum(t.tree_.node_count for t in rf_final.estimators_)
    print(f"    n_estimators                       : 200")
    print(f"    max_depth                          : 8")
    print(f"    Total nodes across all trees       : {total_nodes_rf:,}")
    print(f"    Estimated RF parameters            : {total_nodes_rf * 3:,}  (node × 3 values)")

    # -------------------------------------------------------------------------
    section("STEP 6 — HOLD-OUT TEST SET EVALUATION")
    y_pred_xgb  = final_xgb.predict(X_test_sc)
    y_proba_xgb = final_xgb.predict_proba(X_test_sc)[:, 1]
    y_pred_rf   = rf_final.predict(X_test_sc)
    y_proba_rf  = rf_final.predict_proba(X_test_sc)[:, 1]

    print("  XGBoost — Test Set Results:")
    print(f"    Accuracy   : {accuracy_score(y_test, y_pred_xgb):.4f}")
    print(f"    Precision  : {precision_score(y_test, y_pred_xgb):.4f}")
    print(f"    Recall     : {recall_score(y_test, y_pred_xgb):.4f}")
    print(f"    F1-Score   : {f1_score(y_test, y_pred_xgb):.4f}")
    print(f"    ROC-AUC    : {roc_auc_score(y_test, y_proba_xgb):.4f}")

    print("\n  Random Forest — Test Set Results:")
    print(f"    Accuracy   : {accuracy_score(y_test, y_pred_rf):.4f}")
    print(f"    Precision  : {precision_score(y_test, y_pred_rf):.4f}")
    print(f"    Recall     : {recall_score(y_test, y_pred_rf):.4f}")
    print(f"    F1-Score   : {f1_score(y_test, y_pred_rf):.4f}")
    print(f"    ROC-AUC    : {roc_auc_score(y_test, y_proba_rf):.4f}")

    print("\n  Confusion Matrix (XGBoost):")
    cm = confusion_matrix(y_test, y_pred_xgb)
    print(f"                     Pred=0  Pred=1")
    print(f"    Actual=0 (No)    {cm[0,0]:>6}  {cm[0,1]:>6}")
    print(f"    Actual=1 (Yes)   {cm[1,0]:>6}  {cm[1,1]:>6}")

    print("\n  Classification Report (XGBoost):")
    report = classification_report(y_test, y_pred_xgb,
                                    target_names=["No Opportunity", "Opportunity"])
    for line in report.strip().split("\n"):
        print(f"    {line}")

    # -------------------------------------------------------------------------
    section("STEP 7 — FEATURE IMPORTANCES (XGBoost)")
    importances = final_xgb.feature_importances_
    imp_df = pd.DataFrame({"feature": FEATURE_NAMES, "importance": importances})
    imp_df = imp_df.sort_values("importance", ascending=False)
    print(f"  {'Rank':<6} {'Feature':<25} {'Importance':>12} {'Bar'}")
    separator("-")
    for rank, (_, row) in enumerate(imp_df.iterrows(), 1):
        bar = "█" * int(row["importance"] * 60)
        print(f"  {rank:<6} {row['feature']:<25} {row['importance']:>12.4f}  {bar}")

    # -------------------------------------------------------------------------
    section("STEP 8 — SAVE MODEL")
    predictor = RankingOpportunityPredictor(model_type="xgboost")
    predictor.fit(X_train, y_train)
    predictor.save(SAVE_PATH)
    size_kb = os.path.getsize(SAVE_PATH) / 1024
    print(f"  Saved to  : {SAVE_PATH}")
    print(f"  File size : {size_kb:.1f} KB")

    # -------------------------------------------------------------------------
    header("TRAINING COMPLETE — RANKING OPPORTUNITY PREDICTOR")
    print(f"  Training samples                : {len(X_train):,}")
    print(f"  Test samples                    : {len(X_test):,}")
    print(f"  Features trained on             : {len(FEATURE_NAMES)}")
    print(f"  XGBoost n_estimators (trees)    : {n_estimators}")
    print(f"  XGBoost estimated parameters    : ~{estimated_params:,}")
    print(f"  RF total nodes                  : {total_nodes_rf:,}")
    print(f"  RF estimated parameters         : ~{total_nodes_rf * 3:,}")
    print()
    print(f"  FINAL RESULTS (XGBoost, test set):")
    print(f"    CV Accuracy (mean)            : {np.mean(xgb_accs):.4f}")
    print(f"    CV F1-Score (mean)            : {np.mean(xgb_f1s):.4f}")
    print(f"    CV ROC-AUC (mean)             : {np.mean(xgb_aucs):.4f}")
    print(f"    Test ROC-AUC                  : {roc_auc_score(y_test, y_proba_xgb):.4f}")
    print(f"    Model saved                   : {SAVE_PATH}")
    print()


if __name__ == "__main__":
    main()
