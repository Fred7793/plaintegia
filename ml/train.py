"""Train XGBoost model on synthetic complaint features."""
import json
import os
import numpy as np
import joblib
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, r2_score
from xgboost import XGBRegressor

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


def load_data():
    with open(DATA_PATH, encoding="utf-8") as f:
        data = json.load(f)
    X = np.array([[d[feat] for feat in FEATURES] for d in data])
    y = np.array([d["final_score"] for d in data])
    return X, y


def train():
    print("Loading data...")
    X, y = load_data()
    print(f"Dataset: {len(X)} samples, {X.shape[1]} features")

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    model = XGBRegressor(
        n_estimators=200,
        max_depth=5,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        random_state=42,
        n_jobs=-1,
    )

    print("Training XGBoost model...")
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
    joblib.dump(model, MODEL_PATH)
    print(f"\nModel saved -> {MODEL_PATH}")
    return {"mae": mae, "r2": r2}


if __name__ == "__main__":
    train()
