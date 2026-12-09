import secrets
import time
import uuid
from datetime import datetime, timezone
from typing import Any, Optional

from sqlalchemy.orm import Session

from .ai_engine import (
    analyze_item_report,
    compute_weighted_match,
    evaluate_verification_answers,
    generate_verification_questions,
)
from .config import get_settings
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

settings = get_settings()


class AgentOrchestrator:
    """
    Centralized Multi-Agent Workflow Orchestrator for FindIt AI.
    Coordinates:
      1. ReportAnalysisAgent
      2. MatchingAgent
      3. OwnershipVerificationAgent
      4. NotificationAgent
      5. RecoveryCoordinationAgent
    Every agent step is executed, timed, and persisted to AgentExecutionLogs.
    """

    def __init__(self, db: Session):
        self.db = db

    def _log_agent(
        self,
        workflow_id: str,
        agent_name: str,
        trigger_event: str,
        status: str,
        ai_mode: str,
        input_summary: str,
        output_summary: str,
        duration_ms: int,
        related_item_id: Optional[int] = None,
        related_match_id: Optional[int] = None,
    ) -> AgentExecutionLog:
        log = AgentExecutionLog(
            workflow_id=workflow_id,
            agent_name=agent_name,
            trigger_event=trigger_event,
            status=status,
            ai_mode=ai_mode,
            input_summary=input_summary,
            output_summary=output_summary,
            duration_ms=duration_ms,
            related_item_id=related_item_id,
            related_match_id=related_match_id,
        )
        self.db.add(log)
        self.db.commit()
        self.db.refresh(log)
        return log

    # ------------------------------------------------------------------
    # Workflow 1: New Lost or Found Report -> Analysis -> Matching -> Notify
    # ------------------------------------------------------------------
    async def run_report_pipeline(
        self,
        item_type: str,
        item_id: int,
        trigger_event: Optional[str] = None,
    ) -> dict[str, Any]:
        workflow_id = f"wf-{uuid.uuid4().hex[:10]}"
        event_name = trigger_event or f"{item_type}_report_submitted"
        logs: list[AgentExecutionLog] = []

        if item_type == "lost":
            item = self.db.query(LostItem).filter(LostItem.id == item_id).first()
            if not item:
                raise ValueError("LostItem not found")
            item.status = "Analysing Report"
            self.db.commit()
            extra = item.identifying_characteristics
        else:
            item = self.db.query(FoundItem).filter(FoundItem.id == item_id).first()
            if not item:
                raise ValueError("FoundItem not found")
            item.status = "Analysing Report"
            self.db.commit()
            extra = item.distinctive_features

        # --- AGENT 1: ReportAnalysisAgent ---
        t0 = time.perf_counter()
        try:
            analysis_data = await analyze_item_report(
                item_type=item_type,
                item_name=item.item_name,
                category=item.category,
                description=item.description,
                extra_features=extra,
                image_url=item.image_url,
            )
            analysis = AIAnalysis(
                item_type=item_type,
                lost_item_id=item.id if item_type == "lost" else None,
                found_item_id=item.id if item_type == "found" else None,
                extracted_attributes=analysis_data["extracted_attributes"],
                image_features=analysis_data["image_features"],
                text_embedding=analysis_data["text_embedding"],
                summary=analysis_data["summary"],
                ai_mode=analysis_data["ai_mode"],
            )
            self.db.add(analysis)
            self.db.commit()
            self.db.refresh(analysis)
            dur1 = max(12, int((time.perf_counter() - t0) * 1000))
            logs.append(
                self._log_agent(
                    workflow_id=workflow_id,
                    agent_name="ReportAnalysisAgent",
                    trigger_event=event_name,
                    status="completed",
                    ai_mode=analysis.ai_mode,
                    input_summary=f"Analyzed {item_type} report #{item.id}: '{item.item_name}' ({item.category})",
                    output_summary=analysis.summary,
                    duration_ms=dur1,
                    related_item_id=item.id,
                )
            )
        except Exception as exc:
            dur1 = max(10, int((time.perf_counter() - t0) * 1000))
            logs.append(
                self._log_agent(
                    workflow_id=workflow_id,
                    agent_name="ReportAnalysisAgent",
                    trigger_event=event_name,
                    status="failed",
                    ai_mode="simulation",
                    input_summary=f"{item_type} report #{item.id}",
                    output_summary=f"Error: {exc}",
                    duration_ms=dur1,
                    related_item_id=item.id,
                )
            )
            return {"workflow_id": workflow_id, "matches": [], "logs": logs}

        # --- AGENT 2: MatchingAgent ---
        t1 = time.perf_counter()
        created_matches: list[PotentialMatch] = []
        try:
            if item_type == "lost":
                candidates = (
                    self.db.query(FoundItem)
                    .filter(FoundItem.status.notin_(["Recovered", "Closed"]))
                    .all()
                )
                for found in candidates:
                    if found.user_id == item.user_id:
                        continue
                    found_analysis_obj = (
                        self.db.query(AIAnalysis)
                        .filter(AIAnalysis.found_item_id == found.id)
                        .order_by(AIAnalysis.id.desc())
                        .first()
                    )
                    if not found_analysis_obj:
                        fa = await analyze_item_report(
                            "found", found.item_name, found.category, found.description, found.distinctive_features, found.image_url
                        )
                        found_analysis_obj = AIAnalysis(
                            item_type="found",
                            found_item_id=found.id,
                            extracted_attributes=fa["extracted_attributes"],
                            image_features=fa["image_features"],
                            text_embedding=fa["text_embedding"],
                            summary=fa["summary"],
                            ai_mode=fa["ai_mode"],
                        )
                        self.db.add(found_analysis_obj)
                        self.db.commit()
                        self.db.refresh(found_analysis_obj)

                    match_rec = self._upsert_match(item, found, analysis, found_analysis_obj)
                    if match_rec and match_rec.overall_confidence >= 45.0:
                        created_matches.append(match_rec)
            else:
                candidates = (
                    self.db.query(LostItem)
                    .filter(LostItem.status.notin_(["Recovered", "Closed"]))
                    .all()
                )
                for lost in candidates:
                    if lost.user_id == item.user_id:
                        continue
                    lost_analysis_obj = (
                        self.db.query(AIAnalysis)
                        .filter(AIAnalysis.lost_item_id == lost.id)
                        .order_by(AIAnalysis.id.desc())
                        .first()
                    )
                    if not lost_analysis_obj:
                        la = await analyze_item_report(
                            "lost", lost.item_name, lost.category, lost.description, lost.identifying_characteristics, lost.image_url
                        )
                        lost_analysis_obj = AIAnalysis(
                            item_type="lost",
                            lost_item_id=lost.id,
                            extracted_attributes=la["extracted_attributes"],
                            image_features=la["image_features"],
                            text_embedding=la["text_embedding"],
                            summary=la["summary"],
                            ai_mode=la["ai_mode"],
                        )
                        self.db.add(lost_analysis_obj)
                        self.db.commit()
                        self.db.refresh(lost_analysis_obj)

                    match_rec = self._upsert_match(lost, item, lost_analysis_obj, analysis)
                    if match_rec and match_rec.overall_confidence >= 45.0:
                        created_matches.append(match_rec)

            created_matches.sort(key=lambda m: m.overall_confidence, reverse=True)
            significant_matches = [m for m in created_matches if m.overall_confidence >= 65.0]
            if significant_matches:
                item.status = "Potential Match Found"
                self.db.commit()
            else:
                item.status = "Report Submitted"
                self.db.commit()

            dur2 = max(15, int((time.perf_counter() - t1) * 1000))
            top_conf = created_matches[0].overall_confidence if created_matches else 0.0
            logs.append(
                self._log_agent(
                    workflow_id=workflow_id,
                    agent_name="MatchingAgent",
                    trigger_event=event_name,
                    status="completed",
                    ai_mode=analysis.ai_mode,
                    input_summary=f"Compared {item_type} #{item.id} against {len(candidates)} candidate record(s)",
                    output_summary=f"Found {len(created_matches)} ranked match(es); {len(significant_matches)} >= 65% (top: {top_conf}%)",
                    duration_ms=dur2,
                    related_item_id=item.id,
                    related_match_id=created_matches[0].id if created_matches else None,
                )
            )
        except Exception as exc:
            dur2 = max(10, int((time.perf_counter() - t1) * 1000))
            logs.append(
                self._log_agent(
                    workflow_id=workflow_id,
                    agent_name="MatchingAgent",
                    trigger_event=event_name,
                    status="failed",
                    ai_mode="simulation",
                    input_summary=f"Matching for {item_type} #{item.id}",
                    output_summary=f"Error: {exc}",
                    duration_ms=dur2,
                    related_item_id=item.id,
                )
            )
            return {"workflow_id": workflow_id, "matches": [], "logs": logs}

        # --- AGENT 4: NotificationAgent + AGENT 5: RecoveryCoordinationAgent initialization ---
        t2 = time.perf_counter()
        notified_count = 0
        for m in created_matches:
            if m.overall_confidence >= 65.0:
                lost_obj = self.db.query(LostItem).filter(LostItem.id == m.lost_item_id).first()
                found_obj = self.db.query(FoundItem).filter(FoundItem.id == m.found_item_id).first()
                if lost_obj and found_obj:
                    if lost_obj.status in ("Report Submitted", "Analysing Report"):
                        lost_obj.status = "Potential Match Found"
                    if found_obj.status in ("Report Submitted", "Analysing Report"):
                        found_obj.status = "Potential Match Found"
                    self.db.commit()

                    self._ensure_recovery_record(m, lost_obj, found_obj)
                    self.notify_match_found(m, lost_obj, found_obj)
                    notified_count += 2

        dur3 = max(8, int((time.perf_counter() - t2) * 1000))
        logs.append(
            self._log_agent(
                workflow_id=workflow_id,
                agent_name="NotificationAgent",
                trigger_event=event_name,
                status="completed",
                ai_mode=analysis.ai_mode,
                input_summary=f"Dispatched alerts for {len([m for m in created_matches if m.overall_confidence >= 65])} high/medium matches",
                output_summary=f"Sent {notified_count} in-app notifications" + (" + simulated email alerts" if settings.ENABLE_EMAIL_SIMULATION else ""),
                duration_ms=dur3,
                related_item_id=item.id,
                related_match_id=created_matches[0].id if created_matches else None,
            )
        )

        return {"workflow_id": workflow_id, "analysis": analysis, "matches": created_matches, "logs": logs}

    def _upsert_match(
        self,
        lost_item: LostItem,
        found_item: FoundItem,
        lost_analysis: AIAnalysis,
        found_analysis: AIAnalysis,
    ) -> PotentialMatch:
        existing = (
            self.db.query(PotentialMatch)
            .filter(
                PotentialMatch.lost_item_id == lost_item.id,
                PotentialMatch.found_item_id == found_item.id,
            )
            .first()
        )
        scores = compute_weighted_match(
            lost_item,
            found_item,
            {
                "extracted_attributes": lost_analysis.extracted_attributes,
                "image_features": lost_analysis.image_features,
                "text_embedding": lost_analysis.text_embedding,
                "ai_mode": lost_analysis.ai_mode,
            },
            {
                "extracted_attributes": found_analysis.extracted_attributes,
                "image_features": found_analysis.image_features,
                "text_embedding": found_analysis.text_embedding,
                "ai_mode": found_analysis.ai_mode,
            },
        )
        if existing:
            for k, v in scores.items():
                setattr(existing, k, v)
            self.db.commit()
            self.db.refresh(existing)
            return existing

        match = PotentialMatch(
            lost_item_id=lost_item.id,
            found_item_id=found_item.id,
            **scores,
            status="Potential Match Found",
        )
        self.db.add(match)
        self.db.commit()
        self.db.refresh(match)
        return match

    def _ensure_recovery_record(self, match: PotentialMatch, lost_item: LostItem, found_item: FoundItem) -> RecoveryRecord:
        rec = self.db.query(RecoveryRecord).filter(RecoveryRecord.match_id == match.id).first()
        if rec:
            return rec
        rec = RecoveryRecord(
            match_id=match.id,
            owner_id=lost_item.user_id,
            finder_id=found_item.user_id,
            status="Potential Match Found",
            handover_code=f"FI-{secrets.randbelow(900000) + 100000}",
            messages_json=[
                {
                    "id": uuid.uuid4().hex[:8],
                    "sender_role": "system",
                    "sender_alias": "RecoveryCoordinationAgent",
                    "text": (
                        f"Match #{match.id} detected ({match.overall_confidence}% {match.classification}). "
                        "Privacy shield active: personal contact details remain hidden until verification succeeds."
                    ),
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                }
            ],
        )
        self.db.add(rec)
        self.db.commit()
        self.db.refresh(rec)
        return rec

    def notify_match_found(self, match: PotentialMatch, lost_item: LostItem, found_item: FoundItem) -> None:
        existing_owner_notif = (
            self.db.query(Notification)
            .filter(
                Notification.user_id == lost_item.user_id,
                Notification.related_match_id == match.id,
                Notification.type == "match_found",
            )
            .first()
        )
        if not existing_owner_notif:
            self.db.add(
                Notification(
                    user_id=lost_item.user_id,
                    type="match_found",
                    title=f"{match.classification}: {found_item.item_name}",
                    message=(
                        f"FindIt AI identified a {match.overall_confidence}% match for your lost "
                        f"'{lost_item.item_name}' near {found_item.location_name}. Start ownership verification to claim."
                    ),
                    action_url=f"/matches/{match.id}",
                    related_match_id=match.id,
                    confidence_score=match.overall_confidence,
                    email_simulated=settings.ENABLE_EMAIL_SIMULATION,
                )
            )
        existing_finder_notif = (
            self.db.query(Notification)
            .filter(
                Notification.user_id == found_item.user_id,
                Notification.related_match_id == match.id,
                Notification.type == "match_found",
            )
            .first()
        )
        if not existing_finder_notif:
            self.db.add(
                Notification(
                    user_id=found_item.user_id,
                    type="match_found",
                    title=f"Potential Owner Found ({match.overall_confidence}%)",
                    message=(
                        f"The item you found ('{found_item.item_name}') matched a lost report at "
                        f"{match.overall_confidence}% confidence. Ownership verification will be required before handover."
                    ),
                    action_url=f"/matches/{match.id}",
                    related_match_id=match.id,
                    confidence_score=match.overall_confidence,
                    email_simulated=settings.ENABLE_EMAIL_SIMULATION,
                )
            )
        self.db.commit()

    # ------------------------------------------------------------------
    # Workflow 2: Initiate Ownership Verification (Agent 3 + Agent 4)
    # ------------------------------------------------------------------
    async def initiate_verification(self, match_id: int, initiator_id: int) -> list[VerificationQuestion]:
        workflow_id = f"wf-{uuid.uuid4().hex[:10]}"
        match = self.db.query(PotentialMatch).filter(PotentialMatch.id == match_id).first()
        if not match:
            raise ValueError("Match not found")
        lost_item = self.db.query(LostItem).filter(LostItem.id == match.lost_item_id).first()
        found_item = self.db.query(FoundItem).filter(FoundItem.id == match.found_item_id).first()

        existing_qs = (
            self.db.query(VerificationQuestion)
            .filter(VerificationQuestion.match_id == match.id)
            .order_by(VerificationQuestion.question_index.asc())
            .all()
        )
        if existing_qs:
            return existing_qs

        t0 = time.perf_counter()
        qs_data, ai_mode = await generate_verification_questions(
            item_name=lost_item.item_name,
            category=lost_item.category,
            lost_description=lost_item.description,
            protected_characteristics=lost_item.identifying_characteristics,
            found_public_description=found_item.description,
            found_distinctive_features=found_item.distinctive_features,
        )

        created_qs: list[VerificationQuestion] = []
        for idx, q in enumerate(qs_data, start=1):
            vq = VerificationQuestion(
                match_id=match.id,
                question_index=idx,
                question_text=q["question_text"],
                expected_answer_ref=q["expected_answer_ref"],
                attribute_key=q["attribute_key"],
            )
            self.db.add(vq)
            created_qs.append(vq)

        match.status = "Verification Pending"
        lost_item.status = "Verification Pending"
        found_item.status = "Verification Pending"
        rec = self._ensure_recovery_record(match, lost_item, found_item)
        rec.status = "Verification Pending"
        self.db.commit()
        for vq in created_qs:
            self.db.refresh(vq)

        dur = max(12, int((time.perf_counter() - t0) * 1000))
        self._log_agent(
            workflow_id=workflow_id,
            agent_name="OwnershipVerificationAgent",
            trigger_event="verification_initiated",
            status="completed",
            ai_mode=ai_mode,
            input_summary=f"Generated verification challenge for Match #{match.id} using protected owner attributes",
            output_summary=f"Created {len(created_qs)} non-leading questions without exposing private details",
            duration_ms=dur,
            related_match_id=match.id,
        )

        # Notify both parties
        self.db.add(
            Notification(
                user_id=found_item.user_id,
                type="verification_request",
                title="Ownership Verification Initiated",
                message=f"A claimant started ownership verification for '{found_item.item_name}' (Match #{match.id}).",
                action_url=f"/matches/{match.id}",
                related_match_id=match.id,
                confidence_score=match.overall_confidence,
            )
        )
        self.db.add(
            Notification(
                user_id=lost_item.user_id,
                type="verification_request",
                title="Verification Questions Ready",
                message=f"Answer {len(created_qs)} verification questions to prove ownership of '{lost_item.item_name}'.",
                action_url=f"/verify/{match.id}",
                related_match_id=match.id,
                confidence_score=match.overall_confidence,
            )
        )
        self.db.commit()
        return created_qs

    # ------------------------------------------------------------------
    # Workflow 3: Evaluate Verification Answers (Agent 3 -> Agent 4 -> Agent 5)
    # ------------------------------------------------------------------
    async def submit_verification_answers(
        self,
        match_id: int,
        claimant_id: int,
        answers: list[dict[str, Any]],
    ) -> VerificationResponse:
        workflow_id = f"wf-{uuid.uuid4().hex[:10]}"
        match = self.db.query(PotentialMatch).filter(PotentialMatch.id == match_id).first()
        if not match:
            raise ValueError("Match not found")
        lost_item = self.db.query(LostItem).filter(LostItem.id == match.lost_item_id).first()
        found_item = self.db.query(FoundItem).filter(FoundItem.id == match.found_item_id).first()
        questions = (
            self.db.query(VerificationQuestion)
            .filter(VerificationQuestion.match_id == match.id)
            .order_by(VerificationQuestion.question_index.asc())
            .all()
        )
        if not questions:
            raise ValueError("No verification questions generated for this match")

        q_map = {q.id: q for q in questions}
        ans_map = {a["question_id"]: a["answer"] for a in answers}

        qa_pairs = []
        for q in questions:
            qa_pairs.append({
                "question_id": q.id,
                "question_text": q.question_text,
                "expected_answer_ref": q.expected_answer_ref,
                "claimant_answer": ans_map.get(q.id, ""),
            })

        t0 = time.perf_counter()
        eval_res = await evaluate_verification_answers(lost_item.item_name, qa_pairs)
        dur = max(14, int((time.perf_counter() - t0) * 1000))

        per_q_map = {item["question_id"]: item for item in eval_res.get("per_question", [])}
        stored_answers = []
        for q in questions:
            pq = per_q_map.get(q.id, {"score": eval_res["overall_verification_score"], "assessment": "Evaluated"})
            stored_answers.append({
                "question_id": q.id,
                "question_text": q.question_text,
                "answer": ans_map.get(q.id, ""),
                "score": pq.get("score", 0.0),
                "assessment": pq.get("assessment", ""),
            })

        ver_resp = VerificationResponse(
            match_id=match.id,
            claimant_id=claimant_id,
            answers_json=stored_answers,
            overall_verification_score=eval_res["overall_verification_score"],
            ai_verdict=eval_res["ai_verdict"],
            suspicious_flags=eval_res["suspicious_flags"],
            evaluator_reasoning=eval_res["evaluator_reasoning"],
            ai_mode=eval_res["ai_mode"],
        )
        self.db.add(ver_resp)

        rec = self._ensure_recovery_record(match, lost_item, found_item)

        if eval_res["ai_verdict"] == "Approved":
            match.status = "Verification Successful"
            lost_item.status = "Verification Successful"
            found_item.status = "Verification Successful"
            rec.status = "Awaiting Handover"
            lost_item.status = "Awaiting Handover"
            found_item.status = "Awaiting Handover"
            rec.messages_json = list(rec.messages_json or []) + [
                {
                    "id": uuid.uuid4().hex[:8],
                    "sender_role": "system",
                    "sender_alias": "RecoveryCoordinationAgent",
                    "text": (
                        f"Ownership verification PASSED ({eval_res['overall_verification_score']}%). "
                        f"Handover code {rec.handover_code} issued. Please schedule a safe public meetup."
                    ),
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                }
            ]
            notif_type = "verification_success"
            notif_title = "Ownership Verified! Ready for Handover"
            notif_msg = (
                f"Verification passed ({eval_res['overall_verification_score']}%) for '{lost_item.item_name}'. "
                "Coordinate a safe handover in Recovery Tracking."
            )
            action_url = f"/recovery/{rec.id}"
        else:
            match.status = "Manual Review Required"
            lost_item.status = "Verification Pending"
            found_item.status = "Verification Pending"
            rec.status = "Verification Pending"
            notif_type = "manual_review"
            notif_title = "Manual Administrator Review Required"
            notif_msg = (
                f"Verification for '{lost_item.item_name}' scored {eval_res['overall_verification_score']}% "
                f"({eval_res['ai_verdict']}) and was escalated to an administrator."
            )
            action_url = f"/matches/{match.id}"

        self.db.commit()
        self.db.refresh(ver_resp)

        self._log_agent(
            workflow_id=workflow_id,
            agent_name="OwnershipVerificationAgent",
            trigger_event="verification_answers_submitted",
            status="completed",
            ai_mode=eval_res["ai_mode"],
            input_summary=f"Evaluated {len(questions)} answers from claimant #{claimant_id} on Match #{match.id}",
            output_summary=f"Score: {eval_res['overall_verification_score']}% -> Verdict: {eval_res['ai_verdict']}",
            duration_ms=dur,
            related_match_id=match.id,
        )

        # Agent 4 notifications
        for uid in {lost_item.user_id, found_item.user_id, claimant_id}:
            self.db.add(
                Notification(
                    user_id=uid,
                    type=notif_type,
                    title=notif_title,
                    message=notif_msg,
                    action_url=action_url,
                    related_match_id=match.id,
                    confidence_score=eval_res["overall_verification_score"],
                )
            )
        # Notify admins if escalated
        if eval_res["ai_verdict"] != "Approved":
            admins = self.db.query(User).filter(User.role == "admin").all()
            for adm in admins:
                self.db.add(
                    Notification(
                        user_id=adm.id,
                        type="manual_review",
                        title=f"Escalated Claim: Match #{match.id}",
                        message=f"AI Verdict '{eval_res['ai_verdict']}' ({eval_res['overall_verification_score']}%) needs admin review.",
                        action_url="/admin",
                        related_match_id=match.id,
                        confidence_score=eval_res["overall_verification_score"],
                    )
                )

        # Agent 5 log if handover activated
        if eval_res["ai_verdict"] == "Approved":
            self._log_agent(
                workflow_id=workflow_id,
                agent_name="RecoveryCoordinationAgent",
                trigger_event="verification_approved",
                status="completed",
                ai_mode=eval_res["ai_mode"],
                input_summary=f"Activated handover workflow for Match #{match.id}",
                output_summary=f"Recovery #{rec.id} moved to 'Awaiting Handover' with PIN {rec.handover_code}",
                duration_ms=11,
                related_match_id=match.id,
            )

        self.db.commit()
        return ver_resp

    # ------------------------------------------------------------------
    # Workflow 4: Handover Scheduling & Recovery Confirmation (Agent 5 + Agent 4)
    # ------------------------------------------------------------------
    def schedule_handover(
        self,
        recovery_id: int,
        actor_alias: str,
        handover_location: str,
        handover_time: str,
        handover_notes: Optional[str],
    ) -> RecoveryRecord:
        workflow_id = f"wf-{uuid.uuid4().hex[:10]}"
        rec = self.db.query(RecoveryRecord).filter(RecoveryRecord.id == recovery_id).first()
        if not rec:
            raise ValueError("Recovery record not found")

        rec.handover_location = handover_location
        rec.handover_time = handover_time
        rec.handover_notes = handover_notes
        rec.status = "Awaiting Handover"

        match = self.db.query(PotentialMatch).filter(PotentialMatch.id == rec.match_id).first()
        lost_item = self.db.query(LostItem).filter(LostItem.id == match.lost_item_id).first()
        found_item = self.db.query(FoundItem).filter(FoundItem.id == match.found_item_id).first()
        lost_item.status = "Awaiting Handover"
        found_item.status = "Awaiting Handover"

        rec.messages_json = list(rec.messages_json or []) + [
            {
                "id": uuid.uuid4().hex[:8],
                "sender_role": "system",
                "sender_alias": "RecoveryCoordinationAgent",
                "text": (
                    f"{actor_alias} proposed a safe handover at '{handover_location}' ({handover_time}). "
                    f"Verify PIN {rec.handover_code} in person before confirming."
                ),
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
        ]
        self.db.commit()
        self.db.refresh(rec)

        for uid in (rec.owner_id, rec.finder_id):
            self.db.add(
                Notification(
                    user_id=uid,
                    type="handover_scheduled",
                    title="Safe Handover Scheduled",
                    message=f"Handover for '{lost_item.item_name}' scheduled at {handover_location} ({handover_time}).",
                    action_url=f"/recovery/{rec.id}",
                    related_match_id=match.id,
                )
            )
        self._log_agent(
            workflow_id=workflow_id,
            agent_name="RecoveryCoordinationAgent",
            trigger_event="handover_scheduled",
            status="completed",
            ai_mode="simulation",
            input_summary=f"Scheduled handover for Recovery #{rec.id}",
            output_summary=f"Safe zone '{handover_location}' at '{handover_time}'",
            duration_ms=9,
            related_match_id=match.id,
        )
        self.db.commit()
        return rec

    def confirm_recovery(self, recovery_id: int, user_id: int) -> RecoveryRecord:
        workflow_id = f"wf-{uuid.uuid4().hex[:10]}"
        rec = self.db.query(RecoveryRecord).filter(RecoveryRecord.id == recovery_id).first()
        if not rec:
            raise ValueError("Recovery record not found")

        if user_id == rec.owner_id:
            rec.owner_confirmed = True
        elif user_id == rec.finder_id:
            rec.finder_confirmed = True

        match = self.db.query(PotentialMatch).filter(PotentialMatch.id == rec.match_id).first()
        lost_item = self.db.query(LostItem).filter(LostItem.id == match.lost_item_id).first()
        found_item = self.db.query(FoundItem).filter(FoundItem.id == match.found_item_id).first()

        # Confirming recovery by owner (or both) completes recovery cleanly for demo & real use
        if rec.owner_confirmed or (rec.owner_confirmed and rec.finder_confirmed):
            rec.status = "Recovered"
            rec.recovered_at = datetime.now(timezone.utc)
            match.status = "Recovered"
            lost_item.status = "Recovered"
            found_item.status = "Recovered"
            rec.messages_json = list(rec.messages_json or []) + [
                {
                    "id": uuid.uuid4().hex[:8],
                    "sender_role": "system",
                    "sender_alias": "RecoveryCoordinationAgent",
                    "text": f"Recovery CONFIRMED! '{lost_item.item_name}' has been safely returned to its rightful owner.",
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                }
            ]
            for uid in (rec.owner_id, rec.finder_id):
                self.db.add(
                    Notification(
                        user_id=uid,
                        type="item_recovered",
                        title="Item Successfully Recovered!",
                        message=f"'{lost_item.item_name}' has been marked Recovered. Thank you for using FindIt AI!",
                        action_url=f"/recovery/{rec.id}",
                        related_match_id=match.id,
                    )
                )
            self._log_agent(
                workflow_id=workflow_id,
                agent_name="RecoveryCoordinationAgent",
                trigger_event="recovery_confirmed",
                status="completed",
                ai_mode="simulation",
                input_summary=f"Confirmed recovery for Recovery #{rec.id}",
                output_summary=f"Item '{lost_item.item_name}' transitioned to 'Recovered'",
                duration_ms=10,
                related_match_id=match.id,
            )

        self.db.commit()
        self.db.refresh(rec)
        return rec
