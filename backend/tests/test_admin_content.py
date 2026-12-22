def _admin(client, admin_credentials):
    email, password = admin_credentials
    response = client.post(
        "/api/v1/admin/auth/login",
        json={"email": email, "password": password},
    )
    assert response.status_code == 200
    return {"X-CSRF-Token": response.json()["csrf_token"]}


def _project_payload(**overrides):
    payload = {
        "name": "Workflow editor",
        "slug": "workflow-editor",
        "description": "A project description that is rendered as text.",
        "status": "In progress",
        "categories": ["Systems"],
        "technology_tags": ["Python", "FastAPI"],
        "features": ["Content management"],
        "problem": "A clear problem statement.",
        "solution": "A clear solution statement.",
        "architecture": "A clear architecture statement.",
        "challenges": ["Input validation"],
        "image_url": "/assets/images/projects/workflow-editor.svg",
        "github_url": "https://github.com/example/workflow-editor",
        "live_demo_url": None,
        "display_order": 5,
    }
    payload.update(overrides)
    return payload


def test_admin_projects_and_skills_crud_and_publication(client, admin_credentials):
    csrf = _admin(client, admin_credentials)
    headers = {"X-CSRF-Token": csrf["X-CSRF-Token"]}

    created_project = client.post(
        "/api/v1/admin/projects",
        json=_project_payload(),
        headers=headers,
    )
    assert created_project.status_code == 201
    project = created_project.json()
    assert project["is_published"] is False

    duplicate_project = client.post(
        "/api/v1/admin/projects",
        json=_project_payload(name="Duplicate", slug="campusbite"),
        headers=headers,
    )
    assert duplicate_project.status_code == 409

    invalid_project = client.post(
        "/api/v1/admin/projects",
        json=_project_payload(slug="Bad slug", github_url="javascript:alert(1)"),
        headers=headers,
    )
    assert invalid_project.status_code == 422

    listed_projects = client.get("/api/v1/admin/projects")
    assert listed_projects.status_code == 200
    assert listed_projects.json()["total"] == 4
    assert "Systems" in client.get("/api/v1/admin/projects/categories").json()

    public_before_publish = client.get("/api/v1/projects/workflow-editor")
    assert public_before_publish.status_code == 404

    published = client.patch(
        f"/api/v1/admin/projects/{project['id']}",
        json={"is_published": True, "display_order": 0},
        headers=headers,
    )
    assert published.status_code == 200
    assert published.json()["is_published"] is True
    assert published.json()["display_order"] == 0
    assert client.get("/api/v1/projects/workflow-editor").status_code == 200

    edited = client.patch(
        f"/api/v1/admin/projects/{project['id']}",
        json={"description": "<script>alert(1)</script>"},
        headers=headers,
    )
    assert edited.status_code == 200
    assert edited.json()["description"] == "<script>alert(1)</script>"

    unpublished = client.patch(
        f"/api/v1/admin/projects/{project['id']}",
        json={"is_published": False},
        headers=headers,
    )
    assert unpublished.status_code == 200
    assert client.get("/api/v1/projects/workflow-editor").status_code == 404
    assert client.patch(
        f"/api/v1/admin/projects/{project['id']}",
        json={},
        headers=headers,
    ).status_code == 422

    created_skill = client.post(
        "/api/v1/admin/skills",
        json={
            "name": "Observability",
            "category": "Operations",
            "description": "Tools for inspecting application behavior.",
            "display_order": 8,
        },
        headers=headers,
    )
    assert created_skill.status_code == 201
    skill = created_skill.json()
    assert skill["is_published"] is False
    assert client.get("/api/v1/skills?category=Operations").json()["total"] == 0

    duplicate_skill = client.post(
        "/api/v1/admin/skills",
        json={
            "name": "Python",
            "category": "Backend",
            "description": "Duplicate skill.",
        },
        headers=headers,
    )
    assert duplicate_skill.status_code == 409

    invalid_skill = client.post(
        "/api/v1/admin/skills",
        json={"name": " ", "category": "Operations", "description": "Missing name."},
        headers=headers,
    )
    assert invalid_skill.status_code == 422

    updated_skill = client.patch(
        f"/api/v1/admin/skills/{skill['id']}",
        json={"is_published": True, "display_order": 0},
        headers=headers,
    )
    assert updated_skill.status_code == 200
    public_skills = client.get("/api/v1/skills?category=Operations").json()
    assert public_skills["total"] == 1
    assert public_skills["items"][0]["name"] == "Observability"
    assert "Operations" in client.get("/api/v1/admin/skills/categories").json()

    renamed_skill = client.patch(
        f"/api/v1/admin/skills/{skill['id']}",
        json={"category": "Platform"},
        headers=headers,
    )
    assert renamed_skill.status_code == 200
    assert renamed_skill.json()["category"] == "Platform"
    missing_skill = client.patch(
        "/api/v1/admin/skills/99999",
        json={"category": "Platform"},
        headers=headers,
    )
    assert missing_skill.status_code == 404


def test_private_messages_and_dashboard_statistics(client, admin_credentials):
    csrf = _admin(client, admin_credentials)
    headers = {"X-CSRF-Token": csrf["X-CSRF-Token"]}
    contact = client.post(
        "/api/v1/contact",
        json={
            "name": "Private sender",
            "email": "sender@example.com",
            "subject": "Private note",
            "message": "A private message for the portfolio owner.",
        },
    )
    assert contact.status_code == 201

    private_messages = client.get("/api/v1/admin/messages")
    assert private_messages.status_code == 200
    body = private_messages.json()
    assert body["total"] == 1
    assert body["items"][0]["message"] == "A private message for the portfolio owner."
    message_id = body["items"][0]["id"]

    marked_read = client.patch(
        f"/api/v1/admin/messages/{message_id}",
        json={"is_read": True},
        headers=headers,
    )
    assert marked_read.status_code == 200
    assert marked_read.json()["is_read"] is True
    assert client.get("/api/v1/admin/messages?is_read=true").json()["total"] == 1

    stats = client.get("/api/v1/admin/stats")
    assert stats.status_code == 200
    assert stats.json()["total_messages"] == 1
    assert stats.json()["unread_messages"] == 0

    deleted = client.delete(
        f"/api/v1/admin/messages/{message_id}",
        headers=headers,
    )
    assert deleted.status_code == 204
    assert client.get("/api/v1/admin/messages").json()["total"] == 0
    assert client.get("/api/v1/admin/stats").json()["total_messages"] == 0


def test_all_admin_content_routes_require_authentication(client):
    paths = [
        "/api/v1/admin/stats",
        "/api/v1/admin/projects",
        "/api/v1/admin/projects/categories",
        "/api/v1/admin/skills",
        "/api/v1/admin/skills/categories",
        "/api/v1/admin/messages",
    ]
    for path in paths:
        assert client.get(path).status_code == 401

    assert client.post("/api/v1/admin/projects").status_code == 401
    assert client.post("/api/v1/admin/skills").status_code == 401
    assert client.post("/api/v1/admin/auth/register").status_code == 404
