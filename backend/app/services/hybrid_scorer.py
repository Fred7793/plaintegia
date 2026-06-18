from app.models.complaint import LLMFeatures, ScoreDetail, PriorityEnum
from app.services.llm_scorer import llm_scorer
from app.services.ml_scorer import ml_scorer


PRIORITY_THRESHOLDS = {
    PriorityEnum.critical: 80,
    PriorityEnum.urgent: 55,
    PriorityEnum.normal: 30,
}


def score_to_priority(score: float) -> PriorityEnum:
    if score >= PRIORITY_THRESHOLDS[PriorityEnum.critical]:
        return PriorityEnum.critical
    if score >= PRIORITY_THRESHOLDS[PriorityEnum.urgent]:
        return PriorityEnum.urgent
    if score >= PRIORITY_THRESHOLDS[PriorityEnum.normal]:
        return PriorityEnum.normal
    return PriorityEnum.low


def compute_llm_composite(features: LLMFeatures) -> float:
    return (
        features.gravity_score * 0.35
        + features.vulnerability_score * 0.30
        + features.urgency_score * 0.25
        + features.credibility_score * 0.10
    )


def score_complaint(text: str, use_llm: bool = True) -> ScoreDetail:
    # Step 1: LLM feature extraction
    if use_llm and llm_scorer.client.api_key:
        try:
            llm_features = llm_scorer.score(text)
        except Exception:
            llm_features = llm_scorer.score_fallback(text)
    else:
        llm_features = llm_scorer.score_fallback(text)

    # Step 2: ML model prediction (if model trained)
    ml_score, shap_explanation = ml_scorer.predict(llm_features, text)

    # Step 3: Hybrid final score
    if ml_score is not None:
        # 60% ML calibrated + 40% LLM composite
        llm_composite = compute_llm_composite(llm_features)
        final_score = 0.6 * ml_score + 0.4 * llm_composite
    else:
        # Fallback to LLM composite only
        final_score = compute_llm_composite(llm_features)

    final_score = max(0.0, min(100.0, final_score))
    priority = score_to_priority(final_score)

    return ScoreDetail(
        llm_features=llm_features,
        ml_score=ml_score,
        final_score=round(final_score, 1),
        priority=priority,
        shap_explanation=shap_explanation,
    )
