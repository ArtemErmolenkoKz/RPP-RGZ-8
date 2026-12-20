from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.main import BASE, app

client = TestClient(app)


def headers(role):
    return {"X-Role": role, "X-Actor": "tester"}


def create(complete=True):
    data = {
        "company": "ООО Пример", "director": "Иванов", "address": "Новосибирск",
        "inn": "1234567890", "currency": "RUB", "documents_complete": complete,
    }
    response = client.post(BASE, json=data, headers=headers("client"))
    assert response.status_code == 201
    return BASE + "/" + response.json()["id"]


def act(path, action, role, **data):
    return client.post(path + "/actions/" + action, headers=headers(role), json=data)


def test_health():
    assert client.get("/health").json() == {"status": "ok", "db": "ok"}


def test_creation():
    path = create()
    assert client.get(path).json()["status"] == "submitted"
    event = client.get(path + "/history").json()[0]
    assert event["from_status"] is None
    assert event["action"] == "create"


def test_incomplete():
    path = create(False)
    actions = client.get(path + "/actions", headers=headers("manager")).json()
    assert set(actions) == {"return", "start"}
    assert act(path, "start", "manager").status_code == 422
    assert act(path, "return", "manager", comment="Нет устава").json()["status"] == "revision"
    assert act(path, "resubmit", "client", documents_complete=True).json()["status"] == "submitted"
    assert act(path, "start", "manager").json()["status"] == "checking"


def test_errors():
    path = create()
    assert act(path, "start", "client").status_code == 403
    assert act(path, "open", "back_office").status_code == 409
    assert client.get(BASE + "/" + str(uuid4())).status_code == 404
    assert len(client.get(path + "/history").json()) == 1
    response = client.get(BASE, params={"limit": 101})
    assert response.status_code == 200
    assert set(response.json()) == {"error", "detail"}


def test_open():
    path = create()
    act(path, "start", "manager")
    assert act(path, "screen", "compliance", passed=True).json()["status"] == "checking"
    assert act(path, "screen", "compliance", passed=True).status_code == 409
    assert act(path, "verify", "back_office", passed=True).json()["status"] == "reviewed"
    assert act(path, "decide", "system").json()["status"] == "ready"
    number = str(uuid4().int)[:20]
    assert act(path, "open", "back_office", account_number=number).json()["status"] == "opened"
    assert act(path, "cancel", "client").status_code == 409


def test_reject():
    path = create()
    act(path, "start", "manager")
    act(path, "verify", "back_office", passed=False)
    act(path, "screen", "compliance", passed=True)
    assert act(path, "decide", "system").json()["status"] == "rejected"


@pytest.mark.parametrize("action,role,status", [
    ("expire", "system", "expired"), ("cancel", "client", "cancelled"),
])
def test_revision_end(action, role, status):
    path = create(False)
    act(path, "return", "manager", comment="Нет устава")
    assert act(path, action, role).json()["status"] == status


def test_list():
    create()
    create()
    response = client.get(BASE, params={
        "status": ["submitted", "ready"], "inn": "1234567890", "limit": 1,
    })
    assert response.json()["total"] >= 2
    assert len(response.json()["items"]) == 1
