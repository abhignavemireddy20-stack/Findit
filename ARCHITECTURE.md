# FindIt AI — System Architecture

## 1. High-Level Overview

FindIt AI separates responsibilities across three tiers:
1. **React + Vite SPA (`frontend/`)**: Responsive Tailwind + Framer Motion UI communicating over REST + JWT bearer auth, proxied cleanly to `/api` and `/uploads`.
2. **FastAPI REST & Orchestration Layer (`backend/app/`)**: Stateless JWT authentication, strict Pydantic input validation, Pillow image verification, rate limiting, and the centralized `AgentOrchestrator`.
3. **Relational Persistence (`SQLAlchemy 2.0`)**: 10 normalized tables supporting SQLite (zero-config local/demo) and PostgreSQL (`DATABASE_URL`).

## 2. Centralized 5-Agent Workflow

```text
User Submits Report (Lost or Found)
        │
        ▼
[AgentOrchestrator] ──► Agent 1: ReportAnalysisAgent
        │                  • Extracts attributes (color, brand, material, object type)
        │                  • Computes RGB color histogram + 8x8 perceptual ahash + text embedding
        │                  • Persists AIAnalysis
        ▼
                     ──► Agent 2: MatchingAgent
        │                  • Compares against active opposite-type reports
        │                  • Weighted score: Image(30%) + Desc(30%) + Geo(20%) + Time(10%) + Cat(10%)
        │                  • Persists PotentialMatches (never auto-approves ownership)
        ▼
                     ──► Agent 4: NotificationAgent + Agent 5 init
                           • Alerts owner & finder for matches >= 65%
                           • Initializes RecoveryRecord in 'Potential Match Found'

Claimant Clicks "Start Ownership Verification"
        │
        ▼
[AgentOrchestrator] ──► Agent 3: OwnershipVerificationAgent
        │                  • Generates 3-5 questions from owner's private identifying_characteristics
        │                  • Filters out details already visible in public found listing
        │                  • Evaluates answers -> Approved (>=75%, 0 flags) OR Escalated to Admin
        ▼
                     ──► Agent 5: RecoveryCoordinationAgent
                           • Issues 6-digit Handover PIN
                           • Coordinates privacy-shielded relay chat & safe public meetup
                           • Marks Recovery, Match, LostItem, FoundItem -> 'Recovered'
```

## 3. Database Schema (10 Core Tables)

- `users`: Auth credentials (`pbkdf2_sha256`), roles (`user`, `admin`), private phone (masked in DTOs).
- `lost_items`: Public item metadata + protected `identifying_characteristics`.
- `found_items`: Public item metadata + `distinctive_features`, `current_status`, `handover_preference`.
- `ai_analyses`: Extracted JSON attributes, image histograms/hashes, vector embeddings, `ai_mode`.
- `potential_matches`: Multi-signal confidence breakdown, `distance_km`, `classification`, `status`, admin review fields.
- `verification_questions`: Generated questions + protected `expected_answer_ref` (never serialized publicly).
- `verification_responses`: Claimant answers, score, `ai_verdict`, `suspicious_flags`, `evaluator_reasoning`.
- `notifications`: In-app alert feed with read status, action URLs, and simulated email flag.
- `recovery_records`: 8-stage status, handover schedule, PIN, privacy-shielded message log, dual confirmations.
- `agent_execution_logs`: Audit trail of every agent execution (`workflow_id`, `agent_name`, `duration_ms`, `ai_mode`, summaries).

## 4. Security & Privacy Controls

- **Zero-Leak Verification**: `serialize_lost_item` omits `identifying_characteristics` for all non-owner/non-admin viewers; `serialize_question` omits `expected_answer_ref`.
- **Contact Privacy**: `mask_phone` masks phone numbers (`***-***-1234`), and public listings display short aliases (`Maya C.`).
- **Upload Validation**: Enforces `.png/.jpg/.jpeg/.webp`, max 5 MB, and verifies image bytes via `PIL.Image.verify()`.
- **Rate Limiting**: Sliding-window rate limits on `/api/auth/*` and `/api/uploads/image`.
