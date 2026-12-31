"""Run against a disposable demo stack, including a live Kafka consumer."""

import sys
import time

import httpx
from dotenv import dotenv_values

with httpx.Client(
    base_url=(sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8100")
    + "/api/v1/",
    timeout=30,
) as c:

    def request(path, method="GET", expected=200, **kwargs):
        r = c.request(method, path, **kwargs)
        print(path, r.status_code)
        assert r.status_code == expected, r.text[:250]
        return r.json()

    assert request("health")["stream"] == "Kafka"
    user = request(
        "auth/login",
        "POST",
        json={"username": "admin", "password": dotenv_values(".env")["ADMIN_PASSWORD"]},
    )
    c.headers["Authorization"] = "Bearer " + user["token"]
    data = request("sample?group=High")
    assert request("predict", "POST", json=data)["risk_level"] == "High"
    item = request("transactions", "POST", 201, json=data)
    assert len(item["explanation"]) == 31
    request("transactions", "POST", 409, json=data)
    request("transactions")
    request("fraud/alerts")
    request("analytics/summary")
    request("models/metrics")
    ids = request("simulate", "POST", 202, json={"group": "High", "count": 2})["ids"]
    for _ in range(30):
        if all(c.get("transactions/" + k).status_code == 200 for k in ids):
            break
        time.sleep(1)
    assert all(request("transactions/" + k)["source"] == "Kafka replay" for k in ids)
    assert request("fraud/alerts?q=" + ids[0])["total"] == 1
    print("Verified", ids)
