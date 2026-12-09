from datetime import datetime
from typing import Any, Literal, Optional
from pydantic import BaseModel, Field, field_validator


CATEGORIES = [
    "Electronics",
    "Documents",
    "Accessories",
    "Bags",
    "Clothing",
    "Jewellery",
    "Other",
]

RECOVERY_STATUSES = [
    "Report Submitted",
    "Analysing Report",
    "Potential Match Found",
    "Verification Pending",
    "Verification Successful",
    "Awaiting Handover",
    "Recovered",
    "Closed",
]


class UserRegister(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    email: str = Field(..., min_length=5, max_length=200)
    password: str = Field(..., min_length=6, max_length=128)
    phone: Optional[str] = Field(default=None, max_length=40)
    city: Optional[str] = Field(default="Metro Campus", max_length=120)

    @field_validator("email")
    @classmethod
    def validate_email(cls, v: str) -> str:
        v = v.strip().lower()
        if "@" not in v or "." not in v.split("@")[-1]:
            raise ValueError("Invalid email address")
        return v


class UserLogin(BaseModel):
    email: str
    password: str


class UserOut(BaseModel):
    id: int
    name: str
    email: str
    role: str
    city: Optional[str] = None
    avatar_color: str
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class UserProfileOut(UserOut):
    phone_masked: Optional[str] = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserProfileOut


class LostItemCreate(BaseModel):
    item_name: str = Field(..., min_length=2, max_length=180)
    category: str
    description: str = Field(..., min_length=10, max_length=3000)
    image_url: Optional[str] = None
    lost_at: datetime
    location_name: str = Field(..., min_length=2, max_length=200)
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    identifying_characteristics: str = Field(..., min_length=5, max_length=2000)
    contact_preference: str = Field(default="In-App Masked Relay", max_length=100)

    @field_validator("category")
    @classmethod
    def validate_category(cls, v: str) -> str:
        if v not in CATEGORIES:
            raise ValueError(f"Category must be one of: {', '.join(CATEGORIES)}")
        return v


class FoundItemCreate(BaseModel):
    item_name: str = Field(..., min_length=2, max_length=180)
    category: str
    description: str = Field(..., min_length=10, max_length=3000)
    image_url: Optional[str] = None
    found_at: datetime
    location_name: str = Field(..., min_length=2, max_length=200)
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    distinctive_features: str = Field(..., min_length=3, max_length=2000)
    current_status: str = Field(default="Safely held by finder", max_length=120)
    handover_preference: str = Field(default="Campus Security Desk", max_length=160)

    @field_validator("category")
    @classmethod
    def validate_category(cls, v: str) -> str:
        if v not in CATEGORIES:
            raise ValueError(f"Category must be one of: {', '.join(CATEGORIES)}")
        return v


class AIAnalysisOut(BaseModel):
    id: int
    item_type: str
    extracted_attributes: dict[str, Any]
    summary: str
    ai_mode: str
    created_at: datetime

    class Config:
        from_attributes = True


class LostItemPublicOut(BaseModel):
    id: int
    user_id: int
    owner_alias: str
    item_name: str
    category: str
    description: str
    image_url: Optional[str] = None
    lost_at: datetime
    location_name: str
    latitude: float
    longitude: float
    # Note: identifying_characteristics is intentionally omitted from public DTO
    contact_preference: str
    status: str
    created_at: datetime
    analysis: Optional[AIAnalysisOut] = None


class LostItemOwnerOut(LostItemPublicOut):
    identifying_characteristics: str


class FoundItemPublicOut(BaseModel):
    id: int
    user_id: int
    finder_alias: str
    item_name: str
    category: str
    description: str
    image_url: Optional[str] = None
    found_at: datetime
    location_name: str
    latitude: float
    longitude: float
    distinctive_features: str
    current_status: str
    handover_preference: str
    status: str
    created_at: datetime
    analysis: Optional[AIAnalysisOut] = None


class MatchOut(BaseModel):
    id: int
    lost_item: LostItemPublicOut
    found_item: FoundItemPublicOut
    overall_confidence: float
    classification: str
    image_similarity: float
    description_similarity: float
    location_similarity: float
    timestamp_similarity: float
    category_similarity: float
    distance_km: float
    ai_reasoning: str
    ai_mode: str
    status: str
    admin_notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class VerificationQuestionPublicOut(BaseModel):
    id: int
    question_index: int
    question_text: str
    attribute_key: str


class AnswerItem(BaseModel):
    question_id: int
    answer: str = Field(..., min_length=1, max_length=1000)


class VerificationSubmit(BaseModel):
    answers: list[AnswerItem] = Field(..., min_length=1)


class VerificationResultOut(BaseModel):
    id: int
    match_id: int
    overall_verification_score: float
    ai_verdict: str
    suspicious_flags: list[str]
    evaluator_reasoning: str
    ai_mode: str
    answers_evaluation: list[dict[str, Any]]
    created_at: datetime


class NotificationOut(BaseModel):
    id: int
    user_id: int
    type: str
    title: str
    message: str
    action_url: Optional[str] = None
    related_match_id: Optional[int] = None
    confidence_score: Optional[float] = None
    is_read: bool
    email_simulated: bool
    created_at: datetime

    class Config:
        from_attributes = True


class HandoverSchedule(BaseModel):
    handover_location: str = Field(..., min_length=3, max_length=200)
    handover_time: str = Field(..., min_length=3, max_length=120)
    handover_notes: Optional[str] = Field(default=None, max_length=1000)


class RecoveryMessageCreate(BaseModel):
    message: str = Field(..., min_length=1, max_length=1000)


class RecoveryOut(BaseModel):
    id: int
    match_id: int
    owner_id: int
    finder_id: int
    owner_alias: str
    finder_alias: str
    item_name: str
    category: str
    match_confidence: float
    status: str
    handover_location: Optional[str] = None
    handover_time: Optional[str] = None
    handover_code: Optional[str] = None
    handover_notes: Optional[str] = None
    messages: list[dict[str, Any]]
    owner_confirmed: bool
    finder_confirmed: bool
    recovered_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime


class AdminMatchReview(BaseModel):
    decision: Literal["approve", "reject"]
    admin_notes: Optional[str] = Field(default="", max_length=1000)


class AdminUserUpdate(BaseModel):
    role: Optional[Literal["user", "admin"]] = None
    is_active: Optional[bool] = None


class AgentLogOut(BaseModel):
    id: int
    workflow_id: str
    agent_name: str
    trigger_event: str
    status: str
    ai_mode: str
    input_summary: str
    output_summary: str
    duration_ms: int
    related_item_id: Optional[int] = None
    related_match_id: Optional[int] = None
    created_at: datetime

    class Config:
        from_attributes = True
