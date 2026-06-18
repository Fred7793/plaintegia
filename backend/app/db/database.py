from sqlalchemy import (
    create_engine, Column, Integer, Float, String,
    Boolean, DateTime, Text, JSON, ForeignKey,
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
from app.config import settings
import os

# SQLite needs check_same_thread=False; PostgreSQL does not
is_sqlite = settings.database_url.startswith("sqlite")

if is_sqlite:
    db_path = settings.database_url.replace("sqlite:///", "")
    parent = os.path.dirname(db_path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    engine = create_engine(
        settings.database_url,
        connect_args={"check_same_thread": False},
    )
else:
    engine = create_engine(settings.database_url, pool_pre_ping=True)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class UserDB(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(80), unique=True, nullable=False, index=True)
    email = Column(String(200), unique=True)
    hashed_password = Column(String(200), nullable=False)
    role = Column(String(20), default="plaignant")  # plaignant | officier | admin
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class ComplaintDB(Base):
    __tablename__ = "complaints"

    id = Column(Integer, primary_key=True, index=True)
    text = Column(Text, nullable=False)
    text_anonymized = Column(Text)
    submitter_name = Column(String(100), nullable=False)
    submitter_email = Column(String(200))
    channel = Column(String(50), default="web")
    location = Column(String(200))
    incident_date = Column(String(50))
    created_at = Column(DateTime, default=datetime.utcnow)
    created_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)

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
    officer_id = Column(Integer, ForeignKey("users.id"), nullable=True)


class AuditLogDB(Base):
    __tablename__ = "audit_log"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    username = Column(String(80))
    action = Column(String(50), nullable=False)   # view | override | status_change | rescore | submit
    complaint_id = Column(Integer, ForeignKey("complaints.id"), nullable=True)
    details = Column(JSON)


class TrainingFeedbackDB(Base):
    __tablename__ = "training_feedback"

    id = Column(Integer, primary_key=True, index=True)
    complaint_id = Column(Integer, ForeignKey("complaints.id"), nullable=False)
    original_priority = Column(String(30))
    corrected_priority = Column(String(30))
    original_score = Column(Float)
    llm_features = Column(JSON)
    officer_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class AttachmentDB(Base):
    __tablename__ = "attachments"

    id = Column(Integer, primary_key=True, index=True)
    complaint_id = Column(Integer, ForeignKey("complaints.id"), nullable=False, index=True)
    filename = Column(String(255), nullable=False)
    file_type = Column(String(100))        # MIME type
    file_size = Column(Integer)            # bytes
    storage_path = Column(String(500))     # path on disk
    ocr_text = Column(Text)               # extracted text (may be empty)
    uploaded_at = Column(DateTime, default=datetime.utcnow)
    uploaded_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    Base.metadata.create_all(bind=engine)
