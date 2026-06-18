from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np


def find_similar(target, all_complaints, top_k: int = 3, threshold: float = 0.25) -> list[dict]:
    """Return top_k complaints most similar to target (excluding itself)."""
    others = [c for c in all_complaints if c.id != target.id]
    if not others:
        return []

    texts = [target.text] + [c.text for c in others]
    try:
        vectorizer = TfidfVectorizer(max_features=5000, ngram_range=(1, 2), min_df=1)
        tfidf = vectorizer.fit_transform(texts)
        scores = cosine_similarity(tfidf[0:1], tfidf[1:]).flatten()
    except Exception:
        return []

    top_indices = np.argsort(scores)[::-1][:top_k]
    results = []
    for idx in top_indices:
        sim = float(scores[idx])
        if sim < threshold:
            continue
        c = others[idx]
        results.append({
            "id": c.id,
            "similarity": round(sim, 3),
            "submitter_name": c.submitter_name,
            "priority": c.priority,
            "category": c.category,
            "summary": c.summary,
            "created_at": c.created_at.isoformat() if c.created_at else None,
            "final_score": c.final_score,
        })
    return results
