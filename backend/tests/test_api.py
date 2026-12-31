import os
import secrets
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

tmp = tempfile.TemporaryDirectory()
os.environ.update(
    DATABASE_URL="sqlite:///" + str(Path(tmp.name) / "test.db"),
    DEMO_MODE="true",
    KAFKA_BOOTSTRAP="",
    REDIS_URL="",
    ADMIN_PASSWORD=secrets.token_hex(20),
    JWT_SECRET=secrets.token_hex(32),
)

from pydantic import ValidationError

from backend.app.database.session import Session
from backend.app.main import app
from backend.app.models.tables import Alert, Audit, Prediction, Transaction, User
from streaming.consumer import Message, process
from streaming.simulator import sample


@pytest.fixture
def client():
    with TestClient(app, base_url="http://testserver/api/v1/") as c:
        yield c


def authenticate(c, admin=False):
    r = (
        c.post(
            "auth/login",
            json=dict(username="admin", password=os.environ["ADMIN_PASSWORD"]),
        )
        if admin
        else c.post("auth/demo")
    )
    assert r.status_code == 200
    c.headers["Authorization"] = "Bearer " + r.json()["token"]


def test_auth(client):
    assert client.get("health").status_code == 200
    assert client.get("transactions").status_code == 401
    assert (
        client.post(
            "auth/login", json=dict(username="admin", password="invalid")
        ).status_code
        == 401
    )
    authenticate(client)
    assert client.put("settings", json=dict(low=20, medium=70)).status_code == 403
    authenticate(client, True)
    assert client.put("settings", json=dict(low=90, medium=20)).status_code == 422
    assert client.put("settings", json=dict(low=20, medium=70)).json()["low"] == 20
    assert client.put("settings", json=dict(low=30, medium=70)).status_code == 200
    with Session() as s:
        assert s.get(User, "admin").password_hash.startswith("$argon2")
        assert s.query(Audit).filter_by(action="policy").count() == 2


@pytest.mark.parametrize("group", ["Low", "High"])
def test_roundtrip(client, group):
    authenticate(client)
    row = client.get("sample?group=" + group).json()
    key = row["transaction_id"]
    preview = client.post("predict", json=row).json()
    assert preview["risk_level"] == group
    assert client.get("transactions/" + key).status_code == 404
    before = client.get("analytics/summary").json()["total"]
    res = client.post("transactions", json=row)
    assert res.status_code == 201 and res.json()["probability"] == pytest.approx(
        preview["probability"], abs=1e-12
    )
    assert client.post("transactions", json=row).status_code == 409
    assert (
        client.get("transactions/" + key).json()["explanation"]
        == preview["explanation"]
    )
    assert client.get(f"transactions?q={key}&risk={group}").json()["total"] == 1
    assert client.get("analytics/summary").json()["total"] == before + 1
    assert client.get("models/metrics").json()["version"] == preview["version"]
    with Session() as s:
        assert s.get(Transaction, key) and s.get(Prediction, key)
        if group == "High":
            assert s.get(Alert, key)
    authenticate(client, True)
    assert client.put(f"transactions/{key}/feedback", json={"fraud": True}).json()[
        "label"
    ]
    if group == "High":
        assert (
            client.get("fraud/alerts?q=" + key).json()["items"][0]["status"]
            == "Reviewed"
        )


def test_bad_requests(client):
    authenticate(client)
    row = sample()[0].model_dump()
    for bad in [
        dict(amount=-1),
        dict(amount=1.234),
        dict(values=[1]),
        dict(values=["1"] * 28),
        dict(transaction_id=" "),
        dict(secret="no"),
        dict(merchant="=CMD"),
    ]:
        assert client.post("transactions", json={**row, **bad}).status_code == 422
    assert client.get("transactions?limit=999").status_code == 422
    assert client.post("simulate", json={"count": 51}).status_code == 422
    assert (
        client.get("health", headers={"Origin": "https://example.org"}).headers.get(
            "access-control-allow-origin"
        )
        is None
    )


def test_consumer_and_direct(client):
    authenticate(client)
    evt, label = sample("High")
    payload = Message(event=evt, label=label).model_dump_json().encode()
    assert process(payload) == "stored"
    assert process(payload) == "duplicate"
    with pytest.raises(ValidationError):
        process(b"bad")
    assert client.get("fraud/alerts?q=" + evt.transaction_id).json()["total"] == 1
    ids = client.post("simulate", json={"count": 3}).json()["ids"]
    assert len(ids) == 3
    assert client.get("transactions/" + ids[0]).json()["source"] == "Direct replay"
