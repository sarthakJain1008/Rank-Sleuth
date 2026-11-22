#!/usr/bin/env python3.11
"""
=============================================================================
 TRAIN — Opportunity Predictor (LEAKAGE-FREE VERSION)
 RankSleuth / RankScope ML Pipeline

 Leakage audit: ml/train_opportunity_predictor_real.py REMOVED
   - current_position  (direct: encodes target rule position 4–20)
   - ctr               (indirect: deterministic function of current_position)

 Target (leakage-free):
   seo_classification ∈ {probably_optimized, most_probably_optimized} → 1
   i.e., "is this page well-optimised enough to be a ranking opportunity?"
   NO position range encoded in target.

 Features (8 — all leakage-free):
   keyword_difficulty, content_length, backlinks, page_speed_score,
   keyword_length, https_flag, has_canonical, has_sitemap

 Baselines reported:
   1. Rule-based: predict=1 if keyword_difficulty < 50
   2. Majority class: always predict the dominant class

 Evaluation:
   Stratified 5-Fold CV + hold-out test
   Metrics: Accuracy, Precision, Recall, F1, ROC-AUC, PR-AUC, Confusion Matrix

 Run:
   cd /Users/sarthakjain/RankSleuth
   python3.11 ml/train_opportunity_predictor_leakage_free.py
=============================================================================
"""

import sys, os, time, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedKFold, train_test_split
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score,
    f1_score, roc_auc_score, average_precision_score,
    confusion_matrix, classification_report,
)
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestClassifier
from xgboost import XGBClassifier
import joblib

os.makedirs("ml/saved_models", exist_ok=True)
SAVE_PATH_XGB = "ml/saved_models/opportunity_predictor_leakage_free_xgb.joblib"
SAVE_PATH_RF  = "ml/saved_models/opportunity_predictor_leakage_free_rf.joblib"

# ── Leakage-free feature set ──────────────────────────────────────────────────
# current_position and ctr are EXCLUDED (they leak the target)
SAFE_FEATURES = [
    "keyword_difficulty",   # 100 - keyword_optimization_score
    "content_length",       # content_length_score (0–100)
    "backlinks",            # internal_link_count (proxy)
    "page_speed_score",     # 100 - loading_time (inverted, 0–100)
    "keyword_length",       # number of words in query
    "https_flag",           # 1 = HTTPS, 0 = HTTP
    "has_canonical",        # canonical tag present
    "has_sitemap",          # in sitemap
]

LEAKED_FEATURES = ["current_position", "ctr"]


def sep(c="─", w=72): print(c * w)
def header(t): sep("═"); print(f"  {t}"); sep("═")
def section(t): print(); sep(); print(f"  {t}"); sep()


def rule_based_baseline(X_df):
    """
    Naive rule: predict opportunity if keyword_difficulty < 50
    (page has decent optimisation potential). No ML used.
    """
    return (X_df["keyword_difficulty"] < 50).astype(int).values


def majority_baseline(y_train, n_test):
    majority = int(np.bincount(y_train).argmax())
    return np.full(n_test, majority)


def print_row(label, acc, prec, rec, f1, auc, prauc, t=None):
    t_str = f"{t:>7.2f}s" if t is not None else "       —"
    print(f"  {label:<22} {acc:>8.4f} {prec:>10.4f} {rec:>9.4f} "
          f"{f1:>8.4f} {auc:>9.4f} {prauc:>8.4f} {t_str}")


def main():
    header("RANKSLEUTH ML — OPPORTUNITY PREDICTOR (LEAKAGE-FREE)")
    print(f"  Python    : {sys.version.split()[0]}")
    print(f"  Timestamp : {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    print("  ⚠️  LEAKAGE AUDIT APPLIED:")
    print("     Removed: current_position (encodes target rule directly)")
    print("     Removed: ctr (deterministic function of current_position)")
    print("     Full audit: docs/ML_LEAKAGE_AUDIT.md")

    # ── Load dataset ──────────────────────────────────────────────────────────
    section("STEP 1 — LOAD REAL DATASET (SEO-Data-Dive-2025)")
    print("  Loading searchstudies/SEO-Data-Dive-Data-Challenge-2025 ...")

    using_real = False
    df = None

    try:
        t0 = time.time()
        from ml.data.adapters.seo_data_dive import load_seo_data_dive
        df, record = load_seo_data_dive()
        print(f"  ✅ REAL DATA loaded: {len(df):,} rows in {time.time()-t0:.1f}s")
        using_real = True
    except Exception as e:
        print(f"  ⚠️  Real data unavailable: {e}")
        print("  Falling back to synthetic data.")

    if not using_real:
        from ml.data.dataset import generate_opportunity_dataset
        df = generate_opportunity_dataset(n_samples=5000)
        print(f"  ⚠️  SYNTHETIC DATA — {len(df):,} rows. NOT real-world accuracy.")

    # ── Leakage-free target ───────────────────────────────────────────────────
    section("STEP 2 — LEAKAGE-FREE TARGET DEFINITION")
    print()
    print("  OLD (leaked) target:")
    print("    is_opportunity = (position >= 4) AND (position <= 20) AND seo_optimised")
    print("    Problem: 'position' is in the feature matrix → model learns position rule")
    print()
    print("  NEW (leakage-free) target:")
    print("    is_optimised = seo_classification ∈ {probably_optimized,")
    print("                    most_probably_optimized}")
    print("    'Is this page well-optimised enough to be a ranking opportunity?'")
    print("    Position range NOT encoded in target.")
    print()

    if using_real:
        # Re-derive leakage-free target from the real df
        from ml.data.adapters.seo_data_dive import SEO_CLASS_MAP, HF_PATH
        from ml.data.ingestion import DatasetIngestion

        df_raw = DatasetIngestion.load_hf_dataset(HF_PATH, split="train")
        from ml.data.adapters.seo_data_dive import REQUIRED_COLS
        available = [c for c in REQUIRED_COLS if c in df_raw.columns]
        df_raw = df_raw[available].copy()
        df_raw["seo_score"] = pd.to_numeric(df_raw.get("seo_score", 0), errors="coerce")
        df_raw = df_raw.dropna(subset=["position", "query"])
        # Clip loading_time
        from ml.data.ingestion import DatasetIngestion as DI
        df_raw = DI.clip_outliers(df_raw, "loading_time", 0.5, 99.5)
        df_raw["loading_time"] = df_raw["loading_time"].clip(lower=0)
        # Remove duplicates
        df_raw, _ = DI.remove_duplicates(df_raw, subset=["query", "url"])

        X_df = pd.DataFrame()
        X_df["keyword_difficulty"] = (100 - df_raw["keyword_optimization_score"].fillna(50)).clip(0, 100)
        X_df["content_length"]     = df_raw["content_length_score"].fillna(50)
        X_df["backlinks"]          = df_raw["internal_link_count"].fillna(0)
        X_df["page_speed_score"]   = (100 - df_raw["loading_time"].fillna(2).clip(0, 10) * 10).clip(0, 100)
        X_df["keyword_length"]     = df_raw["query"].fillna("").apply(lambda q: len(str(q).split()))
        X_df["https_flag"]         = df_raw["https"].fillna(False).astype(int)
        X_df["has_canonical"]      = df_raw["canonical"].fillna(0).astype(int)
        X_df["has_sitemap"]        = df_raw["sitemap"].fillna(0).astype(int)

        seo_class_numeric = df_raw["seo_classification"].map(SEO_CLASS_MAP).fillna(0)
        y = (seo_class_numeric == 1).astype(int)
        data_label = "REAL (SEO-Data-Dive-2025, Bing SERP)"
    else:
        X_df = df[[f for f in SAFE_FEATURES if f in df.columns]].fillna(0)
        y    = df["is_opportunity"] if "is_opportunity" in df.columns else (df.get("keyword_difficulty", 50) < 50).astype(int)
        data_label = "SYNTHETIC (fallback)"

    n_pos = int(y.sum()); n_neg = len(y) - n_pos
    print(f"  Dataset source    : {data_label}")
    print(f"  Total rows        : {len(X_df):,}")
    print(f"  Positive (opp=1)  : {n_pos:,}  ({100*n_pos/len(y):.1f}%)")
    print(f"  Negative (opp=0)  : {n_neg:,}  ({100*n_neg/len(y):.1f}%)")

    # ── Feature matrix ────────────────────────────────────────────────────────
    section("STEP 3 — LEAKAGE-FREE FEATURE MATRIX")
    available_features = [f for f in SAFE_FEATURES if f in X_df.columns]
    X = X_df[available_features].values
    y = y.values

    print(f"  Features used ({len(available_features)}) — current_position & ctr EXCLUDED:")
    print(f"  {'Feature':<30} {'Mean':>8} {'Std':>8} {'Min':>8} {'Max':>8}")
    sep("-")
    for i, feat in enumerate(available_features):
        col = X_df[feat]
        print(f"  {feat:<30} {col.mean():>8.2f} {col.std():>8.2f} {col.min():>8.2f} {col.max():>8.2f}")

    if not using_real:
        print("\n  ⚠️  SYNTHETIC DATA — do NOT report these metrics as real-world accuracy.")

    # ── Train/test split ──────────────────────────────────────────────────────
    section("STEP 4 — TRAIN / TEST SPLIT")
    X_train, X_test, y_train, y_test, Xdf_train, Xdf_test = train_test_split(
        X, y, X_df[available_features], test_size=0.2, random_state=42, stratify=y
    )
    scaler = StandardScaler()
    X_train_sc = scaler.fit_transform(X_train)
    X_test_sc  = scaler.transform(X_test)

    print(f"  Train size : {len(X_train):,} (80%)")
    print(f"  Test size  : {len(X_test):,}  (20%)")
    print(f"  Scaler     : StandardScaler (fit on train only)")
    print(f"  Note       : No temporal split possible — dataset has no timestamp column.")
    print(f"               Group-by-query split not feasible — no domain column in schema.")

    # ── Baselines ─────────────────────────────────────────────────────────────
    section("STEP 5 — RULE-BASED BASELINES (no ML)")
    print(f"  {'Baseline':<22} {'Accuracy':>8} {'Precision':>10} {'Recall':>9} "
          f"{'F1':>8} {'ROC-AUC':>9} {'PR-AUC':>8}")
    sep("-")

    # Majority class
    maj_pred = majority_baseline(y_train, len(y_test))
    maj_acc  = accuracy_score(y_test, maj_pred)
    maj_prec = precision_score(y_test, maj_pred, zero_division=0)
    maj_rec  = recall_score(y_test, maj_pred, zero_division=0)
    maj_f1   = f1_score(y_test, maj_pred, zero_division=0)
    print(f"  {'Majority class':<22} {maj_acc:>8.4f} {maj_prec:>10.4f} {maj_rec:>9.4f} "
          f"{maj_f1:>8.4f}        —        —")

    # Rule: keyword_difficulty < 50
    rule_pred = rule_based_baseline(Xdf_test)
    rule_acc  = accuracy_score(y_test, rule_pred)
    rule_prec = precision_score(y_test, rule_pred, zero_division=0)
    rule_rec  = recall_score(y_test, rule_pred, zero_division=0)
    rule_f1   = f1_score(y_test, rule_pred, zero_division=0)
    try:
        rule_auc  = roc_auc_score(y_test, rule_pred)
        rule_prauc = average_precision_score(y_test, rule_pred)
    except Exception:
        rule_auc = rule_prauc = float("nan")
    print(f"  {'kw_diff < 50 rule':<22} {rule_acc:>8.4f} {rule_prec:>10.4f} {rule_rec:>9.4f} "
          f"{rule_f1:>8.4f} {rule_auc:>9.4f} {rule_prauc:>8.4f}")
    sep("-")
    print("  ML models must beat these baselines to demonstrate genuine learning.")

    # ── 5-Fold CV ─────────────────────────────────────────────────────────────
    section("STEP 6 — STRATIFIED 5-FOLD CROSS-VALIDATION")
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

    for model_name, ModelClass, kwargs in [
        ("Random Forest", RandomForestClassifier,
         dict(n_estimators=200, max_depth=8, min_samples_leaf=5,
              class_weight="balanced", random_state=42, n_jobs=-1)),
        ("XGBoost", XGBClassifier,
         dict(n_estimators=300, max_depth=6, learning_rate=0.1,
              subsample=0.8, colsample_bytree=0.8,
              scale_pos_weight=n_neg/max(1,n_pos),
              eval_metric="logloss", random_state=42, verbosity=0)),
    ]:
        print(f"\n  === {model_name} ===")
        print(f"  {'Fold':<10} {'Accuracy':>8} {'Precision':>10} {'Recall':>9} "
              f"{'F1':>8} {'ROC-AUC':>9} {'PR-AUC':>8} {'Time':>8}")
        sep("-")
        accs, f1s, aucs, praucs = [], [], [], []
        for fold, (tr_i, va_i) in enumerate(skf.split(X_train_sc, y_train), 1):
            t_f = time.time()
            m = ModelClass(**kwargs)
            if model_name == "XGBoost":
                m.fit(X_train_sc[tr_i], y_train[tr_i],
                      eval_set=[(X_train_sc[va_i], y_train[va_i])], verbose=False)
            else:
                m.fit(X_train_sc[tr_i], y_train[tr_i])
            yp   = m.predict(X_train_sc[va_i])
            ypr  = m.predict_proba(X_train_sc[va_i])[:, 1]
            a    = accuracy_score(y_train[va_i], yp)
            p    = precision_score(y_train[va_i], yp, zero_division=0)
            r    = recall_score(y_train[va_i], yp, zero_division=0)
            f    = f1_score(y_train[va_i], yp, zero_division=0)
            u    = roc_auc_score(y_train[va_i], ypr)
            pu   = average_precision_score(y_train[va_i], ypr)
            accs.append(a); f1s.append(f); aucs.append(u); praucs.append(pu)
            elapsed = time.time() - t_f
            print(f"  {'Fold '+str(fold):<10} {a:>8.4f} {p:>10.4f} {r:>9.4f} "
                  f"{f:>8.4f} {u:>9.4f} {pu:>8.4f} {elapsed:>7.2f}s")
        sep("-")
        print(f"  {'MEAN':<10} {np.mean(accs):>8.4f} {'—':>10} {'—':>9} "
              f"{np.mean(f1s):>8.4f} {np.mean(aucs):>9.4f} {np.mean(praucs):>8.4f}")
        print(f"  {'STD':<10} {np.std(accs):>8.4f} {'—':>10} {'—':>9} "
              f"{np.std(f1s):>8.4f} {np.std(aucs):>9.4f} {np.std(praucs):>8.4f}")

    # ── Train final models ────────────────────────────────────────────────────
    section("STEP 7 — TRAIN FINAL MODELS + VERBOSE XGBoost LOG")
    print("  Training on full training set. XGBoost eval every 50 rounds.\n")

    final_xgb = XGBClassifier(
        n_estimators=300, max_depth=6, learning_rate=0.1,
        subsample=0.8, colsample_bytree=0.8,
        scale_pos_weight=n_neg/max(1,n_pos),
        eval_metric="logloss", random_state=42, verbosity=1,
    )
    t0 = time.time()
    final_xgb.fit(X_train_sc, y_train,
                  eval_set=[(X_train_sc, y_train), (X_test_sc, y_test)], verbose=50)
    xgb_train_time = time.time() - t0
    actual_trees = final_xgb.get_booster().num_boosted_rounds()
    print(f"\n  XGBoost training time : {xgb_train_time:.2f}s")
    print(f"  Trees trained         : {actual_trees} (all rounds — no early stopping)")

    final_rf = RandomForestClassifier(n_estimators=200, max_depth=8, min_samples_leaf=5,
                                       class_weight="balanced", random_state=42, n_jobs=-1)
    t0 = time.time()
    final_rf.fit(X_train_sc, y_train)
    rf_train_time = time.time() - t0
    print(f"  RF training time      : {rf_train_time:.2f}s")

    # ── Parameter count ───────────────────────────────────────────────────────
    section("STEP 8 — PARAMETER COUNT")
    n_est = final_xgb.n_estimators; max_d = final_xgb.max_depth
    max_nds = (2**max_d) - 1
    print(f"  XGBoost n_estimators        : {n_est} trees")
    print(f"  XGBoost max_depth           : {max_d}")
    print(f"  Max nodes/tree              : {max_nds}")
    print(f"  Est. XGBoost parameters     : {n_est} × {max_nds} nodes × 4 = {n_est*max_nds*4:,}")
    print(f"  RF n_estimators             : 200 trees")
    print(f"  Input feature count         : {len(available_features)}")
    print(f"  Feature names               : {', '.join(available_features)}")
    print(f"  EXCLUDED (leaked)           : {', '.join(LEAKED_FEATURES)}")

    # ── Hold-out test evaluation ──────────────────────────────────────────────
    section("STEP 9 — HOLD-OUT TEST EVALUATION")
    if not using_real:
        print("  ⚠️  SYNTHETIC TEST SET — do NOT report as real-world accuracy.\n")
    else:
        print("  Data source: REAL (SEO-Data-Dive-2025, Bing SERP observations)\n")
        print("  Limitation: Rankings from Bing, not Google. Scores are platform-specific.\n")

    print(f"  {'Model':<22} {'Accuracy':>8} {'Precision':>10} {'Recall':>9} "
          f"{'F1':>8} {'ROC-AUC':>9} {'PR-AUC':>8}")
    sep("-")

    for label, model in [("XGBoost (leakage-free)", final_xgb), ("Random Forest (leak-free)", final_rf)]:
        yp  = model.predict(X_test_sc)
        ypr = model.predict_proba(X_test_sc)[:, 1]
        acc  = accuracy_score(y_test, yp)
        prec = precision_score(y_test, yp, zero_division=0)
        rec  = recall_score(y_test, yp, zero_division=0)
        f1   = f1_score(y_test, yp, zero_division=0)
        auc  = roc_auc_score(y_test, ypr)
        prauc = average_precision_score(y_test, ypr)
        print(f"  {label:<22} {acc:>8.4f} {prec:>10.4f} {rec:>9.4f} "
              f"{f1:>8.4f} {auc:>9.4f} {prauc:>8.4f}")

    sep("-")
    print(f"  {'Rule: kw_diff<50':<22} {rule_acc:>8.4f} {rule_prec:>10.4f} {rule_rec:>9.4f} "
          f"{rule_f1:>8.4f} {rule_auc:>9.4f} {rule_prauc:>8.4f}")
    print(f"  {'Majority class':<22} {maj_acc:>8.4f} {maj_prec:>10.4f} {maj_rec:>9.4f} "
          f"{maj_f1:>8.4f}        —        —")

    # Confusion matrix
    yp_xgb = final_xgb.predict(X_test_sc)
    cm = confusion_matrix(y_test, yp_xgb)
    print("\n  Confusion Matrix (XGBoost leakage-free):")
    print(f"                      Pred=0   Pred=1")
    print(f"    Actual=0 (No)    {cm[0,0]:>6}   {cm[0,1]:>6}")
    print(f"    Actual=1 (Yes)   {cm[1,0]:>6}   {cm[1,1]:>6}")

    print("\n  Classification Report (XGBoost leakage-free):")
    rpt = classification_report(y_test, yp_xgb, target_names=["Not Optimised", "Well Optimised"])
    for line in rpt.strip().split("\n"):
        print(f"    {line}")

    # ── Feature importances ───────────────────────────────────────────────────
    section("STEP 10 — FEATURE IMPORTANCES (XGBoost)")
    imps = final_xgb.feature_importances_
    idx  = np.argsort(imps)[::-1]
    print(f"  {'Rank':<6} {'Feature':<30} {'Importance':>12}")
    sep("-")
    for rank, i in enumerate(idx, 1):
        print(f"  {rank:<6} {available_features[i]:<30} {imps[i]:>12.4f}")

    # ── Leakage audit summary ─────────────────────────────────────────────────
    section("STEP 11 — LEAKAGE AUDIT SUMMARY")
    print("  FEATURES REMOVED (leaked):")
    print("    • current_position  → directly encodes target rule (position 4–20)")
    print("    • ctr               → deterministic function of current_position (Sistrix curve)")
    print()
    print("  TARGET CHANGED:")
    print("    • Old: (position>=4 AND position<=20 AND seo_class=optimised)")
    print("    • New: seo_class ∈ {probably_optimized, most_probably_optimized}")
    print("    • No position range encoded → no leakage from position feature")
    print()
    print("  TEMPORAL SPLIT: Not possible — dataset has no timestamp column.")
    print("  DOMAIN SPLIT  : Not possible — no domain column in SEO-Data-Dive schema.")
    print()
    print("  WHAT THIS MODEL PREDICTS:")
    print("    'Is this page well-optimised according to Bing SERP signals?'")
    print("    NOT: 'Will this page improve its Google ranking in 30 days'")
    print()
    print("  FOR GENUINE FUTURE PREDICTION:")
    print("    → Run daily SERP snapshots into ranking_history table")
    print("    → After 30 days: label = (position_T30 < position_T0)")
    print("    → Train on T0 features only")
    print("    → Full pipeline design: docs/ML_LEAKAGE_AUDIT.md")
    print()
    print("  Full audit report: docs/ML_LEAKAGE_AUDIT.md")

    # ── Save models ───────────────────────────────────────────────────────────
    section("STEP 12 — SAVE MODELS")
    joblib.dump({"model": final_xgb, "scaler": scaler, "features": available_features,
                 "version": "leakage_free_v1", "data_source": data_label,
                 "leaked_features_removed": LEAKED_FEATURES}, SAVE_PATH_XGB)
    joblib.dump({"model": final_rf, "scaler": scaler, "features": available_features,
                 "version": "leakage_free_v1", "data_source": data_label}, SAVE_PATH_RF)
    print(f"  XGBoost saved → {SAVE_PATH_XGB}")
    print(f"  RF saved      → {SAVE_PATH_RF}")
    print()
    print("  ✅ LEAKAGE-FREE TRAINING COMPLETE")
    print("     These models predict page optimisation quality, not future rankings.")
    print("     See docs/ML_LEAKAGE_AUDIT.md for full methodology and limitations.")


if __name__ == "__main__":
    main()
