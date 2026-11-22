#!/usr/bin/env python3.11
"""
=============================================================================
 TRAIN — Ranking Opportunity Predictor (REAL DATA VERSION)
 RankSleuth / RankScope ML Pipeline
=============================================================================

 Primary data : searchstudies/SEO-Data-Dive-Data-Challenge-2025 (87,201 real rows)
 Fallback     : Synthetic dataset (ml/data/dataset.py) when real data unavailable
 Policy       : Synthetic and real data are NEVER mixed in the same train/test run.
                Performance on synthetic test sets is NOT reported as real-world accuracy.

 Models       : XGBoost (primary) + Random Forest (baseline comparison)
 Features     : 9 features mapped from real SEO-Data-Dive columns
 Eval         : Stratified 5-Fold CV + hold-out test set (real data only)

 Run from your terminal:
   cd /Users/sarthakjain/RankSleuth
   python3.11 ml/train_opportunity_predictor_real.py

 Output:
   - Full dataset provenance report
   - 5-fold CV table (accuracy, precision, recall, F1, ROC-AUC)
   - XGBoost boosting log (every 50 rounds)
   - Feature importance ranking
   - Confusion matrix + classification report
   - Explicit warning if synthetic data is being used as fallback
   - Saved model: ml/saved_models/opportunity_predictor_real.joblib
   - Saved record: ml/data/catalog.json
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
    accuracy_score, f1_score, roc_auc_score,
    precision_score, recall_score
)
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestClassifier
from xgboost import XGBClassifier

SAVE_PATH = "ml/saved_models/opportunity_predictor_real.joblib"
os.makedirs("ml/saved_models", exist_ok=True)

# Features available from the SEO-Data-Dive adapter
REAL_FEATURE_COLS = [
    "current_position",
    "keyword_difficulty",
    "content_length",
    "backlinks",
    "page_speed_score",
    "keyword_length",
    "https_flag",
    "has_canonical",
    "has_sitemap",
    "ctr",
]


def separator(char="─", width=72):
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

def print_metrics_row(label, acc, prec, rec, f1, auc, t):
    print(f"  {label:<10} {acc:>8.4f} {prec:>10.4f} {rec:>9.4f} {f1:>8.4f} {auc:>9.4f} {t:>7.2f}s")


def main():
    header("RANKSLEUTH ML — OPPORTUNITY PREDICTOR TRAINING (REAL DATA)")
    print(f"  Python    : {sys.version.split()[0]}")
    print(f"  Timestamp : {time.strftime('%Y-%m-%d %H:%M:%S')}")

    # -------------------------------------------------------------------------
    section("STEP 1 — LOAD REAL DATASET (SEO-Data-Dive-2025)")
    print("  Attempting to load searchstudies/SEO-Data-Dive-Data-Challenge-2025 ...")
    print("  This dataset has 87,201 rows from real SERP observations.\n")

    using_real = False
    df = None
    record = None

    try:
        from ml.data.adapters.seo_data_dive import load_for_opportunity_predictor
        t0 = time.time()
        df, record = load_for_opportunity_predictor(record_provenance=True)
        using_real = True
        print(f"  ✅ REAL DATA loaded: {len(df):,} rows in {time.time()-t0:.1f}s")
    except Exception as e:
        print(f"  ⚠️  Real data unavailable: {e}")
        print("  Falling back to SYNTHETIC dataset.")
        print()
        print("  " + "!" * 68)
        print("  !  SYNTHETIC FALLBACK ACTIVE                                     !")
        print("  !  Performance metrics in this run are NOT real-world accuracy.  !")
        print("  !  Do NOT report these numbers as production model performance.  !")
        print("  " + "!" * 68)

    if using_real:
        # --- Provenance report ---
        section("STEP 2 — DATASET PROVENANCE REPORT")
        print(f"  Dataset          : {record.display_name}")
        print(f"  Source           : {record.source_url}")
        print(f"  License          : {record.license}")
        print(f"  Is synthetic     : {record.is_synthetic}")
        print(f"  Download date    : {record.download_date}")
        print(f"  Original rows    : {record.n_rows_original:,}")
        print(f"  Rows after clean : {record.n_rows_after_clean:,}")
        print(f"  Target model     : {record.target_model}")
        print(f"\n  Preprocessing steps:")
        for step in record.preprocessing_steps:
            print(f"    • {step}")
        print(f"\n  Opportunity rate : {record.statistics.get('opportunity_rate_pct', 'N/A')}%")
        print(f"  Opportunity=1    : {record.statistics.get('n_opportunity', 'N/A'):,}")
        print(f"  Opportunity=0    : {record.statistics.get('n_no_opportunity', 'N/A'):,}")
        print(f"\n  ⚠️  LIMITATIONS:")
        for line in record.limitations.split(". "):
            if line.strip():
                print(f"    • {line.strip()}.")

        feature_cols = REAL_FEATURE_COLS
    else:
        # Synthetic fallback
        section("STEP 2 — SYNTHETIC DATASET GENERATION (FALLBACK)")
        from ml.data.dataset import generate_opportunity_dataset
        from ml.opportunity.predictor import FEATURE_NAMES
        df = generate_opportunity_dataset(n_samples=2000)
        df["_data_source"] = "synthetic"
        feature_cols = FEATURE_NAMES
        print(f"  Generated {len(df):,} synthetic samples")
        print(f"  ⚠️  DATA SOURCE: SYNTHETIC — results not real-world accuracy")

    # -------------------------------------------------------------------------
    section("STEP 3 — FEATURE MATRIX")
    available_features = [c for c in feature_cols if c in df.columns]
    missing_features   = [c for c in feature_cols if c not in df.columns]

    print(f"  Features used ({len(available_features)}):")
    for i, f in enumerate(available_features, 1):
        series = df[f]
        print(f"    {i:>2}. {f:<30} mean={series.mean():>8.2f}  std={series.std():>8.2f}  "
              f"nulls={series.isnull().sum():>5}")

    if missing_features:
        print(f"\n  Features excluded (not in dataset): {missing_features}")

    X_all = df[available_features].fillna(0).values
    y_all = df["is_opportunity"].values
    n_pos = int(y_all.sum())
    n_neg = int((1-y_all).sum())
    data_source_label = "REAL" if using_real else "SYNTHETIC"
    print(f"\n  Data source      : {data_source_label}")
    print(f"  Total samples    : {len(X_all):,}")
    print(f"  Positive (opp=1) : {n_pos:,} ({100*n_pos/len(X_all):.1f}%)")
    print(f"  Negative (opp=0) : {n_neg:,} ({100*n_neg/len(X_all):.1f}%)")
    print(f"  Class imbalance  : 1:{n_neg//max(1,n_pos):.1f}")

    # -------------------------------------------------------------------------
    section("STEP 4 — TRAIN / TEST SPLIT")
    X_train, X_test, y_train, y_test = train_test_split(
        X_all, y_all, test_size=0.20, random_state=42, stratify=y_all
    )
    scaler = StandardScaler()
    X_train_sc = scaler.fit_transform(X_train)
    X_test_sc  = scaler.transform(X_test)
    print(f"  Train size : {len(X_train):,} ({100*len(X_train)/len(X_all):.0f}%)")
    print(f"  Test size  : {len(X_test):,}  ({100*len(X_test)/len(X_all):.0f}%)")
    print(f"  Scaler     : StandardScaler (fit on train only — no data leakage)")

    # -------------------------------------------------------------------------
    section("STEP 5 — STRATIFIED 5-FOLD CROSS-VALIDATION")
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

    print("  === Random Forest (n_estimators=200, max_depth=8) ===")
    print(f"  {'Fold':<10} {'Accuracy':>8} {'Precision':>10} {'Recall':>9} {'F1':>8} {'ROC-AUC':>9} {'Time':>8}")
    separator("-")
    rf_accs, rf_f1s, rf_aucs = [], [], []
    for fold, (tr_i, va_i) in enumerate(skf.split(X_train_sc, y_train), 1):
        t_f = time.time()
        rf = RandomForestClassifier(n_estimators=200, max_depth=8, min_samples_leaf=5,
                                     class_weight="balanced", random_state=42, n_jobs=-1)
        rf.fit(X_train_sc[tr_i], y_train[tr_i])
        yp  = rf.predict(X_train_sc[va_i])
        ypr = rf.predict_proba(X_train_sc[va_i])[:, 1]
        a = accuracy_score(y_train[va_i], yp)
        p = precision_score(y_train[va_i], yp, zero_division=0)
        r = recall_score(y_train[va_i], yp, zero_division=0)
        f = f1_score(y_train[va_i], yp, zero_division=0)
        u = roc_auc_score(y_train[va_i], ypr)
        rf_accs.append(a); rf_f1s.append(f); rf_aucs.append(u)
        print_metrics_row(f"  Fold {fold}", a, p, r, f, u, time.time()-t_f)
    separator("-")
    print_metrics_row("  MEAN", np.mean(rf_accs), 0, 0, np.mean(rf_f1s), np.mean(rf_aucs), 0)
    print_metrics_row("  STD ", np.std(rf_accs),  0, 0, np.std(rf_f1s),  np.std(rf_aucs),  0)

    print()
    print("  === XGBoost (n_estimators=300, max_depth=6, lr=0.1) ===")
    print(f"  {'Fold':<10} {'Accuracy':>8} {'Precision':>10} {'Recall':>9} {'F1':>8} {'ROC-AUC':>9} {'Time':>8}")
    separator("-")
    xgb_accs, xgb_f1s, xgb_aucs = [], [], []
    for fold, (tr_i, va_i) in enumerate(skf.split(X_train_sc, y_train), 1):
        t_f = time.time()
        xgb = XGBClassifier(n_estimators=300, max_depth=6, learning_rate=0.1,
                             subsample=0.8, colsample_bytree=0.8, scale_pos_weight=n_neg/max(1,n_pos),
                             eval_metric="logloss", random_state=42, verbosity=0)
        xgb.fit(X_train_sc[tr_i], y_train[tr_i],
                eval_set=[(X_train_sc[va_i], y_train[va_i])], verbose=False)
        yp  = xgb.predict(X_train_sc[va_i])
        ypr = xgb.predict_proba(X_train_sc[va_i])[:, 1]
        a = accuracy_score(y_train[va_i], yp)
        p = precision_score(y_train[va_i], yp, zero_division=0)
        r = recall_score(y_train[va_i], yp, zero_division=0)
        f = f1_score(y_train[va_i], yp, zero_division=0)
        u = roc_auc_score(y_train[va_i], ypr)
        xgb_accs.append(a); xgb_f1s.append(f); xgb_aucs.append(u)
        print_metrics_row(f"  Fold {fold}", a, p, r, f, u, time.time()-t_f)
    separator("-")
    print_metrics_row("  MEAN", np.mean(xgb_accs), 0, 0, np.mean(xgb_f1s), np.mean(xgb_aucs), 0)
    print_metrics_row("  STD ", np.std(xgb_accs),  0, 0, np.std(xgb_f1s),  np.std(xgb_aucs),  0)

    # -------------------------------------------------------------------------
    section("STEP 6 — TRAIN FINAL XGBOOST (VERBOSE BOOSTING LOG)")
    print("  Training on full training set. Verbose: every 50 boosting rounds.\n")
    final_xgb = XGBClassifier(
        n_estimators=300, max_depth=6, learning_rate=0.1,
        subsample=0.8, colsample_bytree=0.8,
        scale_pos_weight=n_neg/max(1,n_pos),
        eval_metric="logloss", random_state=42, verbosity=1,
    )
    t_final = time.time()
    final_xgb.fit(
        X_train_sc, y_train,
        eval_set=[(X_train_sc, y_train), (X_test_sc, y_test)],
        verbose=50,
    )
    print(f"\n  Training time       : {time.time()-t_final:.2f}s")
    # best_iteration is only set when early_stopping_rounds is used;
    # we trained all 300 rounds so report n_estimators directly.
    actual_trees = final_xgb.get_booster().num_boosted_rounds()
    print(f"  Trees trained       : {actual_trees} (all rounds — no early stopping)")

    # -------------------------------------------------------------------------
    section("STEP 7 — PARAMETER COUNT")
    n_est   = final_xgb.n_estimators
    max_d   = final_xgb.max_depth
    max_nds = (2 ** max_d) - 1
    est_params = n_est * max_nds * 4
    n_feat  = len(available_features)
    print(f"  XGBoost n_estimators (trees)     : {n_est}")
    print(f"  XGBoost max_depth                : {max_d}")
    print(f"  Max nodes per tree               : {max_nds}")
    print(f"  Estimated parameters             : {n_est} × {max_nds} nodes × 4 = {est_params:,}")
    print(f"  Input feature count              : {n_feat}")
    print(f"  Feature names used               :")
    for i, f in enumerate(available_features, 1):
        print(f"    {i:>2}. {f}")

    # -------------------------------------------------------------------------
    section("STEP 8 — HOLD-OUT TEST EVALUATION")
    rf_final = RandomForestClassifier(n_estimators=200, max_depth=8, min_samples_leaf=5,
                                       class_weight="balanced", random_state=42, n_jobs=-1)
    rf_final.fit(X_train_sc, y_train)

    yp_xgb  = final_xgb.predict(X_test_sc)
    ypr_xgb = final_xgb.predict_proba(X_test_sc)[:, 1]
    yp_rf   = rf_final.predict(X_test_sc)
    ypr_rf  = rf_final.predict_proba(X_test_sc)[:, 1]

    xgb_auc_test = roc_auc_score(y_test, ypr_xgb)
    rf_auc_test  = roc_auc_score(y_test, ypr_rf)

    print(f"  Test data source  : {data_source_label}")
    if not using_real:
        print(f"  ⚠️  SYNTHETIC TEST SET — do NOT report as real-world accuracy")
    print()
    print(f"  {'Model':<18} {'Accuracy':>8} {'Precision':>10} {'Recall':>9} {'F1':>8} {'ROC-AUC':>9}")
    separator("-")
    print(f"  {'XGBoost':<18} {accuracy_score(y_test,yp_xgb):>8.4f} "
          f"{precision_score(y_test,yp_xgb,zero_division=0):>10.4f} "
          f"{recall_score(y_test,yp_xgb,zero_division=0):>9.4f} "
          f"{f1_score(y_test,yp_xgb,zero_division=0):>8.4f} {xgb_auc_test:>9.4f}")
    print(f"  {'Random Forest':<18} {accuracy_score(y_test,yp_rf):>8.4f} "
          f"{precision_score(y_test,yp_rf,zero_division=0):>10.4f} "
          f"{recall_score(y_test,yp_rf,zero_division=0):>9.4f} "
          f"{f1_score(y_test,yp_rf,zero_division=0):>8.4f} {rf_auc_test:>9.4f}")

    print("\n  Confusion Matrix (XGBoost):")
    cm = confusion_matrix(y_test, yp_xgb)
    print(f"                      Pred=0   Pred=1")
    print(f"    Actual=0 (No)    {cm[0,0]:>6}   {cm[0,1]:>6}")
    print(f"    Actual=1 (Yes)   {cm[1,0]:>6}   {cm[1,1]:>6}")

    print("\n  Classification Report (XGBoost):")
    rpt = classification_report(y_test, yp_xgb, target_names=["No Opp", "Opportunity"])
    for line in rpt.strip().split("\n"):
        print(f"    {line}")

    # -------------------------------------------------------------------------
    section("STEP 9 — FEATURE IMPORTANCES")
    imps = final_xgb.feature_importances_
    imp_df = pd.DataFrame({"feature": available_features, "importance": imps})
    imp_df = imp_df.sort_values("importance", ascending=False)
    print(f"  {'Rank':<6} {'Feature':<30} {'Importance':>12} Bar")
    separator("-")
    for rank, (_, row) in enumerate(imp_df.iterrows(), 1):
        bar = "█" * int(row["importance"] * 60)
        print(f"  {rank:<6} {row['feature']:<30} {row['importance']:>12.4f}  {bar}")

    # -------------------------------------------------------------------------
    section("STEP 10 — SAVE MODEL")
    import joblib
    joblib.dump({"model": final_xgb, "scaler": scaler,
                 "feature_cols": available_features,
                 "data_source": data_source_label,
                 "model_type": "xgboost"}, SAVE_PATH)
    size_kb = os.path.getsize(SAVE_PATH) / 1024
    print(f"  Saved to  : {SAVE_PATH}")
    print(f"  File size : {size_kb:.1f} KB")

    # -------------------------------------------------------------------------
    header("TRAINING COMPLETE — OPPORTUNITY PREDICTOR (REAL DATA)")
    print(f"  Data source                     : {data_source_label}")
    if not using_real:
        print(f"  ⚠️  SYNTHETIC FALLBACK WAS USED — not real-world accuracy")
    print(f"  Training samples                : {len(X_train):,}")
    print(f"  Test samples                    : {len(X_test):,}")
    print(f"  Features                        : {n_feat}")
    print(f"  XGBoost n_estimators            : {n_est}")
    print(f"  XGBoost estimated parameters    : ~{est_params:,}")
    print(f"  CV Accuracy (mean, XGBoost)     : {np.mean(xgb_accs):.4f} ± {np.std(xgb_accs):.4f}")
    print(f"  CV F1-Score (mean, XGBoost)     : {np.mean(xgb_f1s):.4f} ± {np.std(xgb_f1s):.4f}")
    print(f"  CV ROC-AUC (mean, XGBoost)      : {np.mean(xgb_aucs):.4f} ± {np.std(xgb_aucs):.4f}")
    print(f"  Test ROC-AUC (XGBoost)          : {xgb_auc_test:.4f}  [{data_source_label}]")
    print(f"  Test ROC-AUC (Random Forest)    : {rf_auc_test:.4f}  [{data_source_label}]")
    print(f"  Model saved                     : {SAVE_PATH}")
    print()


if __name__ == "__main__":
    main()
