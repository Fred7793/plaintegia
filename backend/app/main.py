from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.core.logging import setup_logging, get_logger
from app.db.database import init_db, UserDB, SessionLocal
from app.core.security import hash_password
from app.api import complaints, dashboard, training, auth, audit, websocket, clusters, attachments
from app.core.event_loop import store_main_loop

setup_logging()
logger = get_logger(__name__)

if settings.sentry_dsn:
    import sentry_sdk
    from sentry_sdk.integrations.fastapi import FastApiIntegration
    from sentry_sdk.integrations.sqlalchemy import SqlalchemyIntegration
    sentry_sdk.init(
        dsn=settings.sentry_dsn,
        integrations=[FastApiIntegration(), SqlalchemyIntegration()],
        environment=settings.environment,
        traces_sample_rate=0.1,
    )
    logger.info("sentry_enabled", dsn=settings.sentry_dsn[:20] + "...")


def _seed_users():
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


@asynccontextmanager
async def lifespan(app: FastAPI):
    store_main_loop()
    init_db()
    _seed_users()
    logger.info("startup_complete", version="3.0.0", environment=settings.environment)
    yield
    logger.info("shutdown")


app = FastAPI(
    title="PlaintegIA — Police Complaint AI Classifier",
    description="Scoring et priorisation automatique des plaintes avec JWT, audit, XAI.",
    version="3.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Prometheus metrics — exposes /metrics
from prometheus_fastapi_instrumentator import Instrumentator
Instrumentator().instrument(app).expose(app)

app.include_router(auth.router)
app.include_router(complaints.router)
app.include_router(dashboard.router)
app.include_router(training.router)
app.include_router(audit.router)
app.include_router(websocket.router)
app.include_router(clusters.router)
app.include_router(attachments.router)


@app.get("/health")
def health():
    return {"status": "ok", "version": "3.0.0"}
