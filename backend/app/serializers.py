from typing import Optional
from sqlalchemy.orm import Session

from .models import (
    AIAnalysis,
    FoundItem,
    LostItem,
    PotentialMatch,
    RecoveryRecord,
    User,
    VerificationQuestion,
)
from .schemas import (
    AIAnalysisOut,
    FoundItemPublicOut,
    LostItemOwnerOut,
    LostItemPublicOut,
    MatchOut,
    RecoveryOut,
    UserProfileOut,
    VerificationQuestionPublicOut,
)
from .security import mask_phone, public_alias


def serialize_user_profile(user: User) -> UserProfileOut:
    return UserProfileOut(
        id=user.id,
        name=user.name,
        email=user.email,
        role=user.role,
        city=user.city,
        avatar_color=user.avatar_color,
        is_active=user.is_active,
        created_at=user.created_at,
        phone_masked=mask_phone(user.phone),
    )


def _latest_analysis(db: Session, item_type: str, item_id: int) -> Optional[AIAnalysisOut]:
    q = db.query(AIAnalysis).filter(AIAnalysis.item_type == item_type)
    if item_type == "lost":
        q = q.filter(AIAnalysis.lost_item_id == item_id)
    else:
        q = q.filter(AIAnalysis.found_item_id == item_id)
    obj = q.order_by(AIAnalysis.id.desc()).first()
    if not obj:
        return None
    return AIAnalysisOut(
        id=obj.id,
        item_type=obj.item_type,
        extracted_attributes=obj.extracted_attributes,
        summary=obj.summary,
        ai_mode=obj.ai_mode,
        created_at=obj.created_at,
    )


def serialize_lost_item(
    db: Session,
    item: LostItem,
    viewer: Optional[User] = None,
) -> LostItemPublicOut | LostItemOwnerOut:
    owner = item.owner or db.query(User).filter(User.id == item.user_id).first()
    alias = public_alias(owner) if owner else "Member"
    analysis = _latest_analysis(db, "lost", item.id)

    base_kwargs = dict(
        id=item.id,
        user_id=item.user_id,
        owner_alias=alias,
        item_name=item.item_name,
        category=item.category,
        description=item.description,
        image_url=item.image_url,
        lost_at=item.lost_at,
        location_name=item.location_name,
        latitude=item.latitude,
        longitude=item.longitude,
        contact_preference=item.contact_preference,
        status=item.status,
        created_at=item.created_at,
        analysis=analysis,
    )
    # Only the owner or an admin can ever see protected identifying_characteristics
    if viewer and (viewer.id == item.user_id or viewer.role == "admin"):
        return LostItemOwnerOut(**base_kwargs, identifying_characteristics=item.identifying_characteristics)
    return LostItemPublicOut(**base_kwargs)


def serialize_found_item(db: Session, item: FoundItem) -> FoundItemPublicOut:
    finder = item.finder or db.query(User).filter(User.id == item.user_id).first()
    alias = public_alias(finder) if finder else "Finder"
    analysis = _latest_analysis(db, "found", item.id)

    return FoundItemPublicOut(
        id=item.id,
        user_id=item.user_id,
        finder_alias=alias,
        item_name=item.item_name,
        category=item.category,
        description=item.description,
        image_url=item.image_url,
        found_at=item.found_at,
        location_name=item.location_name,
        latitude=item.latitude,
        longitude=item.longitude,
        distinctive_features=item.distinctive_features,
        current_status=item.current_status,
        handover_preference=item.handover_preference,
        status=item.status,
        created_at=item.created_at,
        analysis=analysis,
    )


def serialize_match(db: Session, match: PotentialMatch) -> MatchOut:
    lost_item = match.lost_item or db.query(LostItem).filter(LostItem.id == match.lost_item_id).first()
    found_item = match.found_item or db.query(FoundItem).filter(FoundItem.id == match.found_item_id).first()
    return MatchOut(
        id=match.id,
        lost_item=serialize_lost_item(db, lost_item, viewer=None),
        found_item=serialize_found_item(db, found_item),
        overall_confidence=match.overall_confidence,
        classification=match.classification,
        image_similarity=match.image_similarity,
        description_similarity=match.description_similarity,
        location_similarity=match.location_similarity,
        timestamp_similarity=match.timestamp_similarity,
        category_similarity=match.category_similarity,
        distance_km=match.distance_km,
        ai_reasoning=match.ai_reasoning,
        ai_mode=match.ai_mode,
        status=match.status,
        admin_notes=match.admin_notes,
        created_at=match.created_at,
        updated_at=match.updated_at,
    )


def serialize_question(q: VerificationQuestion) -> VerificationQuestionPublicOut:
    return VerificationQuestionPublicOut(
        id=q.id,
        question_index=q.question_index,
        question_text=q.question_text,
        attribute_key=q.attribute_key,
    )


def serialize_recovery(db: Session, rec: RecoveryRecord, viewer: User) -> RecoveryOut:
    match = rec.match or db.query(PotentialMatch).filter(PotentialMatch.id == rec.match_id).first()
    lost_item = db.query(LostItem).filter(LostItem.id == match.lost_item_id).first()
    owner = db.query(User).filter(User.id == rec.owner_id).first()
    finder = db.query(User).filter(User.id == rec.finder_id).first()

    # Only reveal handover PIN once verification succeeded or awaiting handover/recovered
    show_pin = rec.status in ("Verification Successful", "Awaiting Handover", "Recovered", "Closed")
    return RecoveryOut(
        id=rec.id,
        match_id=rec.match_id,
        owner_id=rec.owner_id,
        finder_id=rec.finder_id,
        owner_alias=public_alias(owner) if owner else "Owner",
        finder_alias=public_alias(finder) if finder else "Finder",
        item_name=lost_item.item_name if lost_item else f"Item #{match.lost_item_id}",
        category=lost_item.category if lost_item else "Other",
        match_confidence=match.overall_confidence if match else 0.0,
        status=rec.status,
        handover_location=rec.handover_location,
        handover_time=rec.handover_time,
        handover_code=rec.handover_code if show_pin else None,
        handover_notes=rec.handover_notes,
        messages=rec.messages_json or [],
        owner_confirmed=rec.owner_confirmed,
        finder_confirmed=rec.finder_confirmed,
        recovered_at=rec.recovered_at,
        created_at=rec.created_at,
        updated_at=rec.updated_at,
    )
