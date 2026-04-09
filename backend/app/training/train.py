"""
Training script — optimised for large datasets (950k+ rows).
GridSearchCV runs on a 30k sample, best params then fit on full 200k cap.
"""
import os
import json
import logging
import warnings
import numpy as np
import joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split, GridSearchCV, StratifiedKFold
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score,
    f1_score, roc_auc_score, classification_report,
)
from sklearn.utils import resample
from xgboost import XGBClassifier

from app.data_pipeline.pipeline import run_pipeline, build_features, FEATURE_COLS, LABEL_INV
from app.configs.settings import get_settings

warnings.filterwarnings("ignore")
logging.basicConfig(level=logging.INFO, format="%(asctime)s  %(levelname)s  %(message)s")
logger = logging.getLogger(__name__)

settings = get_settings()

TUNE_SAMPLE = 30_000
TRAIN_CAP   = 200_000


def evaluate(model, X_test, y_test, name: str) -> dict:
    y_pred = model.predict(X_test)

    try:
        y_prob = model.predict_proba(X_test)
        roc = roc_auc_score(y_test, y_prob, multi_class="ovr", average="weighted")
    except Exception:
        roc = 0.0

    metrics = {
        "model":     name,
        "accuracy":  round(float(accuracy_score(y_test, y_pred)), 4),
        "precision": round(float(precision_score(y_test, y_pred, average="weighted", zero_division=0)), 4),
        "recall":    round(float(recall_score(y_test, y_pred, average="weighted", zero_division=0)), 4),
        "f1":        round(float(f1_score(y_test, y_pred, average="weighted", zero_division=0)), 4),
        "roc_auc":   round(float(roc), 4),
    }

    logger.info(f"\n{'='*55}")
    logger.info(f"  {name} Results")
    for k, v in metrics.items():
        if k != "model":
            logger.info(f"  {k:12s}: {v}")

    # Only report classes that actually appear in test/pred
    present = sorted(np.unique(np.concatenate([y_test, y_pred])).astype(int))
    present = [p for p in present if p in LABEL_INV]
    logger.info(
        "\n" + classification_report(
            y_test, y_pred,
            labels=present,
            target_names=[LABEL_INV[i] for i in present],
            zero_division=0,
        )
    )
    return metrics


def train():
    os.makedirs(settings.MODEL_DIR, exist_ok=True)

    # ── 1. Pipeline ───────────────────────────────────────────────────────────
    logger.info("Running data pipeline...")
    df = run_pipeline(settings.DATA_PATH)
    X, y = build_features(df)
    n_classes = len(np.unique(y))
    logger.info(f"Full dataset  : {X.shape[0]:,} rows × {X.shape[1]} features")
    logger.info(f"Classes       : {n_classes}  →  {[LABEL_INV[i] for i in sorted(np.unique(y).astype(int))]}")

    # ── 2. Train / test split ─────────────────────────────────────────────────
    X_train_full, X_test, y_train_full, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    # Cap training set for speed
    if len(X_train_full) > TRAIN_CAP:
        logger.info(f"Capping training set to {TRAIN_CAP:,} rows (stratified)")
        X_train, y_train = resample(
            X_train_full, y_train_full,
            n_samples=TRAIN_CAP, stratify=y_train_full, random_state=42
        )
    else:
        X_train, y_train = X_train_full, y_train_full

    logger.info(f"Training set  : {len(X_train):,} rows")
    logger.info(f"Test set      : {len(X_test):,} rows")

    # ── 3. Scale ──────────────────────────────────────────────────────────────
    scaler = StandardScaler()
    X_train_s = scaler.fit_transform(X_train)
    X_test_s  = scaler.transform(X_test)
    joblib.dump(scaler,       os.path.join(settings.MODEL_DIR, "scaler.joblib"))
    joblib.dump(FEATURE_COLS, os.path.join(settings.MODEL_DIR, "feature_cols.joblib"))
    logger.info("Scaler saved.")

    # Small stratified sample just for GridSearchCV
    X_tune, y_tune = resample(
        X_train_s, y_train,
        n_samples=min(TUNE_SAMPLE, len(X_train_s)),
        stratify=y_train, random_state=42
    )
    cv = StratifiedKFold(n_splits=3, shuffle=True, random_state=42)

    # ── 4. RandomForest ───────────────────────────────────────────────────────
    logger.info(f"Tuning RandomForest on {len(X_tune):,} samples...")
    rf_grid = GridSearchCV(
        RandomForestClassifier(random_state=42, n_jobs=-1, class_weight="balanced"),
        {"n_estimators": [100, 200], "max_depth": [8, 15], "min_samples_split": [2, 5]},
        cv=cv, scoring="f1_weighted", n_jobs=-1, verbose=1,
    )
    rf_grid.fit(X_tune, y_tune)
    best_rf_params = rf_grid.best_params_
    logger.info(f"RF best params: {best_rf_params}")

    logger.info("Fitting best RandomForest on full training set...")
    rf_best = RandomForestClassifier(
        n_estimators=best_rf_params["n_estimators"],
        max_depth=best_rf_params["max_depth"],
        min_samples_split=best_rf_params["min_samples_split"],
        random_state=42, n_jobs=-1, class_weight="balanced"
    )
    rf_best.fit(X_train_s, y_train)
    rf_metrics = evaluate(rf_best, X_test_s, y_test, "RandomForest")

    # ── 5. XGBoost ────────────────────────────────────────────────────────────
    logger.info(f"Tuning XGBoost on {len(X_tune):,} samples...")
    xgb_grid = GridSearchCV(
        XGBClassifier(
            objective="multi:softprob",
            num_class=n_classes,
            eval_metric="mlogloss",
            random_state=42,
            n_jobs=-1,
            tree_method="hist",
            verbosity=0,
        ),
        {"n_estimators": [100, 200], "max_depth": [4, 6],
         "learning_rate": [0.05, 0.1], "subsample": [0.8, 1.0]},
        cv=cv, scoring="f1_weighted", n_jobs=-1, verbose=1,
    )
    xgb_grid.fit(X_tune, y_tune)
    best_xgb_params = xgb_grid.best_params_
    logger.info(f"XGB best params: {best_xgb_params}")

    logger.info("Fitting best XGBoost on full training set...")
    xgb_best = XGBClassifier(
        n_estimators=best_xgb_params["n_estimators"],
        max_depth=best_xgb_params["max_depth"],
        learning_rate=best_xgb_params["learning_rate"],
        subsample=best_xgb_params["subsample"],
        objective="multi:softprob",
        num_class=n_classes,
        eval_metric="mlogloss",
        random_state=42,
        n_jobs=-1,
        tree_method="hist",
        verbosity=0,
    )
    xgb_best.fit(X_train_s, y_train)
    xgb_metrics = evaluate(xgb_best, X_test_s, y_test, "XGBoost")

    # ── 6. Pick best & save ───────────────────────────────────────────────────
    if xgb_metrics["f1"] >= rf_metrics["f1"]:
        best_model, best_name, best_metrics = xgb_best, "XGBoost", xgb_metrics
    else:
        best_model, best_name, best_metrics = rf_best, "RandomForest", rf_metrics

    logger.info(f"\n🏆  Best model: {best_name}  (F1={best_metrics['f1']})")

    model_path = os.path.join(settings.MODEL_DIR, "best_model.joblib")
    joblib.dump(best_model, model_path)
    logger.info(f"Saved best model → {model_path}")

    all_metrics = {
        "best_model":   best_name,
        "RandomForest": rf_metrics,
        "XGBoost":      xgb_metrics,
    }
    with open(os.path.join(settings.MODEL_DIR, "metrics.json"), "w") as f:
        json.dump(all_metrics, f, indent=2)

    logger.info("✅ Training complete!")
    return all_metrics


if __name__ == "__main__":
    train()