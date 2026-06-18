from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.db.database import init_db, UserDB, SessionLocal
from app.core.security import hash_password
from app.api import complaints, dashboard, training, auth, audit, websocket

app = FastAPI(
    title="PlaintegIA — Police Complaint AI Classifier",
    description="Scoring et priorisation automatique des plaintes avec JWT, audit, XAI.",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(complaints.router)
app.include_router(dashboard.router)
app.include_router(training.router)
app.include_router(audit.router)
app.include_router(websocket.router)


def _seed_users():
    """Create default admin + officier accounts on first boot."""
    db = SessionLocal()
    try:
        defaults = [
            {"username": "admin", "email": "admin@plaintegia.fr",
             "password": "admin1234", "role": "admin"},
            {"username": "officier1", "email": "officier1@plaintegia.fr",
             "password": "officier1234", "role": "officier"},
        ]
        for u in defaults:
            if not db.query(UserDB).filter(UserDB.username == u["username"]).first():
                db.add(UserDB(
                    username=u["username"],
                    email=u["email"],
                    hashed_password=hash_password(u["password"]),
                    role=u["role"],
                ))
        db.commit()
    finally:
        db.close()


@app.on_event("startup")
def startup():
    init_db()
    _seed_users()


@app.get("/health")
def health():
    return {"status": "ok", "version": "2.0.0"}
