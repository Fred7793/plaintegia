import os
import sys
import subprocess
from fastapi import APIRouter, BackgroundTasks
from app.services.ml_scorer import ml_scorer

router = APIRouter(prefix="/api/training", tags=["training"])

_training_status = {"running": False, "last_result": None}


def _run_training():
    _training_status["running"] = True
    try:
        result = subprocess.run(
            [sys.executable, "/ml/train.py"],
            capture_output=True,
            text=True,
            timeout=300,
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
def train_model(background_tasks: BackgroundTasks):
    if _training_status["running"]:
        return {"message": "Entraînement déjà en cours"}
    background_tasks.add_task(_run_training)
    return {"message": "Entraînement lancé en arrière-plan"}


@router.get("/status")
def training_status():
    return {
        "model_loaded": ml_scorer.is_available,
        "training_running": _training_status["running"],
        "last_result": _training_status["last_result"],
    }
