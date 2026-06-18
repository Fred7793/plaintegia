import os
import sys
import subprocess
from fastapi import APIRouter, BackgroundTasks, Depends
from app.services.ml_scorer import ml_scorer
from app.core.deps import require_officier
from app.config import settings

router = APIRouter(prefix="/api/training", tags=["training"])

_training_status = {"running": False, "last_result": None}

TRAIN_SCRIPT = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))),
    "ml", "train.py",
)


def _run_training():
    _training_status["running"] = True
    env = {**os.environ, "DATABASE_URL": settings.database_url}
    try:
        result = subprocess.run(
            [sys.executable, TRAIN_SCRIPT],
            capture_output=True, text=True, timeout=300, env=env,
        )
        _training_status["last_result"] = {
            "success": result.returncode == 0,
            "stdout": result.stdout[-2000:],
            "stderr": result.stderr[-500:],
        }
        if result.returncode == 0:
            ml_scorer.reload()
    except Exception as e:
        _training_status["last_result"] = {"success": False, "error": str(e)}
    finally:
        _training_status["running"] = False


@router.post("/train")
def train_model(
    background_tasks: BackgroundTasks,
    _: object = Depends(require_officier),
):
    if _training_status["running"]:
        return {"message": "Entraînement déjà en cours"}
    background_tasks.add_task(_run_training)
    return {"message": "Entraînement lancé en arrière-plan"}


@router.get("/status")
def training_status(_: object = Depends(require_officier)):
    return {
        "model_loaded": ml_scorer.is_available,
        "training_running": _training_status["running"],
        "last_result": _training_status["last_result"],
    }


@router.post("/bias-audit")
def bias_audit(_: object = Depends(require_officier)):
    """Run the bias audit and return the report."""
    audit_script = os.path.join(os.path.dirname(TRAIN_SCRIPT), "bias_audit.py")
    env = {**os.environ, "DATABASE_URL": settings.database_url}
    result = subprocess.run(
        [sys.executable, audit_script],
        capture_output=True, text=True, timeout=60, env=env,
    )
    if result.returncode != 0:
        return {"success": False, "error": result.stderr[-500:]}
    import json
    report_path = os.path.join(os.path.dirname(TRAIN_SCRIPT), "reports", "bias_audit.json")
    if os.path.exists(report_path):
        with open(report_path, encoding="utf-8") as f:
            return {"success": True, "report": json.load(f)}
    return {"success": True, "stdout": result.stdout[-1000:]}
