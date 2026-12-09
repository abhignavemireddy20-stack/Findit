from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import relationship
from .database import Base


def utcnow():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    email = Column(String(200), unique=True, index=True, nullable=False)
    password_hash = Column(String(256), nullable=False)
    role = Column(String(32), default="user", nullable=False)  # "user" | "admin"
    phone = Column(String(40), nullable=True)  # Private; never exposed publicly
    city = Column(String(120), default="Metro Campus", nullable=True)
    avatar_color = Column(String(32), default="#4338CA", nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    lost_items = relationship("LostItem", back_populates="owner")
    found_items = relationship("FoundItem", back_populates="finder")
    notifications = relationship("Notification", back_populates="user")


class LostItem(Base):
    __tablename__ = "lost_items"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    item_name = Column(String(180), nullable=False)
    category = Column(String(64), nullable=False, index=True)
    description = Column(Text, nullable=False)
    image_url = Column(String(500), nullable=True)
    lost_at = Column(DateTime(timezone=True), nullable=False)
    location_name = Column(String(200), nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    # Protected field: used ONLY for AI ownership verification, never exposed publicly
    identifying_characteristics = Column(Text, nullable=False)
    contact_preference = Column(String(100), default="In-App Masked Relay", nullable=False)
    status = Column(String(64), default="Report Submitted", nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    owner = relationship("User", back_populates="lost_items")
    analyses = relationship("AIAnalysis", back_populates="lost_item")
    matches = relationship("PotentialMatch", back_populates="lost_item")


class FoundItem(Base):
    __tablename__ = "found_items"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    item_name = Column(String(180), nullable=False)
    category = Column(String(64), nullable=False, index=True)
    description = Column(Text, nullable=False)
    image_url = Column(String(500), nullable=True)
    found_at = Column(DateTime(timezone=True), nullable=False)
    location_name = Column(String(200), nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    distinctive_features = Column(Text, nullable=False)
    current_status = Column(String(120), default="Safely held by finder", nullable=False)
    handover_preference = Column(String(160), default="Campus Security Desk", nullable=False)
    status = Column(String(64), default="Report Submitted", nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    finder = relationship("User", back_populates="found_items")
    analyses = relationship("AIAnalysis", back_populates="found_item")
    matches = relationship("PotentialMatch", back_populates="found_item")


class AIAnalysis(Base):
    __tablename__ = "ai_analyses"

    id = Column(Integer, primary_key=True, index=True)
    item_type = Column(String(16), nullable=False)  # "lost" | "found"
    lost_item_id = Column(Integer, ForeignKey("lost_items.id"), nullable=True, index=True)
    found_item_id = Column(Integer, ForeignKey("found_items.id"), nullable=True, index=True)
    extracted_attributes = Column(JSON, default=dict, nullable=False)
    image_features = Column(JSON, default=dict, nullable=False)
    text_embedding = Column(JSON, default=list, nullable=False)
    summary = Column(Text, nullable=False)
    ai_mode = Column(String(32), default="simulation", nullable=False)  # "gemini" | "simulation"
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    lost_item = relationship("LostItem", back_populates="analyses")
    found_item = relationship("FoundItem", back_populates="analyses")


class PotentialMatch(Base):
    __tablename__ = "potential_matches"

    id = Column(Integer, primary_key=True, index=True)
    lost_item_id = Column(Integer, ForeignKey("lost_items.id"), nullable=False, index=True)
    found_item_id = Column(Integer, ForeignKey("found_items.id"), nullable=False, index=True)
    overall_confidence = Column(Float, nullable=False, index=True)
    classification = Column(String(32), nullable=False)  # Strong Match / Possible Match / Low Confidence
    image_similarity = Column(Float, nullable=False)
    description_similarity = Column(Float, nullable=False)
    location_similarity = Column(Float, nullable=False)
    timestamp_similarity = Column(Float, nullable=False)
    category_similarity = Column(Float, nullable=False)
    distance_km = Column(Float, nullable=False)
    ai_reasoning = Column(Text, nullable=False)
    ai_mode = Column(String(32), default="simulation", nullable=False)
    status = Column(String(64), default="Potential Match Found", nullable=False, index=True)
    admin_notes = Column(Text, nullable=True)
    reviewed_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    lost_item = relationship("LostItem", back_populates="matches")
    found_item = relationship("FoundItem", back_populates="matches")
    verification_questions = relationship("VerificationQuestion", back_populates="match")
    verification_responses = relationship("VerificationResponse", back_populates="match")
    recovery_record = relationship("RecoveryRecord", back_populates="match", uselist=False)


class VerificationQuestion(Base):
    __tablename__ = "verification_questions"

    id = Column(Integer, primary_key=True, index=True)
    match_id = Column(Integer, ForeignKey("potential_matches.id"), nullable=False, index=True)
    question_index = Column(Integer, nullable=False)
    question_text = Column(Text, nullable=False)
    # Protected reference answer extracted from owner's private attributes - NEVER serialized to claimant
    expected_answer_ref = Column(Text, nullable=False)
    attribute_key = Column(String(64), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    match = relationship("PotentialMatch", back_populates="verification_questions")


class VerificationResponse(Base):
    __tablename__ = "verification_responses"

    id = Column(Integer, primary_key=True, index=True)
    match_id = Column(Integer, ForeignKey("potential_matches.id"), nullable=False, index=True)
    claimant_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    answers_json = Column(JSON, default=list, nullable=False)
    overall_verification_score = Column(Float, nullable=False)
    ai_verdict = Column(String(64), nullable=False)  # Approved | Manual Review Required | Suspicious
    suspicious_flags = Column(JSON, default=list, nullable=False)
    evaluator_reasoning = Column(Text, nullable=False)
    ai_mode = Column(String(32), default="simulation", nullable=False)
    reviewed_by_admin = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    match = relationship("PotentialMatch", back_populates="verification_responses")


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    type = Column(String(64), nullable=False)
    title = Column(String(200), nullable=False)
    message = Column(Text, nullable=False)
    action_url = Column(String(300), nullable=True)
    related_match_id = Column(Integer, nullable=True)
    confidence_score = Column(Float, nullable=True)
    is_read = Column(Boolean, default=False, nullable=False)
    email_simulated = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="notifications")


class RecoveryRecord(Base):
    __tablename__ = "recovery_records"

    id = Column(Integer, primary_key=True, index=True)
    match_id = Column(Integer, ForeignKey("potential_matches.id"), unique=True, nullable=False, index=True)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    finder_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    status = Column(String(64), default="Potential Match Found", nullable=False, index=True)
    handover_location = Column(String(200), nullable=True)
    handover_time = Column(String(120), nullable=True)
    handover_code = Column(String(16), nullable=True)
    handover_notes = Column(Text, nullable=True)
    messages_json = Column(JSON, default=list, nullable=False)
    owner_confirmed = Column(Boolean, default=False, nullable=False)
    finder_confirmed = Column(Boolean, default=False, nullable=False)
    recovered_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    match = relationship("PotentialMatch", back_populates="recovery_record")


class AgentExecutionLog(Base):
    __tablename__ = "agent_execution_logs"

    id = Column(Integer, primary_key=True, index=True)
    workflow_id = Column(String(64), nullable=False, index=True)
    agent_name = Column(String(64), nullable=False, index=True)
    trigger_event = Column(String(120), nullable=False)
    status = Column(String(32), nullable=False)
    ai_mode = Column(String(32), default="simulation", nullable=False)
    input_summary = Column(Text, nullable=False)
    output_summary = Column(Text, nullable=False)
    duration_ms = Column(Integer, default=0, nullable=False)
    related_item_id = Column(Integer, nullable=True)
    related_match_id = Column(Integer, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
