# FindIt AI — Intelligent Agentic Lost & Found Platform

[![CI](https://github.com/abhignavemireddy20-stack/Findit/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/abhignavemireddy20-stack/Findit/actions/workflows/ci.yml)

FindIt AI is a full-stack Lost & Found application that helps connect people who have lost items with people who have found them. It combines image and text analysis, location and time signals, candidate matching, private ownership verification, and guided recovery coordination.

The project includes a React + Vite frontend, a FastAPI backend, SQLAlchemy persistence, and a five-agent workflow orchestrated by the backend.

## Highlights

- **Multi-signal matching:** combines image similarity, description similarity, geographic distance, time compatibility, and category compatibility.
- **Weighted matching score:** Image (30%), Description (30%), Location (20%), Time (10%), and Category (10%).
- **Image analysis:** local image features include dominant-color extraction, a 24-bin RGB histogram, and an 8×8 perceptual average hash.
- **Text analysis:** synonym normalization and locally computed text features support matching in simulation mode.
- **Optional Gemini integration:** configure `GEMINI_API_KEY` to enable the Gemini-powered analysis paths supported by the application.
- **Five-agent workflow:** report analysis, matching, ownership verification, notifications, and recovery coordination.
- **Private ownership verification:** generates challenge questions from owner-only identifying details; uncertain or suspicious cases can be escalated for administrator review.
- **Recovery coordination:** supports handover scheduling, a relay-style message flow, handover PINs, and recovery status tracking.
- **Local Simulation Mode:** the application can be explored without a paid API key; the UI and API identify this mode explicitly.
- **Demo console:** includes seeded sample records, demo personas, and a guided 10-step Black Laptop Bag scenario.

## How matching works

The matching engine evaluates five signals and combines them into an overall score:

| Signal | Weight | What it considers |
| --- | ---: | --- |
| Image | 30% | Color histogram, perceptual hash, and image attributes |
| Description | 30% | Normalized terms and extracted attributes |
| Location | 20% | Geographic distance using the Haversine formula |
| Time | 10% | Chronological compatibility of lost and found reports |
| Category | 10% | Exact and related category compatibility |

The application classifies candidate matches as Strong Match (85–100%), Possible Match (65–84%), or Low Confidence (below 65%). A match is a candidate—not proof of ownership. The ownership-verification workflow is a separate step.

## Agent workflow

1. **ReportAnalysisAgent** — extracts report attributes and image/text features.
2. **MatchingAgent** — compares a report with active reports of the opposite type and records candidate matches.
3. **OwnershipVerificationAgent** — creates private challenge questions and evaluates submitted answers.
4. **NotificationAgent** — creates notifications for relevant match events.
5. **RecoveryCoordinationAgent** — coordinates the handover and recovery lifecycle.

The backend's `AgentOrchestrator` coordinates these steps. See [ARCHITECTURE.md](ARCHITECTURE.md) for the workflow and data model details.

## Architecture

```mermaid
flowchart TD
    A[React + Vite frontend] -->|REST API / JWT| B[FastAPI backend]
    B --> C[AgentOrchestrator]
    C --> D[Report analysis]
    D --> E[Candidate matching]
    E --> F[Notifications]
    E --> G[Ownership verification]
    G --> H[Recovery coordination]
    B --> I[(SQLAlchemy database)]
    C --> J[Local analysis or optional Gemini]
```

## Tech stack

| Layer | Technologies |
| --- | --- |
| Frontend | React 18, Vite, React Router |
| UI | Tailwind CSS, Framer Motion, lucide-react |
| Backend | Python, FastAPI, Pydantic |
| Persistence | SQLAlchemy 2.0, SQLite by default, PostgreSQL supported through `DATABASE_URL` |
| Image processing | Pillow |
| Authentication | JWT, PBKDF2 password hashing |
| AI integration | Local simulation and optional Google Gemini API |
| Testing | pytest, FastAPI TestClient |

## Repository structure

```text
.
├── .env.example
├── README.md
├── ARCHITECTURE.md
├── API_DOCS.md
├── backend/
│   ├── requirements.txt
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── models.py
│   │   ├── schemas.py
│   │   ├── security.py
│   │   ├── ai_engine.py
│   │   ├── orchestrator.py
│   │   ├── serializers.py
│   │   └── demo_seed.py
│   └── tests/
│       └── test_end_to_end.py
└── frontend/
    ├── package.json
    └── src/
```

## Run locally

### Prerequisites

- Python 3.10+
- Node.js and npm
- Git

### 1. Clone the repository

```bash
git clone https://github.com/abhignavemireddy20-stack/Findit.git
cd Findit
```

### 2. Configure the backend

The project includes `.env.example`. Copy it to `backend/.env` if you want to customize the configuration. The default local database is SQLite.

**Windows PowerShell**
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**macOS / Linux**
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

To use Gemini-powered analysis, set `GEMINI_API_KEY` in the backend environment. Leave it unset to use the clearly labelled Local Simulation Mode.

Start the API from the `backend/` directory:

```bash
uvicorn app.main:app --reload --port 8000
```

- API: http://localhost:8000
- Interactive API documentation: http://localhost:8000/docs

### 3. Start the frontend

Open a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open the Vite URL shown in the terminal (typically http://localhost:5173).

### 4. Demo accounts

| Persona | Email | Password |
| --- | --- | --- |
| Owner | `maya@findit.ai` | `Demo123!` |
| Finder | `liam@findit.ai` | `Demo123!` |
| Admin | `admin@findit.ai` | `Admin123!` |

Use demo credentials only with the local demo dataset. Do not reuse them for real accounts.

## Run tests

From the `backend/` directory, with the virtual environment activated:

```bash
python -m pytest tests/test_end_to_end.py -v
```

The end-to-end tests cover health/demo seeding, authentication and privacy isolation, the lost-to-found matching and recovery flow, and the demo scenario with admin access.

## API documentation

The backend exposes REST endpoints for authentication, uploads, lost and found reports, candidate matches, ownership verification, notifications, recovery coordination, analytics, and admin operations.

- [API documentation](API_DOCS.md)
- [System architecture](ARCHITECTURE.md)
- Interactive Swagger UI when running locally: http://localhost:8000/docs

## Security and privacy notes

- Private identifying characteristics are not exposed in public lost-item responses.
- Expected verification answers are not included in public question responses.
- Phone numbers are masked in relevant public-facing data.
- Uploaded images are type/size checked and verified with Pillow.
- Authentication and upload routes include rate limiting.
- Keep API keys, database credentials, and secrets out of Git.

## Quality checks and contribution

- GitHub Actions runs the backend pytest suite and frontend production build on pushes to `main` and pull requests targeting `main`.
- See [CONTRIBUTING.md](CONTRIBUTING.md) for development checks and pull request guidelines.
- UI screenshots and a short end-to-end demo recording are still to be added; no placeholder images are used.

---

Built as a full-stack project exploring matching algorithms, API design, authentication, privacy-aware workflows, and agent orchestration.
