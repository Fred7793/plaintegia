#!/bin/bash
set -e

PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"

echo "=== PlaintegIA — Démarrage ==="

# Check .env
if [ ! -f "$PROJECT_DIR/.env" ]; then
  cp "$PROJECT_DIR/.env.example" "$PROJECT_DIR/.env"
  echo "ATTENTION: Fichier .env créé depuis .env.example — renseignez votre ANTHROPIC_API_KEY"
fi

# Create data & model dirs
mkdir -p "$PROJECT_DIR/data/synthetic" "$PROJECT_DIR/ml/models"

echo ""
echo "1. Installation des dépendances backend..."
cd "$PROJECT_DIR/backend"
pip install -q -r requirements.txt

echo ""
echo "2. Génération des données synthétiques..."
cd "$PROJECT_DIR"
PYTHONPATH="$PROJECT_DIR/backend" python ml/generate_data.py

echo ""
echo "3. Entraînement du modèle XGBoost..."
PYTHONPATH="$PROJECT_DIR/backend" python ml/train.py

echo ""
echo "4. Installation des dépendances frontend..."
cd "$PROJECT_DIR/frontend"
npm install --silent

echo ""
echo "=== Démarrage des serveurs ==="
echo "Backend  -> http://localhost:8000"
echo "Frontend -> http://localhost:3000"
echo "API docs -> http://localhost:8000/docs"
echo ""

# Start backend in background
cd "$PROJECT_DIR"
ANTHROPIC_API_KEY=$(grep ANTHROPIC_API_KEY .env | cut -d= -f2) \
  DATABASE_URL=sqlite:///$PROJECT_DIR/data/complaints.db \
  ML_MODEL_PATH=$PROJECT_DIR/ml/models/xgb_scorer.joblib \
  PYTHONPATH="$PROJECT_DIR/backend" \
  uvicorn app.main:app --host 0.0.0.0 --port 8000 --app-dir "$PROJECT_DIR/backend" &
BACKEND_PID=$!

# Start frontend
cd "$PROJECT_DIR/frontend"
VITE_API_URL=http://localhost:8000 npm run dev &
FRONTEND_PID=$!

echo "PIDs: backend=$BACKEND_PID, frontend=$FRONTEND_PID"
echo "Ctrl+C pour arrêter"

wait
