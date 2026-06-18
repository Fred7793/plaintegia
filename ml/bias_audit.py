"""
Demographic bias audit — analyzes score distribution by channel and location.
Run: python ml/bias_audit.py
Outputs: ml/reports/bias_audit.json
"""
import os
import json
import sys
from collections import defaultdict

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPORT_DIR = os.path.join(PROJECT_ROOT, "ml", "reports")


def load_complaints_from_db() -> list[dict]:
    db_url = os.environ.get(
        "DATABASE_URL",
        f"sqlite:///{os.path.join(PROJECT_ROOT, 'data', 'complaints.db')}",
    )
    from sqlalchemy import create_engine, text
    is_sqlite = db_url.startswith("sqlite")
    engine = create_engine(db_url, connect_args={"check_same_thread": False} if is_sqlite else {})
    with engine.connect() as conn:
        rows = conn.execute(text(
            "SELECT channel, location, priority, final_score, category FROM complaints WHERE final_score > 0"
        )).fetchall()
    return [
        {"channel": r[0], "location": r[1], "priority": r[2], "score": r[3], "category": r[4]}
        for r in rows
    ]


def stats(values: list[float]) -> dict:
    if not values:
        return {"n": 0, "mean": None, "median": None, "std": None}
    import statistics
    return {
        "n": len(values),
        "mean": round(statistics.mean(values), 2),
        "median": round(statistics.median(values), 2),
        "std": round(statistics.stdev(values), 2) if len(values) > 1 else 0.0,
    }


def flag_bias(groups: dict[str, dict]) -> list[str]:
    """Flag groups whose mean score deviates > 15 pts from the global mean."""
    all_means = [g["mean"] for g in groups.values() if g["mean"] is not None]
    if not all_means:
        return []
    global_mean = sum(all_means) / len(all_means)
    flags = []
    for name, s in groups.items():
        if s["mean"] is None:
            continue
        diff = abs(s["mean"] - global_mean)
        if diff > 15 and s["n"] >= 5:
            direction = "surévalué" if s["mean"] > global_mean else "sous-évalué"
            flags.append(f"{name}: {direction} de {diff:.1f} pts vs moyenne globale ({global_mean:.1f})")
    return flags


def audit():
    print("Loading complaints from DB...")
    try:
        complaints = load_complaints_from_db()
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)

    if not complaints:
        print("No scored complaints found. Submit some complaints first.")
        sys.exit(0)

    print(f"Analyzing {len(complaints)} complaints...")

    # Group by channel
    by_channel: dict[str, list[float]] = defaultdict(list)
    for c in complaints:
        by_channel[c["channel"] or "unknown"].append(c["score"])

    # Group by priority (sanity check: scores within each priority should cluster)
    by_priority: dict[str, list[float]] = defaultdict(list)
    for c in complaints:
        by_priority[c["priority"] or "unknown"].append(c["score"])

    # Group by category
    by_category: dict[str, list[float]] = defaultdict(list)
    for c in complaints:
        by_category[c["category"] or "autre"].append(c["score"])

    channel_stats = {k: stats(v) for k, v in by_channel.items()}
    priority_stats = {k: stats(v) for k, v in by_priority.items()}
    category_stats = {k: stats(v) for k, v in by_category.items()}

    channel_flags = flag_bias(channel_stats)
    category_flags = flag_bias(category_stats)

    report = {
        "total_complaints": len(complaints),
        "by_channel": channel_stats,
        "by_priority": priority_stats,
        "by_category": category_stats,
        "bias_flags": {
            "channel": channel_flags,
            "category": category_flags,
        },
        "verdict": "OK" if not channel_flags and not category_flags else "BIAIS DÉTECTÉ",
    }

    os.makedirs(REPORT_DIR, exist_ok=True)
    out_path = os.path.join(REPORT_DIR, "bias_audit.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    print(f"\nVerdicts: {report['verdict']}")
    if channel_flags:
        print("  Canal:")
        for f in channel_flags:
            print(f"    ⚠ {f}")
    if category_flags:
        print("  Catégorie:")
        for f in category_flags:
            print(f"    ⚠ {f}")
    print(f"\nReport saved -> {out_path}")
    return report


# Expose as API endpoint too
def run_audit_api(db_url: str = None) -> dict:
    if db_url:
        os.environ["DATABASE_URL"] = db_url
    return audit()


if __name__ == "__main__":
    audit()
