from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from typing import Optional
import uuid

from fastapi import Depends, FastAPI, File, HTTPException, Query, Request, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from sqlalchemy import func
from sqlalchemy.orm import Session

from .config import UPLOAD_DIR, get_settings
from .database import Base, SessionLocal, engine, get_db
from .demo_seed import _generate_demo_image, seed_demo_data
from .models import (
    AIAnalysis,
    AgentExecutionLog,
    FoundItem,
    LostItem,
    Notification,
    PotentialMatch,
    RecoveryRecord,
    User,
    VerificationQuestion,
    VerificationResponse,
)
from .orchestrator import AgentOrchestrator
from .schemas import (
    AdminMatchReview,
    AdminUserUpdate,
    AgentLogOut,
    FoundItemCreate,
    HandoverSchedule,
    LostItemCreate,
    NotificationOut,
    RecoveryMessageCreate,
    TokenResponse,
    UserLogin,
    UserOut,
    UserRegister,
    VerificationSubmit,
)
from .security import (
    check_auth_rate_limit,
    create_access_token,
    get_current_user,
    get_optional_user,
    hash_password,
    public_alias,
    require_admin,
    save_validated_image,
    upload_rate_limiter,
    verify_password,
)
from .serializers import (
    serialize_found_item,
    serialize_lost_item,
    serialize_match,
    serialize_question,
    serialize_recovery,
    serialize_user_profile,
)

settings = get_settings()
_db_initialized = False


async def ensure_initialized() -> None:
    global _db_initialized
    if _db_initialized:
        return
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        await seed_demo_data(db, force_reset=False)
        _db_initialized = True
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    await ensure_initialized()
    yield


app = FastAPI(
    title="FindIt AI API",
    description="Intelligent Agentic Lost & Found Platform REST API",
    version="1.0.0",
    lifespan=lifespan,
)


@app.middleware("http")
async def serverless_init_middleware(request: Request, call_next):
    if not _db_initialized:
        await ensure_initialized()
    return await call_next(request)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list + ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/uploads", StaticFiles(directory=str(UPLOAD_DIR)), name="uploads")


@app.get("/api/health")
def health_check(db: Session = Depends(get_db)):
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "ai_mode": "gemini" if settings.is_gemini_configured else "simulation",
        "ai_mode_label": "Live Gemini AI" if settings.is_gemini_configured else "Local Simulation Mode (Deterministic)",
        "database_backend": "postgresql" if "postgres" in settings.DATABASE_URL else "sqlite",
        "counts": {
            "users": db.query(User).count(),
            "lost_items": db.query(LostItem).count(),
            "found_items": db.query(FoundItem).count(),
            "matches": db.query(PotentialMatch).count(),
            "recoveries": db.query(RecoveryRecord).filter(RecoveryRecord.status == "Recovered").count(),
        },
    }


# ------------------------------------------------------------------
# Authentication
# ------------------------------------------------------------------
@app.post("/api/auth/register", response_model=TokenResponse, dependencies=[Depends(check_auth_rate_limit)])
def register(payload: UserRegister, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == payload.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="An account with this email already exists.")
    user = User(
        name=payload.name.strip(),
        email=payload.email,
        password_hash=hash_password(payload.password),
        role="user",
        phone=payload.phone,
        city=payload.city or "Metro Campus",
        avatar_color="#4338CA",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    token = create_access_token(user)
    return TokenResponse(access_token=token, user=serialize_user_profile(user))


@app.post("/api/auth/login", response_model=TokenResponse, dependencies=[Depends(check_auth_rate_limit)])
def login(payload: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email.strip().lower()).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account has been suspended by an administrator.")
    token = create_access_token(user)
    return TokenResponse(access_token=token, user=serialize_user_profile(user))


@app.post("/api/auth/demo-login/{persona}", response_model=TokenResponse)
def demo_login(persona: str, db: Session = Depends(get_db)):
    email_map = {
        "owner": "maya@findit.ai",
        "finder": "liam@findit.ai",
        "sofia": "sofia@findit.ai",
        "admin": "admin@findit.ai",
    }
    target_email = email_map.get(persona.lower())
    if not target_email:
        raise HTTPException(status_code=404, detail="Unknown demo persona.")
    user = db.query(User).filter(User.email == target_email).first()
    if not user:
        raise HTTPException(status_code=404, detail="Demo user not seeded.")
    token = create_access_token(user)
    return TokenResponse(access_token=token, user=serialize_user_profile(user))


@app.get("/api/auth/me")
def get_me(current_user: User = Depends(get_current_user)):
    return serialize_user_profile(current_user)


# ------------------------------------------------------------------
# Image Upload
# ------------------------------------------------------------------
@app.post("/api/uploads/image")
async def upload_image(
    request: Request,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
):
    client_ip = request.client.host if request.client else "unknown"
    upload_rate_limiter.check(f"upload:{current_user.id}:{client_ip}")
    image_url = await save_validated_image(file)
    return {"image_url": image_url}


# ------------------------------------------------------------------
# Lost Items
# ------------------------------------------------------------------
@app.post("/api/lost-items")
async def create_lost_item(
    payload: LostItemCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    item = LostItem(
        user_id=current_user.id,
        item_name=payload.item_name.strip(),
        category=payload.category,
        description=payload.description.strip(),
        image_url=payload.image_url,
        lost_at=payload.lost_at,
        location_name=payload.location_name.strip(),
        latitude=payload.latitude,
        longitude=payload.longitude,
        identifying_characteristics=payload.identifying_characteristics.strip(),
        contact_preference=payload.contact_preference,
        status="Report Submitted",
    )
    db.add(item)
    db.commit()
    db.refresh(item)

    orchestrator = AgentOrchestrator(db)
    pipeline = await orchestrator.run_report_pipeline("lost", item.id)
    db.refresh(item)

    return {
        "item": serialize_lost_item(db, item, viewer=current_user),
        "workflow_id": pipeline["workflow_id"],
        "matches_found": len(pipeline["matches"]),
        "matches": [serialize_match(db, m) for m in pipeline["matches"][:5]],
        "agent_logs": [AgentLogOut.model_validate(l) for l in pipeline["logs"]],
    }


@app.get("/api/lost-items")
def list_lost_items(
    mine_only: bool = False,
    category: Optional[str] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    q = db.query(LostItem)
    if mine_only:
        if not current_user:
            raise HTTPException(status_code=401, detail="Authentication required.")
        q = q.filter(LostItem.user_id == current_user.id)
    if category and category != "All":
        q = q.filter(LostItem.category == category)
    if search:
        term = f"%{search.strip()}%"
        q = q.filter(
            (LostItem.item_name.ilike(term))
            | (LostItem.description.ilike(term))
            | (LostItem.location_name.ilike(term))
        )
    items = q.order_by(LostItem.created_at.desc()).all()
    return [serialize_lost_item(db, item, viewer=current_user) for item in items]


@app.get("/api/lost-items/{item_id}")
def get_lost_item(
    item_id: int,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    item = db.query(LostItem).filter(LostItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Lost item not found.")
    return serialize_lost_item(db, item, viewer=current_user)


# ------------------------------------------------------------------
# Found Items
# ------------------------------------------------------------------
@app.post("/api/found-items")
async def create_found_item(
    payload: FoundItemCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    item = FoundItem(
        user_id=current_user.id,
        item_name=payload.item_name.strip(),
        category=payload.category,
        description=payload.description.strip(),
        image_url=payload.image_url,
        found_at=payload.found_at,
        location_name=payload.location_name.strip(),
        latitude=payload.latitude,
        longitude=payload.longitude,
        distinctive_features=payload.distinctive_features.strip(),
        current_status=payload.current_status.strip(),
        handover_preference=payload.handover_preference.strip(),
        status="Report Submitted",
    )
    db.add(item)
    db.commit()
    db.refresh(item)

    orchestrator = AgentOrchestrator(db)
    pipeline = await orchestrator.run_report_pipeline("found", item.id)
    db.refresh(item)

    return {
        "item": serialize_found_item(db, item),
        "workflow_id": pipeline["workflow_id"],
        "matches_found": len(pipeline["matches"]),
        "matches": [serialize_match(db, m) for m in pipeline["matches"][:5]],
        "agent_logs": [AgentLogOut.model_validate(l) for l in pipeline["logs"]],
    }


@app.get("/api/found-items")
def list_found_items(
    mine_only: bool = False,
    category: Optional[str] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    q = db.query(FoundItem)
    if mine_only:
        if not current_user:
            raise HTTPException(status_code=401, detail="Authentication required.")
        q = q.filter(FoundItem.user_id == current_user.id)
    if category and category != "All":
        q = q.filter(FoundItem.category == category)
    if search:
        term = f"%{search.strip()}%"
        q = q.filter(
            (FoundItem.item_name.ilike(term))
            | (FoundItem.description.ilike(term))
            | (FoundItem.location_name.ilike(term))
        )
    items = q.order_by(FoundItem.created_at.desc()).all()
    return [serialize_found_item(db, item) for item in items]


# ------------------------------------------------------------------
# AI Matches
# ------------------------------------------------------------------
@app.get("/api/matches")
def list_matches(
    min_confidence: float = Query(default=0.0, ge=0.0, le=100.0),
    classification: Optional[str] = None,
    mine_only: bool = False,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(PotentialMatch).filter(PotentialMatch.overall_confidence >= min_confidence)
    if classification and classification != "All":
        q = q.filter(PotentialMatch.classification == classification)
    matches = q.order_by(PotentialMatch.overall_confidence.desc(), PotentialMatch.created_at.desc()).all()

    if mine_only and current_user.role != "admin":
        matches = [
            m for m in matches
            if m.lost_item.user_id == current_user.id or m.found_item.user_id == current_user.id
        ]
    return [serialize_match(db, m) for m in matches]


@app.get("/api/matches/{match_id}")
def get_match(match_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    match = db.query(PotentialMatch).filter(PotentialMatch.id == match_id).first()
    if not match:
        raise HTTPException(status_code=404, detail="Match not found.")
    return serialize_match(db, match)


@app.post("/api/matches/{match_id}/decision")
def decide_match(
    match_id: int,
    decision: str = Query(..., pattern="^(accept|reject)$"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    match = db.query(PotentialMatch).filter(PotentialMatch.id == match_id).first()
    if not match:
        raise HTTPException(status_code=404, detail="Match not found.")
    if (
        current_user.role != "admin"
        and match.lost_item.user_id != current_user.id
        and match.found_item.user_id != current_user.id
    ):
        raise HTTPException(status_code=403, detail="Not authorized for this match.")

    if decision == "reject":
        match.status = "Rejected"
        if match.recovery_record:
            match.recovery_record.status = "Closed"
    else:
        # Accepting a match does NOT bypass verification — it marks readiness for verification
        if match.status == "Potential Match Found":
            match.status = "Accepted - Awaiting Verification"
    db.commit()
    db.refresh(match)
    return serialize_match(db, match)


# ------------------------------------------------------------------
# Ownership Verification
# ------------------------------------------------------------------
@app.post("/api/matches/{match_id}/verify/start")
async def start_verification(
    match_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    match = db.query(PotentialMatch).filter(PotentialMatch.id == match_id).first()
    if not match:
        raise HTTPException(status_code=404, detail="Match not found.")
    orchestrator = AgentOrchestrator(db)
    questions = await orchestrator.initiate_verification(match_id, current_user.id)
    return {
        "match": serialize_match(db, match),
        "questions": [serialize_question(q) for q in questions],
    }


@app.get("/api/matches/{match_id}/verify/questions")
def get_verification_questions(
    match_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    questions = (
        db.query(VerificationQuestion)
        .filter(VerificationQuestion.match_id == match_id)
        .order_by(VerificationQuestion.question_index.asc())
        .all()
    )
    return [serialize_question(q) for q in questions]


@app.post("/api/matches/{match_id}/verify/submit")
async def submit_verification(
    match_id: int,
    payload: VerificationSubmit,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    orchestrator = AgentOrchestrator(db)
    try:
        resp = await orchestrator.submit_verification_answers(
            match_id=match_id,
            claimant_id=current_user.id,
            answers=[a.model_dump() for a in payload.answers],
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    rec = db.query(RecoveryRecord).filter(RecoveryRecord.match_id == match_id).first()
    return {
        "result": {
            "id": resp.id,
            "match_id": resp.match_id,
            "overall_verification_score": resp.overall_verification_score,
            "ai_verdict": resp.ai_verdict,
            "suspicious_flags": resp.suspicious_flags,
            "evaluator_reasoning": resp.evaluator_reasoning,
            "ai_mode": resp.ai_mode,
            "answers_evaluation": resp.answers_json,
            "created_at": resp.created_at,
        },
        "recovery_id": rec.id if rec else None,
        "match_status": db.query(PotentialMatch).filter(PotentialMatch.id == match_id).first().status,
    }


@app.get("/api/matches/{match_id}/verify/history")
def get_verification_history(
    match_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    resps = (
        db.query(VerificationResponse)
        .filter(VerificationResponse.match_id == match_id)
        .order_by(VerificationResponse.created_at.desc())
        .all()
    )
    return [
        {
            "id": r.id,
            "match_id": r.match_id,
            "claimant_id": r.claimant_id,
            "overall_verification_score": r.overall_verification_score,
            "ai_verdict": r.ai_verdict,
            "suspicious_flags": r.suspicious_flags,
            "evaluator_reasoning": r.evaluator_reasoning,
            "ai_mode": r.ai_mode,
            "answers_evaluation": r.answers_json,
            "reviewed_by_admin": r.reviewed_by_admin,
            "created_at": r.created_at,
        }
        for r in resps
    ]


# ------------------------------------------------------------------
# Notifications
# ------------------------------------------------------------------
@app.get("/api/notifications", response_model=list[NotificationOut])
def list_notifications(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return (
        db.query(Notification)
        .filter(Notification.user_id == current_user.id)
        .order_by(Notification.created_at.desc())
        .all()
    )


@app.post("/api/notifications/{notif_id}/read")
def mark_notification_read(notif_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    notif = db.query(Notification).filter(Notification.id == notif_id, Notification.user_id == current_user.id).first()
    if not notif:
        raise HTTPException(status_code=404, detail="Notification not found.")
    notif.is_read = True
    db.commit()
    return {"ok": True}


@app.post("/api/notifications/read-all")
def mark_all_notifications_read(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    db.query(Notification).filter(Notification.user_id == current_user.id, Notification.is_read == False).update(  # noqa: E712
        {"is_read": True}
    )
    db.commit()
    return {"ok": True}


# ------------------------------------------------------------------
# Recovery Coordination
# ------------------------------------------------------------------
@app.get("/api/recoveries")
def list_recoveries(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    q = db.query(RecoveryRecord)
    if current_user.role != "admin":
        q = q.filter((RecoveryRecord.owner_id == current_user.id) | (RecoveryRecord.finder_id == current_user.id))
    recs = q.order_by(RecoveryRecord.updated_at.desc()).all()
    return [serialize_recovery(db, r, current_user) for r in recs]


@app.get("/api/recoveries/{recovery_id}")
def get_recovery(recovery_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    rec = db.query(RecoveryRecord).filter(RecoveryRecord.id == recovery_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Recovery record not found.")
    if current_user.role != "admin" and current_user.id not in (rec.owner_id, rec.finder_id):
        raise HTTPException(status_code=403, detail="Access denied.")
    return serialize_recovery(db, rec, current_user)


@app.post("/api/recoveries/{recovery_id}/schedule")
def schedule_handover(
    recovery_id: int,
    payload: HandoverSchedule,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rec = db.query(RecoveryRecord).filter(RecoveryRecord.id == recovery_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Recovery record not found.")
    if current_user.role != "admin" and current_user.id not in (rec.owner_id, rec.finder_id):
        raise HTTPException(status_code=403, detail="Access denied.")
    if rec.status not in ("Verification Successful", "Awaiting Handover"):
        raise HTTPException(
            status_code=400,
            detail="Ownership verification must succeed before scheduling a handover.",
        )

    orchestrator = AgentOrchestrator(db)
    updated = orchestrator.schedule_handover(
        recovery_id=recovery_id,
        actor_alias=public_alias(current_user),
        handover_location=payload.handover_location.strip(),
        handover_time=payload.handover_time.strip(),
        handover_notes=payload.handover_notes,
    )
    return serialize_recovery(db, updated, current_user)


@app.post("/api/recoveries/{recovery_id}/messages")
def post_recovery_message(
    recovery_id: int,
    payload: RecoveryMessageCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rec = db.query(RecoveryRecord).filter(RecoveryRecord.id == recovery_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Recovery record not found.")
    if current_user.role != "admin" and current_user.id not in (rec.owner_id, rec.finder_id):
        raise HTTPException(status_code=403, detail="Access denied.")

    sender_role = "owner" if current_user.id == rec.owner_id else ("finder" if current_user.id == rec.finder_id else "admin")
    msgs = list(rec.messages_json or [])
    msgs.append(
        {
            "id": uuid.uuid4().hex[:8],
            "sender_role": sender_role,
            "sender_alias": public_alias(current_user),
            "text": payload.message.strip(),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
    )
    rec.messages_json = msgs
    db.commit()
    db.refresh(rec)
    return serialize_recovery(db, rec, current_user)


@app.post("/api/recoveries/{recovery_id}/confirm")
def confirm_recovery(recovery_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    rec = db.query(RecoveryRecord).filter(RecoveryRecord.id == recovery_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Recovery record not found.")
    if current_user.role != "admin" and current_user.id not in (rec.owner_id, rec.finder_id):
        raise HTTPException(status_code=403, detail="Access denied.")
    if rec.status not in ("Verification Successful", "Awaiting Handover", "Recovered"):
        raise HTTPException(status_code=400, detail="Verification must complete before confirming recovery.")

    orchestrator = AgentOrchestrator(db)
    updated = orchestrator.confirm_recovery(recovery_id, current_user.id)
    return serialize_recovery(db, updated, current_user)


@app.post("/api/recoveries/{recovery_id}/close")
def close_recovery(recovery_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    rec = db.query(RecoveryRecord).filter(RecoveryRecord.id == recovery_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Recovery record not found.")
    if current_user.role != "admin" and current_user.id not in (rec.owner_id, rec.finder_id):
        raise HTTPException(status_code=403, detail="Access denied.")
    rec.status = "Closed"
    match = db.query(PotentialMatch).filter(PotentialMatch.id == rec.match_id).first()
    if match:
        match.lost_item.status = "Closed"
        match.found_item.status = "Closed"
    db.commit()
    db.refresh(rec)
    return serialize_recovery(db, rec, current_user)


# ------------------------------------------------------------------
# Dashboard & Analytics
# ------------------------------------------------------------------
@app.get("/api/analytics/overview")
def analytics_overview(db: Session = Depends(get_db), current_user: Optional[User] = Depends(get_optional_user)):
    total_lost = db.query(LostItem).count()
    total_found = db.query(FoundItem).count()
    total_matches = db.query(PotentialMatch).filter(PotentialMatch.overall_confidence >= 65.0).count()
    recovered_count = db.query(RecoveryRecord).filter(RecoveryRecord.status.in_(["Recovered", "Closed"])).count()
    pending_verifications = db.query(PotentialMatch).filter(
        PotentialMatch.status.in_(["Verification Pending", "Manual Review Required"])
    ).count()

    success_rate = round((recovered_count / max(1, total_lost)) * 100.0, 1)

    # Category breakdown
    lost_cats = dict(db.query(LostItem.category, func.count(LostItem.id)).group_by(LostItem.category).all())
    found_cats = dict(db.query(FoundItem.category, func.count(FoundItem.id)).group_by(FoundItem.category).all())
    all_cats = sorted(set(lost_cats.keys()) | set(found_cats.keys()))
    category_stats = [
        {"category": c, "lost": lost_cats.get(c, 0), "found": found_cats.get(c, 0)}
        for c in all_cats
    ]

    # Confidence distribution
    all_matches = db.query(PotentialMatch).all()
    confidence_bands = [
        {"label": "Strong (85-100%)", "count": sum(1 for m in all_matches if m.overall_confidence >= 85)},
        {"label": "Possible (65-84%)", "count": sum(1 for m in all_matches if 65 <= m.overall_confidence < 85)},
        {"label": "Low (<65%)", "count": sum(1 for m in all_matches if m.overall_confidence < 65)},
    ]

    recent_lost = db.query(LostItem).order_by(LostItem.created_at.desc()).limit(4).all()
    recent_found = db.query(FoundItem).order_by(FoundItem.created_at.desc()).limit(4).all()
    recent_logs = db.query(AgentExecutionLog).order_by(AgentExecutionLog.created_at.desc()).limit(8).all()

    return {
        "ai_mode": "gemini" if settings.is_gemini_configured else "simulation",
        "metrics": {
            "total_lost": total_lost,
            "total_found": total_found,
            "potential_matches": total_matches,
            "recovered_items": recovered_count,
            "pending_verifications": pending_verifications,
            "recovery_success_rate": success_rate,
        },
        "category_stats": category_stats,
        "confidence_bands": confidence_bands,
        "recent_lost": [serialize_lost_item(db, i, viewer=current_user) for i in recent_lost],
        "recent_found": [serialize_found_item(db, i) for i in recent_found],
        "recent_agent_activity": [AgentLogOut.model_validate(l) for l in recent_logs],
    }


# ------------------------------------------------------------------
# Administrator Dashboard
# ------------------------------------------------------------------
@app.get("/api/admin/overview")
def admin_overview(db: Session = Depends(get_db), admin_user: User = Depends(require_admin)):
    matches = db.query(PotentialMatch).order_by(PotentialMatch.overall_confidence.desc()).all()
    verifications = db.query(VerificationResponse).order_by(VerificationResponse.created_at.desc()).all()
    users = db.query(User).order_by(User.created_at.asc()).all()
    agent_logs = db.query(AgentExecutionLog).order_by(AgentExecutionLog.created_at.desc()).limit(50).all()

    return {
        "matches": [serialize_match(db, m) for m in matches],
        "verifications": [
            {
                "id": v.id,
                "match_id": v.match_id,
                "claimant_id": v.claimant_id,
                "overall_verification_score": v.overall_verification_score,
                "ai_verdict": v.ai_verdict,
                "suspicious_flags": v.suspicious_flags,
                "evaluator_reasoning": v.evaluator_reasoning,
                "ai_mode": v.ai_mode,
                "answers_evaluation": v.answers_json,
                "reviewed_by_admin": v.reviewed_by_admin,
                "created_at": v.created_at,
            }
            for v in verifications
        ],
        "users": [UserOut.model_validate(u) for u in users],
        "agent_logs": [AgentLogOut.model_validate(l) for l in agent_logs],
        "lost_items": [serialize_lost_item(db, i, viewer=admin_user) for i in db.query(LostItem).order_by(LostItem.created_at.desc()).all()],
        "found_items": [serialize_found_item(db, i) for i in db.query(FoundItem).order_by(FoundItem.created_at.desc()).all()],
    }


@app.post("/api/admin/matches/{match_id}/review")
def admin_review_match(
    match_id: int,
    payload: AdminMatchReview,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    match = db.query(PotentialMatch).filter(PotentialMatch.id == match_id).first()
    if not match:
        raise HTTPException(status_code=404, detail="Match not found.")

    match.reviewed_by = admin_user.id
    match.admin_notes = payload.admin_notes or ""

    lost_item = match.lost_item
    found_item = match.found_item
    rec = db.query(RecoveryRecord).filter(RecoveryRecord.match_id == match.id).first()

    # Mark latest verification response reviewed
    latest_ver = (
        db.query(VerificationResponse)
        .filter(VerificationResponse.match_id == match.id)
        .order_by(VerificationResponse.created_at.desc())
        .first()
    )
    if latest_ver:
        latest_ver.reviewed_by_admin = True

    if payload.decision == "approve":
        match.status = "Verification Successful"
        lost_item.status = "Awaiting Handover"
        found_item.status = "Awaiting Handover"
        if rec:
            rec.status = "Awaiting Handover"
        for uid in (lost_item.user_id, found_item.user_id):
            db.add(
                Notification(
                    user_id=uid,
                    type="verification_success",
                    title=f"Admin Approved Match #{match.id}",
                    message=f"Administrator approved ownership claim for '{lost_item.item_name}'. Proceed to handover scheduling.",
                    action_url=f"/recovery/{rec.id}" if rec else f"/matches/{match.id}",
                    related_match_id=match.id,
                )
            )
    else:
        match.status = "Admin Rejected"
        lost_item.status = "Report Submitted"
        found_item.status = "Report Submitted"
        if rec:
            rec.status = "Closed"
        for uid in (lost_item.user_id, found_item.user_id):
            db.add(
                Notification(
                    user_id=uid,
                    type="manual_review",
                    title=f"Admin Rejected Claim on Match #{match.id}",
                    message=f"Administrator rejected the disputed claim for '{lost_item.item_name}'. Note: {payload.admin_notes or 'Verification mismatch.'}",
                    action_url=f"/matches/{match.id}",
                    related_match_id=match.id,
                )
            )

    db.add(
        AgentExecutionLog(
            workflow_id=f"admin-{uuid.uuid4().hex[:8]}",
            agent_name="RecoveryCoordinationAgent",
            trigger_event="admin_match_review",
            status="completed",
            ai_mode="simulation",
            input_summary=f"Admin {admin_user.name} reviewed Match #{match.id}",
            output_summary=f"Decision: {payload.decision.upper()} — {payload.admin_notes or 'No notes'}",
            duration_ms=8,
            related_match_id=match.id,
        )
    )
    db.commit()
    db.refresh(match)
    return serialize_match(db, match)


@app.patch("/api/admin/users/{user_id}")
def admin_update_user(
    user_id: int,
    payload: AdminUserUpdate,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    if payload.role is not None:
        user.role = payload.role
    if payload.is_active is not None:
        user.is_active = payload.is_active
    db.commit()
    db.refresh(user)
    return UserOut.model_validate(user)


# ------------------------------------------------------------------
# Hackathon Live Demo Endpoints
# ------------------------------------------------------------------
@app.get("/api/demo/accounts")
def get_demo_accounts():
    return [
        {
            "persona": "owner",
            "name": "Maya Chen",
            "email": "maya@findit.ai",
            "role": "Owner (Lost Item Reporter)",
            "description": "Reported lost Black Laptop Bag, AirPods Pro, Passport & Gold Ring",
        },
        {
            "persona": "finder",
            "name": "Liam Patel",
            "email": "liam@findit.ai",
            "role": "Finder (Good Samaritan)",
            "description": "Found Black Laptop Messenger Bag, AirPods Case, Wallet & Watch",
        },
        {
            "persona": "admin",
            "name": "Dr. Elena Vance",
            "email": "admin@findit.ai",
            "role": "Platform Administrator",
            "description": "Reviews disputed claims, suspicious verifications & live agent logs",
        },
    ]


@app.post("/api/demo/reset")
async def reset_demo(db: Session = Depends(get_db)):
    res = await seed_demo_data(db, force_reset=True)
    return res


@app.post("/api/demo/run-laptop-scenario")
async def run_laptop_bag_scenario(db: Session = Depends(get_db)):
    """
    Executes the complete 10-step Black Laptop Bag demonstration scenario
    end-to-end against real database records and the 5-agent orchestrator.
    """
    maya = db.query(User).filter(User.email == "maya@findit.ai").first()
    liam = db.query(User).filter(User.email == "liam@findit.ai").first()
    if not maya or not liam:
        await seed_demo_data(db, force_reset=True)
        maya = db.query(User).filter(User.email == "maya@findit.ai").first()
        liam = db.query(User).filter(User.email == "liam@findit.ai").first()

    now = datetime.now(timezone.utc)
    img_lost = _generate_demo_image("scenario_lost_laptop_bag.png", "laptop_bag", 0)
    img_found = _generate_demo_image("scenario_found_laptop_bag.png", "laptop_bag", 1)

    steps_trace = []

    # Step 1: User reports lost black laptop bag
    lost_bag = LostItem(
        user_id=maya.id,
        item_name="Black Lenovo ThinkPad Laptop Bag (Live Demo)",
        category="Bags",
        description="Matte black padded laptop bag with silver front zipper and small red zipper pull. Left near Science Library entrance.",
        image_url=img_lost,
        lost_at=now - timedelta(hours=3),
        location_name="Science Library North Entrance",
        latitude=37.8720,
        longitude=-122.2584,
        identifying_characteristics=(
            "Inside pocket contains a green sticker 'PyCon 2025'; "
            "Luggage tag inside flap reads 'MAYA-908'; "
            "Contains a silver 64GB SanDisk flash drive"
        ),
        contact_preference="In-App Masked Relay",
    )
    db.add(lost_bag)
    db.commit()
    db.refresh(lost_bag)
    steps_trace.append({"step": 1, "title": "Lost Black Laptop Bag Reported", "detail": f"LostItem #{lost_bag.id} saved by Maya C."})

    # Step 2: Another user reports finding a similar black laptop bag
    found_bag = FoundItem(
        user_id=liam.id,
        item_name="Black Padded Laptop Bag (Live Demo)",
        category="Bags",
        description="Found a matte black laptop shoulder bag with silver front zip and red pull tag near Science Library stairs.",
        image_url=img_found,
        found_at=now - timedelta(hours=1),
        location_name="Science Library Stairs",
        latitude=37.8722,
        longitude=-122.2582,
        distinctive_features="Matte black nylon exterior, silver front zipper with red accent",
        current_status="Safely held by finder",
        handover_preference="Science Library Help Desk",
    )
    db.add(found_bag)
    db.commit()
    db.refresh(found_bag)
    steps_trace.append({"step": 2, "title": "Found Black Laptop Bag Reported", "detail": f"FoundItem #{found_bag.id} saved by Liam P."})

    # Steps 3, 4, 5: Agent 1 analyzes, Agent 2 matches, Agent 4 notifies
    orchestrator = AgentOrchestrator(db)
    await orchestrator.run_report_pipeline("lost", lost_bag.id, trigger_event="live_demo_scenario")
    pipeline = await orchestrator.run_report_pipeline("found", found_bag.id, trigger_event="live_demo_scenario")

    target_match = (
        db.query(PotentialMatch)
        .filter(PotentialMatch.lost_item_id == lost_bag.id, PotentialMatch.found_item_id == found_bag.id)
        .first()
    )
    if not target_match:
        raise HTTPException(status_code=500, detail="Demo scenario failed to generate match.")

    steps_trace.append({"step": 3, "title": "ReportAnalysisAgent Analyzed Both Reports", "detail": f"Extracted visual color histograms & semantic embeddings ({target_match.ai_mode})"})
    steps_trace.append({"step": 4, "title": "MatchingAgent Identified Strong Match", "detail": f"Match #{target_match.id}: {target_match.overall_confidence}% ({target_match.classification})"})
    steps_trace.append({"step": 5, "title": "NotificationAgent Alerted Both Users", "detail": "In-app match alerts sent to Maya C. and Liam P."})

    # Step 6: Verification Agent generates ownership questions
    questions = await orchestrator.initiate_verification(target_match.id, maya.id)
    steps_trace.append({"step": 6, "title": "OwnershipVerificationAgent Generated Questions", "detail": f"Generated {len(questions)} protected questions (hidden details never exposed publicly)"})

    # Step 7 & 8: Claimant answers questions & AI evaluates
    demo_answers = [
        {"question_id": q.id, "answer": "Green PyCon 2025 sticker, luggage tag MAYA-908, silver 64GB SanDisk flash drive"}
        for q in questions
    ]
    ver_resp = await orchestrator.submit_verification_answers(target_match.id, maya.id, demo_answers)
    steps_trace.append({"step": 7, "title": "Claimant Answered Protected Questions", "detail": "Maya C. submitted answers referencing hidden sticker, tag code, and flash drive"})
    steps_trace.append({"step": 8, "title": "Verification Evaluated & Approved", "detail": f"Score: {ver_resp.overall_verification_score}% -> Verdict: {ver_resp.ai_verdict}"})

    # Step 9: Recovery agent initiates safe handover
    rec = db.query(RecoveryRecord).filter(RecoveryRecord.match_id == target_match.id).first()
    orchestrator.schedule_handover(
        rec.id,
        "Maya C.",
        "Science Library Help Desk",
        "Today at 5:00 PM",
        "Live demo safe campus meetup",
    )
    steps_trace.append({"step": 9, "title": "RecoveryCoordinationAgent Scheduled Safe Handover", "detail": f"Handover at Science Library Help Desk with PIN {rec.handover_code}"})

    # Step 10: Confirm recovery -> Recovered
    rec = orchestrator.confirm_recovery(rec.id, maya.id)
    steps_trace.append({"step": 10, "title": "Item Status Updated to Recovered", "detail": f"Recovery #{rec.id} status is now '{rec.status}'!"})

    return {
        "scenario": "10-Step Black Laptop Bag Recovery",
        "match_id": target_match.id,
        "recovery_id": rec.id,
        "overall_confidence": target_match.overall_confidence,
        "verification_score": ver_resp.overall_verification_score,
        "final_status": rec.status,
        "steps": steps_trace,
    }


FRONTEND_DIST = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"
if (FRONTEND_DIST / "assets").exists():
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIST / "assets")), name="frontend-assets")


@app.get("/{full_path:path}", include_in_schema=False)
def serve_spa(full_path: str):
    if full_path.startswith(("api/", "uploads/", "docs", "openapi.json", "redoc")):
        raise HTTPException(status_code=404, detail="Not found")
    index_file = FRONTEND_DIST / "index.html"
    if index_file.exists():
        return FileResponse(str(index_file))
    raise HTTPException(status_code=404, detail="Frontend build not found")
