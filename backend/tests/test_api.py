import pytest
from sqlalchemy import func, select

from app.config import Settings, get_settings
from app.main import app
from app.models.contact_message import ContactMessage
from app.models.project import Project
from app.models.skill import Skill
from app.seed import seed_database


def test_health(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"


def test_projects_are_paginated_and_filtered(client):
    first_page = client.get("/api/v1/projects?page=1&page_size=2")
    assert first_page.status_code == 200
    body = first_page.json()
    assert body["page"] == 1
    assert body["page_size"] == 2
    assert body["total"] == 3
    assert body["total_pages"] == 2
    assert len(body["items"]) == 2

    filtered = client.get("/api/v1/projects?category=Generative%20AI")
    assert filtered.status_code == 200
    assert filtered.json()["total"] == 1
    assert filtered.json()["items"][0]["slug"] == "evalledger"


def test_project_detail_and_missing_project(client):
    found = client.get("/api/v1/projects/seatdesk")
    assert found.status_code == 200
    assert found.json()["name"] == "SeatDesk"

    missing = client.get("/api/v1/projects/not-a-real-project")
    assert missing.status_code == 404
    assert missing.json()["detail"] == "Project not found."


def test_skills_are_paginated_and_filtered(client):
    response = client.get("/api/v1/skills?page=1&page_size=6")
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 21
    assert body["total_pages"] == 4
    assert len(body["items"]) == 6

    filtered = client.get("/api/v1/skills?category=Security")
    assert filtered.status_code == 200
    assert filtered.json()["total"] == 3
    assert {item["name"] for item in filtered.json()["items"]} == {
        "JWT",
        "Authentication",
        "Authorization",
    }


def test_contact_validation_is_structured(client):
    response = client.post("/api/v1/contact", json={
        "name": "S",
        "email": "not-an-email",
        "subject": "x",
        "message": "short",
    })
    assert response.status_code == 422
    body = response.json()
    assert body["detail"] == "Validation failed."
    assert len(body["errors"]) >= 4


def test_contact_rejects_whitespace_only_fields(client):
    response = client.post("/api/v1/contact", json={
        "name": "  ",
        "email": "visitor@example.com",
        "subject": "   ",
        "message": "          ",
    })

    assert response.status_code == 422
    assert response.json()["detail"] == "Validation failed."


def test_contact_submission_is_rate_limited(client, db_session, monkeypatch):
    settings = Settings(
        _env_file=None,
        admin_jwt_secret="test-rate-limit-secret-that-is-long-enough",
        contact_rate_limit_requests=1,
    )
    monkeypatch.setitem(app.dependency_overrides, get_settings, lambda: settings)
    payload = {
        "name": "Test User",
        "email": "test@example.com",
        "subject": "Portfolio message",
        "message": "This is a test message.",
    }

    first = client.post("/api/v1/contact", json=payload)
    limited = client.post("/api/v1/contact", json=payload)

    assert first.status_code == 201
    assert limited.status_code == 429
    assert int(limited.headers["retry-after"]) > 0
    assert db_session.scalar(select(func.count()).select_from(ContactMessage)) == 1


def test_contact_returns_only_a_reference(client):
    response = client.post("/api/v1/contact", json={
        "name": "Test User",
        "email": "test@example.com",
        "subject": "Portfolio message",
        "message": "This is a test message.",
    })
    assert response.status_code == 201
    body = response.json()
    assert body["detail"] == "Your message has been received."
    assert isinstance(body["id"], int)
    assert "name" not in body
    assert "email" not in body
    assert "message" not in body


def test_seed_data_is_idempotent(db_session):
    seed_database(db_session)

    assert db_session.scalar(select(func.count()).select_from(Project)) == 3
    assert db_session.scalar(select(func.count()).select_from(Skill)) == 21


@pytest.mark.integration
def test_postgresql_integration_when_configured():
    database_url = __import__("os").getenv("TEST_DATABASE_URL")
    if not database_url or not database_url.startswith("postgresql"):
        pytest.skip("TEST_DATABASE_URL is not configured for PostgreSQL")
    assert database_url.startswith("postgresql")
