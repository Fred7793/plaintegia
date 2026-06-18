from pydantic import BaseModel, Field
from typing import Optional
from enum import Enum
from datetime import datetime


class ChannelEnum(str, Enum):
    web = "web"
    email = "email"
    phone = "phone"
    counter = "guichet"


class PriorityEnum(str, Enum):
    critical = "P1_CRITIQUE"
    urgent = "P2_URGENT"
    normal = "P3_NORMAL"
    low = "P4_FAIBLE"


class StatusEnum(str, Enum):
    pending = "en_attente"
    in_progress = "en_cours"
    resolved = "resolu"
    closed = "clos"


class ComplaintCreate(BaseModel):
    text: str = Field(..., min_length=20, max_length=5000)
    submitter_name: str = Field(..., min_length=2, max_length=100)
    submitter_email: str
    channel: ChannelEnum = ChannelEnum.web
    location: Optional[str] = None
    incident_date: Optional[str] = None


class LLMFeatures(BaseModel):
    gravity_score: float = Field(..., ge=0, le=100)
    vulnerability_score: float = Field(..., ge=0, le=100)
    urgency_score: float = Field(..., ge=0, le=100)
    credibility_score: float = Field(..., ge=0, le=100)
    category: str
    keywords: list[str]
    summary: str
    explanation: str


class ScoreDetail(BaseModel):
    llm_features: Optional[LLMFeatures] = None
    ml_score: Optional[float] = None
    final_score: float
    priority: PriorityEnum
    shap_explanation: Optional[dict] = None


class ComplaintResponse(BaseModel):
    id: int
    text: str
    submitter_name: str
    channel: str
    location: Optional[str]
    incident_date: Optional[str]
    created_at: datetime
    status: str
    priority: str
    final_score: float
    category: Optional[str]
    summary: Optional[str]
    score_detail: Optional[ScoreDetail] = None
    officer_override: bool
    officer_note: Optional[str]

    class Config:
        from_attributes = True


class PriorityOverride(BaseModel):
    priority: PriorityEnum
    note: str = Field(..., min_length=5)
