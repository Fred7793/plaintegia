import os
import joblib
import numpy as np
from typing import Optional
from app.models.complaint import LLMFeatures

FEATURE_NAMES = [
    "gravity_score",
    "vulnerability_score",
    "urgency_score",
    "credibility_score",
    "text_length",
    "is_violence",
    "is_conjugale",
    "is_minor",
]


def build_feature_vector(features: LLMFeatures, text: str) -> np.ndarray:
    text_lower = text.lower()
    return np.array([
        features.gravity_score,
        features.vulnerability_score,
        features.urgency_score,
        features.credibility_score,
        min(len(text) / 50, 100),
        1.0 if features.category == "violence_physique" else 0.0,
        1.0 if features.category == "violence_conjugale" else 0.0,
        1.0 if any(kw in text_lower for kw in ["mineur", "enfant", "bébé"]) else 0.0,
    ], dtype=float)


class MLScorer:
    def __init__(self, model_path: str):
        self.model_path = model_path
        self.model = None
        self._load()

    def _load(self):
        if os.path.exists(self.model_path):
            self.model = joblib.load(self.model_path)

    def reload(self):
        self._load()

    @property
    def is_available(self) -> bool:
        return self.model is not None

    def predict(self, features: LLMFeatures, text: str) -> tuple[float, Optional[dict]]:
        if not self.is_available:
            return None, None

        X = build_feature_vector(features, text).reshape(1, -1)
        score = float(self.model.predict(X)[0])
        score = max(0.0, min(100.0, score))

        shap_explanation = None
        try:
            import shap
            explainer = shap.TreeExplainer(self.model)
            shap_values = explainer.shap_values(X)
            shap_explanation = {
                name: round(float(val), 2)
                for name, val in zip(FEATURE_NAMES, shap_values[0])
            }
        except Exception:
            pass

        return score, shap_explanation


from app.config import settings
ml_scorer = MLScorer(settings.ml_model_path)
