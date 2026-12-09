# FindIt AI — Intelligent Agentic Lost & Found Platform

FindIt AI is a full-stack, AI-powered, multi-agent Lost & Found platform that automates item analysis, multi-modal matching, zero-leak ownership verification, notifications, and safe recovery coordination.

---

## Key Features

- **Multi-Modal AI Matching Engine** (`backend/app/ai_engine.py`):
  - **Image Similarity (30%)**: RGB color histogram cosine similarity, 8×8 perceptual average hashing (`ahash`), and dominant color extraction (or Gemini Vision multimodal analysis when `GEMINI_API_KEY` is configured).
  - **Description Similarity (30%)**: Semantic synonym-normalized embeddings & attribute overlap (or Gemini `text-embedding-004`).
  - **Location Compatibility (20%)**: Haversine geographical distance decay.
  - **Timestamp Compatibility (10%)**: Lost-to-found chronological plausibility scoring.
  - **Category Match (10%)**: Exact and related-category graph scoring.
  - **Classifications**: Strong Match (`85–100%`), Possible Match (`65–84%`), Low Confidence (`< 65%`).
- **5-Agent Autonomous Workflow** (`backend/app/orchestrator.py`):
  1. `ReportAnalysisAgent`
  2. `MatchingAgent`
  3. `OwnershipVerificationAgent`
  4. `NotificationAgent`
  5. `RecoveryCoordinationAgent`
- **Zero-Leak Ownership Verification**:
  - Generates 3–5 challenge questions strictly from the owner's private `identifying_characteristics` and never from publicly visible found-item attributes.
  - Flags suspicious/inconsistent answers and escalates uncertain cases to administrator review.
- **Clearly-Labelled Local Simulation Mode**:
  - Works out of the box with zero paid API keys. When `GEMINI_API_KEY` is unset, the UI and API explicitly label all inference as `Local Simulation Mode`.
- **Hackathon Live Demo Console** (`/demo`):
  - Preloaded with 6 lost items, 6 found items, generated item images, multi-tier matches, notifications, an escalated suspicious claim, and a recovered passport record.
  - Includes a **10-Step Black Laptop Bag Live Scenario** runner and 1-click persona switcher (Owner, Finder, Admin).

---

## Project Structure

```text
├── .env.example
├── README.md
├── ARCHITECTURE.md
├── API_DOCS.md
├── backend/
│   ├── requirements.txt
│   ├── app/
│   │   ├── main.py           # FastAPI routes & lifecycle
│   │   ├── config.py         # Environment settings
│   │   ├── database.py       # SQLAlchemy engine & session (SQLite default / PostgreSQL ready)
│   │   ├── models.py         # 10 relational database models
│   │   ├── schemas.py        # Pydantic validation schemas
│   │   ├── security.py       # PBKDF2 hashing, JWT auth, rate limiting, upload validation
│   │   ├── ai_engine.py      # Gemini API + Local Simulation AI Engine
│   │   ├── orchestrator.py   # Centralized 5-Agent Orchestrator
│   │   ├── serializers.py    # Privacy-preserving DTO serializers
│   │   └── demo_seed.py      # Realistic sample data & Pillow demo photo generator
│   └── tests/
│       └── test_end_to_end.py
└── frontend/
    ├── package.json
    ├── tailwind.config.js
    ├── vite.config.js
    └── src/
        ├── api.js
        ├── App.jsx
        ├── context/AuthContext.jsx
        ├── components/
        └── pages/
```

---

## Local Installation & Running

### 1. Environment Configuration
Copy `.env.example` to `backend/.env` (optional — defaults work out-of-the-box for local demo):
```bash
cp .env.example backend/.env
```
- Leave `GEMINI_API_KEY` blank to run in `Local Simulation Mode`, or add a Google Gemini API key to enable live Gemini inference.
- `DATABASE_URL` defaults to local SQLite (`sqlite:///./findit_ai.db`). Set a PostgreSQL URL (e.g., `postgresql://postgres:postgres@localhost:5432/findit_ai`) to use PostgreSQL.

### 2. Start Backend (FastAPI)
```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
Interactive OpenAPI docs will be available at `http://localhost:8000/docs`.

### 3. Start Frontend (React + Vite)
In a new terminal:
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173` in your browser and click **Try Live Demo**.

### 4. Demo Accounts
| Persona | Email | Password | Role |
|---|---|---|---|
| Maya Chen (Owner) | `maya@findit.ai` | `Demo123!` | `user` |
| Liam Patel (Finder) | `liam@findit.ai` | `Demo123!` | `user` |
| Dr. Elena Vance (Admin) | `admin@findit.ai` | `Admin123!` | `admin` |

---

## Running Tests
```bash
cd backend
.\.venv\Scripts\python.exe -m pytest tests/test_end_to_end.py -v
```
