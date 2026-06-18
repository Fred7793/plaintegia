from sqlalchemy import create_engine, Column, Integer, Float, String, Boolean, DateTime, Text, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
from app.config import settings
import os

db_path = settings.database_url.replace("sqlite:///", "").replace("sqlite://", "")
if db_path:
    os.makedirs(os.path.dirname(db_path), exist_ok=True)

engine = create_engine(
    settings.database_url,
    connect_args={"check_same_thread": False},
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class ComplaintDB(Base):
    __tablename__ = "complaints"

    id = Column(Integer, primary_key=True, index=True)
    text = Column(Text, nullable=False)
    submitter_name = Column(String(100), nullable=False)
    submitter_email = Column(String(200))
    channel = Column(String(50), default="web")
    location = Column(String(200))
    incident_date = Column(String(50))
    created_at = Column(DateTime, default=datetime.utcnow)

    status = Column(String(50), default="en_attente")
    priority = Column(String(30), default="P3_NORMAL")
    final_score = Column(Float, default=0.0)
    category = Column(String(100))
    summary = Column(Text)

    llm_features = Column(JSON)
    ml_score = Column(Float)
    shap_explanation = Column(JSON)

    officer_override = Column(Boolean, default=False)
    officer_note = Column(Text)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    Base.metadata.create_all(bind=engine)
