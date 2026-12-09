# FindIt AI — REST API Documentation

Base URL (local): `http://localhost:8000`
Interactive Swagger UI: `http://localhost:8000/docs`

All protected routes require header:
`Authorization: Bearer <access_token>`

---

## Health & System
- `GET /api/health` — Returns service health, active AI mode (`gemini` or `simulation`), database backend, and item counts.

## Authentication
- `POST /api/auth/register` — Register user (`name`, `email`, `password`, optional `phone`, `city`). Returns JWT + masked user profile.
- `POST /api/auth/login` — Authenticate with `email` & `password`.
- `POST /api/auth/demo-login/{persona}` — Instant hackathon login (`owner`, `finder`, `sofia`, `admin`).
- `GET /api/auth/me` — Fetch current authenticated user profile.

## Uploads
- `POST /api/uploads/image` — Multipart file upload (`file`), validates extension/MIME/5MB limit and returns `{ "image_url": "/uploads/..." }`.

## Lost & Found Reports
- `POST /api/lost-items` — Submit lost item report and automatically trigger `ReportAnalysisAgent` → `MatchingAgent` → `NotificationAgent`.
- `GET /api/lost-items?mine_only=&category=&search=` — List lost items (`identifying_characteristics` stripped unless owner/admin).
- `GET /api/lost-items/{id}` — Retrieve single lost item.
- `POST /api/found-items` — Submit found item report and trigger matching pipeline.
- `GET /api/found-items?mine_only=&category=&search=` — List found items.

## AI Matches
- `GET /api/matches?min_confidence=&classification=&mine_only=` — List ranked matches with all 5 sub-scores.
- `GET /api/matches/{id}` — Detailed side-by-side match breakdown.
- `POST /api/matches/{id}/decision?decision=accept|reject` — Accept candidate for verification or reject false positive.

## Ownership Verification
- `POST /api/matches/{id}/verify/start` — Invokes `OwnershipVerificationAgent` to generate 3–5 non-leading protected questions.
- `GET /api/matches/{id}/verify/questions` — Retrieve questions (without ground-truth answers).
- `POST /api/matches/{id}/verify/submit` — Submit `{ "answers": [{ "question_id": int, "answer": str }] }` for AI evaluation & verdict (`Approved` / `Manual Review Required` / `Suspicious`).
- `GET /api/matches/{id}/verify/history` — View evaluation history for a match.

## Notifications
- `GET /api/notifications` — List current user's notifications.
- `POST /api/notifications/{id}/read` — Mark single notification read.
- `POST /api/notifications/read-all` — Mark all notifications read.

## Recovery Coordination
- `GET /api/recoveries` — List user's recovery journeys.
- `GET /api/recoveries/{id}` — Get recovery journey, 8-stage status, handover PIN (post-verification), and privacy-shielded messages.
- `POST /api/recoveries/{id}/schedule` — Schedule public safe handover (`handover_location`, `handover_time`, `handover_notes`).
- `POST /api/recoveries/{id}/messages` — Post message to privacy-protected relay channel.
- `POST /api/recoveries/{id}/confirm` — Confirm successful recovery (transitions statuses to `Recovered`).
- `POST /api/recoveries/{id}/close` — Close recovery record.

## Analytics & Admin
- `GET /api/analytics/overview` — Platform KPIs, category stats, confidence bands, and recent agent logs.
- `GET /api/admin/overview` — Admin-only view of all matches, flagged verifications, reports, users, and agent logs.
- `POST /api/admin/matches/{id}/review` — Admin decision (`approve` / `reject`) with `admin_notes`.
- `PATCH /api/admin/users/{id}` — Update user `role` or `is_active`.

## Hackathon Demo Mode
- `GET /api/demo/accounts` — List demo personas.
- `POST /api/demo/reset` — Reset and re-seed initial demo dataset.
- `POST /api/demo/run-laptop-scenario` — Execute the full 10-step Black Laptop Bag recovery scenario live.
