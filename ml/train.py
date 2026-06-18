"""Train XGBoost model on synthetic + officer-feedback data."""
import json
import os
import sys
import glob
import shutil
import numpy as np
import joblib
from datetime import datetime
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, r2_score
from xgboost import XGBRegressor

MLFLOW_TRACKING_URI = os.environ.get(
    "MLFLOW_TRACKING_URI",
    f"file://{os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'ml', 'mlruns')}",
)

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_PATH = os.environ.get("DATA_PATH", os.path.join(PROJECT_ROOT, "data", "synthetic", "complaints.json"))
MODEL_DIR = os.environ.get("MODEL_DIR", os.path.join(PROJECT_ROOT, "ml", "models"))
MODEL_PATH = os.path.join(MODEL_DIR, "xgb_scorer.joblib")

FEATURES = [
    "gravity_score",
    "vulnerability_score",
    "urgency_score",
    "credibility_score",
    "text_length",
    "is_violence",
    "is_conjugale",
    "is_minor",
]

PRIORITY_TO_SCORE = {
    "P1_CRITIQUE": 87.5,
    "P2_URGENT": 65.0,
    "P3_NORMAL": 42.0,
    "P4_FAIBLE": 15.0,
}


def load_synthetic():
    with open(DATA_PATH, encoding="utf-8") as f:
        data = json.load(f)
    X = np.array([[d[feat] for feat in FEATURES] for d in data])
    y = np.array([d["final_score"] for d in data])
    return X, y


def load_feedback_from_db():
    """Pull officer corrections from the live DB as additional training samples."""
    db_url = os.environ.get(
        "DATABASE_URL",
        f"sqlite:///{os.path.join(PROJECT_ROOT, 'data', 'complaints.db')}",
    )
    try:
        from sqlalchemy import create_engine, text
        is_sqlite = db_url.startswith("sqlite")
        engine = create_engine(db_url, connect_args={"check_same_thread": False} if is_sqlite else {})
        with engine.connect() as conn:
            rows = conn.execute(text(
                "SELECT llm_features, corrected_priority FROM training_feedback WHERE llm_features IS NOT NULL"
            )).fetchall()
        X_fb, y_fb = [], []
        for llm_json, corrected in rows:
            feats = llm_json if isinstance(llm_json, dict) else json.loads(llm_json)
            row = [
                feats.get("gravity_score", 50),
                feats.get("vulnerability_score", 50),
                feats.get("urgency_score", 50),
                feats.get("credibility_score", 50),
                50.0,  # text_length unknown at this stage
                1.0 if feats.get("category") == "violence_physique" else 0.0,
                1.0 if feats.get("category") == "violence_conjugale" else 0.0,
                0.0,
            ]
            X_fb.append(row)
            y_fb.append(PRIORITY_TO_SCORE.get(corrected, 42.0))
        if X_fb:
            print(f"  Loaded {len(X_fb)} officer-feedback samples from DB")
        return np.array(X_fb), np.array(y_fb)
    except Exception as e:
        print(f"  Could not load feedback from DB ({e}), skipping.")
        return np.empty((0, len(FEATURES))), np.empty(0)


def train():
    try:
        import mlflow
        import mlflow.sklearn
        mlflow.set_tracking_uri(MLFLOW_TRACKING_URI)
        mlflow.set_experiment("plaintegia-scorer")
        use_mlflow = True
    except ImportError:
        use_mlflow = False

    print("Loading synthetic data...")
    X, y = load_synthetic()
    n_synthetic = len(X)
    print(f"  Synthetic: {n_synthetic} samples")

    print("Loading officer feedback...")
    X_fb, y_fb = load_feedback_from_db()
    n_feedback = len(X_fb)

    if n_feedback > 0:
        X = np.vstack([X, np.tile(X_fb, (3, 1))])
        y = np.concatenate([y, np.tile(y_fb, 3)])
        print(f"  Combined dataset: {len(X)} samples (feedback oversampled 3×)")

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    params = {
        "n_estimators": 300,
        "max_depth": 5,
        "learning_rate": 0.04,
        "subsample": 0.8,
        "colsample_bytree": 0.8,
        "random_state": 42,
        "n_jobs": -1,
    }

    model = XGBRegressor(**params)

    print("\nTraining XGBoost model...")
    model.fit(X_train, y_train, eval_set=[(X_test, y_test)], verbose=False)

    y_pred = model.predict(X_test)
    mae = mean_absolute_error(y_test, y_pred)
    r2 = r2_score(y_test, y_pred)

    print(f"\nEvaluation on test set:")
    print(f"  MAE  : {mae:.2f} points")
    print(f"  R²   : {r2:.4f}")

    importance = dict(zip(FEATURES, model.feature_importances_))
    print("\nFeature importance:")
    for feat, imp in sorted(importance.items(), key=lambda x: -x[1]):
        print(f"  {feat:30s}: {imp:.4f}")

    os.makedirs(MODEL_DIR, exist_ok=True)

    # Versioned save
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    versioned_path = os.path.join(MODEL_DIR, f"xgb_scorer_{timestamp}.joblib")
    joblib.dump(model, versioned_path)
    shutil.copy2(versioned_path, MODEL_PATH)
    print(f"\nModel saved -> {versioned_path}")
    print(f"Latest      -> {MODEL_PATH}")

    # Keep only last 5 versioned files
    versioned = sorted(glob.glob(os.path.join(MODEL_DIR, "xgb_scorer_2*.joblib")))
    for old in versioned[:-5]:
        os.remove(old)
        print(f"Pruned old model: {os.path.basename(old)}")

    result = {
        "mae": round(mae, 3),
        "r2": round(r2, 4),
        "n_samples": len(X),
        "model_version": timestamp,
    }

    # ── MLflow logging ─────────────────────────────────────────────────────────
    if use_mlflow:
        try:
            with mlflow.start_run() as run:
                mlflow.log_params({
                    **params,
                    "n_synthetic": n_synthetic,
                    "n_feedback": n_feedback,
                    "feedback_oversample": 3,
                    "features": FEATURES,
                })
                mlflow.log_metrics({"mae": mae, "r2": r2, "n_samples": len(X)})
                for feat, imp in importance.items():
                    mlflow.log_metric(f"importance_{feat}", float(imp))
                mlflow.log_artifact(versioned_path)
                result["mlflow_run_id"] = run.info.run_id
                print(f"MLflow run: {run.info.run_id}")
        except Exception as e:
            print(f"MLflow logging skipped: {e}")

    return result


if __name__ == "__main__":
    train()
