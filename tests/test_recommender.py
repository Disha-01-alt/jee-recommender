"""Unit + API tests for the JEE recommender."""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from fastapi.testclient import TestClient

from app.data_loader import load_options, classify_institute, split_branch, tag_categories
from app.recommender import (
    Candidate, recommend, _admit_chance, _gender_ok, _quota_ok,
    MAX_REACH, MAX_BENEATH_FACTOR,
)
from app.states import resolve_state, canonical_state
from app.main import app

client = TestClient(app)


# ---- data layer --------------------------------------------------------------
def test_dataset_loads():
    opts = load_options()
    assert len(opts) > 2000
    assert all(o.opening_rank <= o.closing_rank or o.opening_rank >= 1 for o in opts)


def test_classify_institute():
    assert classify_institute("Indian Institute of Technology Bombay") == "IIT"
    assert classify_institute("National Institute of Technology Calicut") == "NIT"
    assert classify_institute("Indian Institute of Information Technology Pune") == "IIIT"
    assert classify_institute("Punjab Engineering College, Chandigarh") == "GFTI"


def test_split_branch():
    b, d = split_branch("Computer Science and Engineering (4 Years, Bachelor of Technology)")
    assert b == "Computer Science and Engineering"
    assert "Years" in d


def test_tag_categories():
    assert "coding" in tag_categories("Computer Science and Engineering", "Bachelor of Technology")
    assert "core" in tag_categories("Mechanical Engineering", "Bachelor of Technology")
    assert "research" in tag_categories("Physics", "Bachelor of Science and Master of Science (Dual Degree)")


def test_state_resolution():
    assert resolve_state("National Institute of Technology Calicut") == "Kerala"
    assert resolve_state("Malaviya National Institute of Technology Jaipur") == "Rajasthan"
    assert resolve_state("Sardar Vallabhbhai National Institute of Technology, Surat") == "Gujarat"
    assert canonical_state("j&k") == "Jammu and Kashmir"


# ---- eligibility -------------------------------------------------------------
def test_gender_eligibility():
    opts = load_options()
    female_seat = next(o for o in opts if "female" in o.gender.lower())
    male = Candidate(None, 5000, "Male", None, [])
    female = Candidate(None, 5000, "Female", None, [])
    assert _gender_ok(female, female_seat) is True
    assert _gender_ok(male, female_seat) is False     # males can't take female-only


def test_iit_uses_advanced_quota_AI():
    opts = load_options()
    iit = next(o for o in opts if o.institute_type == "IIT")
    assert iit.quota == "AI" and iit.exam == "Advanced"
    cand = Candidate(advanced_rank=5000, mains_rank=None, gender="Male",
                     home_state="Bihar", interests=[])
    assert _quota_ok(cand, iit) is True


def test_home_state_quota():
    opts = load_options()
    hs_kerala = next(o for o in opts if o.quota == "HS" and o.state == "Kerala")
    kerala = Candidate(None, 8000, "Male", "Kerala", [])
    other = Candidate(None, 8000, "Male", "Bihar", [])
    assert _quota_ok(kerala, hs_kerala) is True       # home student -> HS ok
    assert _quota_ok(other, hs_kerala) is False        # outsider can't use HS


# ---- admit chance window -----------------------------------------------------
def test_admit_chance_bands():
    # rank better than opening -> High
    assert _admit_chance(100, 200, 400)[0] == "High"
    # inside band -> Good
    assert _admit_chance(300, 200, 400)[0] == "Good"
    # slightly past closing -> Moderate
    assert _admit_chance(420, 200, 400)[0] == "Moderate"
    # far past closing -> hidden
    assert _admit_chance(int(400 * (1 + MAX_REACH) + 10), 200, 400) is None
    # far beneath -> hidden
    assert _admit_chance(100, int(100 * MAX_BENEATH_FACTOR + 10), 999999) is None


def test_recommend_orders_interest_first():
    cand = Candidate(advanced_rank=3000, mains_rank=None, gender="Male",
                     home_state="Delhi", interests=["coding"])
    res = recommend(cand, limit=10)
    assert res["recommendations"]
    # top result should match the coding interest
    assert "coding" in res["recommendations"][0]["interest_match"]


def test_recommend_requires_relevant_rank():
    # only mains rank -> no IIT (Advanced) rows should appear
    cand = Candidate(advanced_rank=None, mains_rank=12000, gender="Female",
                     home_state="Maharashtra", interests=[])
    res = recommend(cand)
    assert all(r["exam"] == "Mains" for r in res["recommendations"])


# ---- API ---------------------------------------------------------------------
def test_health():
    r = client.get("/health")
    assert r.status_code == 200 and r.json()["status"] == "ok"


def test_meta():
    r = client.get("/api/meta")
    j = r.json()
    assert "states" in j and "interests" in j and j["stats"]["total_rows"] > 2000


def test_api_recommend_ok():
    r = client.post("/api/recommend", json={
        "advanced_rank": 1500, "gender": "Female",
        "home_state": "Tamil Nadu", "interests": ["coding", "research"]})
    assert r.status_code == 200
    body = r.json()
    assert body["recommendations"] and body["summary"]


def test_api_requires_a_rank():
    r = client.post("/api/recommend", json={"gender": "Male"})
    assert r.status_code == 422


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-v"]))
