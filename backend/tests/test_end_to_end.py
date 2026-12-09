import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# Use isolated test DB
os.environ["DATABASE_URL"] = "sqlite:///./test_findit.db"
os.environ["GEMINI_API_KEY"] = ""

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.database import engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="module")
def client():
    test_db = Path("test_findit.db")
    if test_db.exists():
        test_db.unlink()
    with TestClient(app) as c:
        yield c
    engine.dispose()
    if test_db.exists():
        test_db.unlink()


def test_health_and_demo_seed(client: TestClient):
    res = client.get("/api/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    assert data["ai_mode"] == "simulation"
    assert data["counts"]["lost_items"] >= 6
    assert data["counts"]["found_items"] >= 6
    assert data["counts"]["matches"] >= 5


def test_auth_and_privacy_isolation(client: TestClient):
    # Register a new user
    reg = client.post(
        "/api/auth/register",
        json={
            "name": "Alex Rivera",
            "email": "alex@test.edu",
            "password": "Password123!",
            "phone": "555-234-8910",
            "city": "North Campus",
        },
    )
    assert reg.status_code == 200
    token = reg.json()["access_token"]
    assert reg.json()["user"]["phone_masked"] == "***-***-8910"

    # Demo login as Liam (finder) and check Maya's lost items do NOT expose identifying_characteristics
    liam_res = client.post("/api/auth/demo-login/finder")
    assert liam_res.status_code == 200
    liam_token = liam_res.json()["access_token"]

    lost_list = client.get("/api/lost-items", headers={"Authorization": f"Bearer {liam_token}"}).json()
    assert len(lost_list) >= 6
    for item in lost_list:
        if item["user_id"] != liam_res.json()["user"]["id"]:
            assert "identifying_characteristics" not in item

    # Ensure Maya DOES see her own identifying_characteristics
    maya_res = client.post("/api/auth/demo-login/owner")
    maya_token = maya_res.json()["access_token"]
    maya_lost = client.get("/api/lost-items?mine_only=true", headers={"Authorization": f"Bearer {maya_token}"}).json()
    assert len(maya_lost) >= 1
    assert "identifying_characteristics" in maya_lost[0]
    assert token != ""


def test_full_lost_found_match_verify_recover_pipeline(client: TestClient):
    # Create two users: Owner and Finder
    owner_tok = client.post(
        "/api/auth/register",
        json={"name": "Owner One", "email": "owner1@test.edu", "password": "Password123!"},
    ).json()["access_token"]
    finder_tok = client.post(
        "/api/auth/register",
        json={"name": "Finder One", "email": "finder1@test.edu", "password": "Password123!"},
    ).json()["access_token"]

    # Owner submits lost black backpack
    lost_resp = client.post(
        "/api/lost-items",
        headers={"Authorization": f"Bearer {owner_tok}"},
        json={
            "item_name": "Black North Face Laptop Backpack",
            "category": "Bags",
            "description": "Black nylon laptop backpack with teal zipper pull lost near Chemistry Hall.",
            "lost_at": "2026-12-09T08:00:00Z",
            "location_name": "Chemistry Hall",
            "latitude": 37.8730,
            "longitude": -122.2560,
            "identifying_characteristics": "Inside pocket has a red calculator TI-84; Nametag reads 'OWNER-774'; NASA patch sewn inside",
            "contact_preference": "In-App Masked Relay",
        },
    )
    assert lost_resp.status_code == 200
    lost_id = lost_resp.json()["item"]["id"]

    # Finder submits found black backpack
    found_resp = client.post(
        "/api/found-items",
        headers={"Authorization": f"Bearer {finder_tok}"},
        json={
            "item_name": "Black Nylon Laptop Backpack",
            "category": "Bags",
            "description": "Found a black North Face laptop backpack with teal zipper pull outside Chemistry Hall.",
            "found_at": "2026-12-09T09:30:00Z",
            "location_name": "Chemistry Hall Steps",
            "latitude": 37.8731,
            "longitude": -122.2561,
            "distinctive_features": "Teal front zipper pull, black padded straps",
            "current_status": "Safely held by finder",
            "handover_preference": "Student Union Desk",
        },
    )
    assert found_resp.status_code == 200
    matches = found_resp.json()["matches"]
    target_match = next((m for m in matches if m["lost_item"]["id"] == lost_id), None)
    assert target_match is not None
    assert target_match["overall_confidence"] >= 65.0
    match_id = target_match["id"]

    # Initiate verification
    start_ver = client.post(f"/api/matches/{match_id}/verify/start", headers={"Authorization": f"Bearer {owner_tok}"})
    assert start_ver.status_code == 200
    questions = start_ver.json()["questions"]
    assert 3 <= len(questions) <= 5
    # Verify protected expected_answer_ref is never leaked
    for q in questions:
        assert "expected_answer_ref" not in q

    # Submit accurate answers
    ans_payload = {
        "answers": [
            {"question_id": q["id"], "answer": "Red TI-84 calculator, nametag OWNER-774, NASA patch inside"}
            for q in questions
        ]
    }
    eval_res = client.post(
        f"/api/matches/{match_id}/verify/submit",
        headers={"Authorization": f"Bearer {owner_tok}"},
        json=ans_payload,
    )
    assert eval_res.status_code == 200
    assert eval_res.json()["result"]["ai_verdict"] == "Approved"
    rec_id = eval_res.json()["recovery_id"]
    assert rec_id is not None

    # Schedule handover & confirm recovery
    sched = client.post(
        f"/api/recoveries/{rec_id}/schedule",
        headers={"Authorization": f"Bearer {owner_tok}"},
        json={"handover_location": "Student Union Desk", "handover_time": "Today 3:00 PM", "handover_notes": "See you there"},
    )
    assert sched.status_code == 200
    assert sched.json()["status"] == "Awaiting Handover"

    conf = client.post(f"/api/recoveries/{rec_id}/confirm", headers={"Authorization": f"Bearer {owner_tok}"})
    assert conf.status_code == 200
    assert conf.json()["status"] == "Recovered"


def test_laptop_bag_10_step_demo_scenario_and_admin(client: TestClient):
    res = client.post("/api/demo/run-laptop-scenario")
    assert res.status_code == 200
    data = res.json()
    assert len(data["steps"]) == 10
    assert data["final_status"] == "Recovered"
    assert data["overall_confidence"] >= 70.0

    # Admin overview check
    admin_tok = client.post("/api/auth/demo-login/admin").json()["access_token"]
    adm = client.get("/api/admin/overview", headers={"Authorization": f"Bearer {admin_tok}"})
    assert adm.status_code == 200
    adm_data = adm.json()
    assert len(adm_data["agent_logs"]) >= 5
    assert len(adm_data["verifications"]) >= 1
