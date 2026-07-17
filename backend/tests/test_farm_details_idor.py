"""Regression test for the farm-details IDOR (v2 discovery finding, 04 P3).

A farmer JWT must not be able to POST farm details to another farmer's id.
The ownership check fires before any DB access, so the DB is a strict mock.
"""
from unittest.mock import MagicMock

from fastapi.testclient import TestClient

from app.main import app
from app.database import get_db
from app.deps import get_current_user

VALID_BODY = {"latitude": -1.29, "longitude": 36.82, "number_of_hives": 5}


def _client(role: str, user_id: int) -> TestClient:
    mock_db = MagicMock()
    mock_db.query.return_value.filter.return_value.first.return_value = None
    app.dependency_overrides[get_current_user] = lambda: {"user_id": user_id, "role": role}
    app.dependency_overrides[get_db] = lambda: mock_db
    return TestClient(app)


def teardown_function():
    app.dependency_overrides.clear()


def test_farmer_cannot_post_to_another_farmers_id():
    client = _client(role="farmer", user_id=1)
    res = client.post("/farmers/farm-details/2", json=VALID_BODY)
    assert res.status_code == 403


def test_farmer_can_reach_own_record():
    # Own id passes the ownership gate; mock DB returns no farmer, so 404,
    # which proves the request got past the 403 check.
    client = _client(role="farmer", user_id=1)
    res = client.post("/farmers/farm-details/1", json=VALID_BODY)
    assert res.status_code == 404


def test_officer_still_allowed_for_any_farmer():
    client = _client(role="on_ground_officer", user_id=9)
    res = client.post("/farmers/farm-details/2", json=VALID_BODY)
    assert res.status_code == 404  # past the role and ownership gates
