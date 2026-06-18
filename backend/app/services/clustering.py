"""Unsupervised complaint clustering using TF-IDF + LSA + K-Means.

Pipeline:
  1. Text → TF-IDF (1-2 grams, 1000 features) → TruncatedSVD (30 dims)
  2. Score features (gravity, vulnerability, urgency, credibility) → StandardScaler
  3. Concatenate (70% text weight, 30% score weight)
  4. Sweep k=2..8 with silhouette score to find optimal k
  5. Final K-Means → per-cluster keywords, dominant category, avg score
"""
import json
import numpy as np
from collections import Counter
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.decomposition import TruncatedSVD
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import silhouette_score

MIN_COMPLAINTS = 5
MAX_CLUSTERS = 8
N_SVD_COMPONENTS = 30


def _safe_llm(complaint) -> dict:
    """Return llm_features as a dict regardless of storage format."""
    f = complaint.llm_features
    if not f:
        return {}
    if isinstance(f, dict):
        return f
    try:
        return json.loads(f)
    except Exception:
        return {}


def _score_features(complaints) -> np.ndarray:
    rows = []
    for c in complaints:
        llm = _safe_llm(c)
        rows.append([
            float(llm.get("gravity_score", 50)),
            float(llm.get("vulnerability_score", 50)),
            float(llm.get("urgency_score", 50)),
            float(llm.get("credibility_score", 50)),
            float(c.final_score or 50),
        ])
    return np.array(rows)


def _top_keywords(texts: list[str], n: int = 6) -> list[str]:
    if len(texts) < 2:
        return []
    try:
        vec = TfidfVectorizer(
            max_features=200,
            ngram_range=(1, 2),
            min_df=1,
            stop_words=None,  # French stopwords not bundled — rely on min_df instead
        )
        X = vec.fit_transform(texts)
        mean_tfidf = X.mean(axis=0).A1
        top_idx = mean_tfidf.argsort()[::-1][:n]
        return [vec.get_feature_names_out()[i] for i in top_idx]
    except Exception:
        return []


def _dominant(values: list) -> str | None:
    clean = [v for v in values if v]
    if not clean:
        return None
    return Counter(clean).most_common(1)[0][0]


def cluster_complaints(complaints) -> dict:
    """
    Returns:
        {
            "n_clusters": int,
            "silhouette": float,
            "clusters": [
                {
                    "id": int,
                    "size": int,
                    "avg_score": float,
                    "dominant_priority": str,
                    "dominant_category": str,
                    "top_keywords": [str],
                    "complaint_ids": [int],
                }
            ]
        }
    """
    if len(complaints) < MIN_COMPLAINTS:
        return {
            "error": f"Minimum {MIN_COMPLAINTS} plaintes requises pour le clustering (actuellement {len(complaints)}).",
            "n_clusters": 0,
            "clusters": [],
        }

    texts = [c.text_anonymized or c.text or "" for c in complaints]

    # ── Text branch ────────────────────────────────────────────────────────────
    n_components = min(N_SVD_COMPONENTS, len(texts) - 1, 50)
    tfidf = TfidfVectorizer(max_features=1000, ngram_range=(1, 2), min_df=1)
    X_tfidf = tfidf.fit_transform(texts)
    svd = TruncatedSVD(n_components=n_components, random_state=42)
    X_text = svd.fit_transform(X_tfidf)

    # ── Score branch ───────────────────────────────────────────────────────────
    X_raw_scores = _score_features(complaints)
    scaler = StandardScaler()
    X_scores = scaler.fit_transform(X_raw_scores)
    # Constant columns (all scores identical) produce NaN after StandardScaler → replace with 0
    X_scores = np.nan_to_num(X_scores, nan=0.0)

    # ── Combine (70 % text, 30 % scores) ───────────────────────────────────────
    X = np.hstack([X_text * 0.7, X_scores * 0.3])

    # ── Find optimal k ─────────────────────────────────────────────────────────
    max_k = min(MAX_CLUSTERS, len(complaints) // 2)
    if max_k < 2:
        max_k = 2

    best_k, best_sil = 2, -1.0
    for k in range(2, max_k + 1):
        try:
            km = KMeans(n_clusters=k, random_state=42, n_init=10)
            labels = km.fit_predict(X)
            sil = silhouette_score(X, labels)
            if sil > best_sil:
                best_sil, best_k = sil, k
        except Exception:
            pass

    # ── Final clustering ───────────────────────────────────────────────────────
    km_final = KMeans(n_clusters=best_k, random_state=42, n_init=10)
    labels = km_final.fit_predict(X)

    # ── Build cluster summaries ────────────────────────────────────────────────
    clusters = []
    for cluster_id in range(best_k):
        indices = np.where(labels == cluster_id)[0].tolist()
        members = [complaints[i] for i in indices]

        avg_score = float(np.mean([c.final_score or 0 for c in members]))
        cluster_texts = [texts[i] for i in indices]

        clusters.append({
            "id": cluster_id,
            "size": len(members),
            "avg_score": round(avg_score, 1),
            "dominant_priority": _dominant([c.priority for c in members]),
            "dominant_category": _dominant([c.category for c in members]),
            "top_keywords": _top_keywords(cluster_texts),
            "complaint_ids": [c.id for c in members],
        })

    clusters.sort(key=lambda c: -c["avg_score"])

    return {
        "n_clusters": best_k,
        "silhouette": round(float(best_sil), 3),
        "n_complaints": len(complaints),
        "clusters": clusters,
    }
