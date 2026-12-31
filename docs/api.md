# REST API

The API, built UI and [Swagger UI](http://localhost:3000/docs) share one origin. JSON schema is available at `/openapi.json`. Use the URL of your running service. In demo mode opening the dashboard requests a temporary guest JWT. Sign out to reach the username and password form. Admin username is `admin`. Read the randomly generated password locally from `.env` on first use.

## Submit one event

Run after starting the demo from the project root. This example retrieves a complete valid feature vector instead of inventing PCA values.

```python
import httpx
with httpx.Client(base_url="http://localhost:3000/api/v1/",timeout=30) as api:
    token = api.post("auth/demo").raise_for_status().json()["token"]
    api.headers["Authorization"] = "Bearer " + token
    event = api.get("sample", params={"group": "High"}).raise_for_status().json()
    score = api.post("predict", json=event).raise_for_status().json()
    saved = api.post("transactions", json=event).raise_for_status().json()
    print(saved["transaction_id"], score["probability"], saved["risk_level"])
    print(saved["explanation"][:3])
```

| Method and path under /api/v1 | Access | Behavior |
|---|---|---|
| GET /health | Public | Checks database and loaded model. Stream field identifies configured transport. |
| POST /auth/login | Public | JSON username and password. Returns a four-hour HS256 bearer token. |
| POST /auth/demo | Demo only | Issues a limited demo token. |
| GET /sample | Demo token or admin in demo | Optional group Low, Medium, High or Mixed. Returns Event. |
| POST /predict | Signed in | Event → score with SHAP. No persistence. |
| POST /transactions | Signed in | Event → 201, transaction and prediction, optional alert and audit record. |
| GET /transactions | Signed in | Paginated items and total. Supports q, risk, flagged, hours, limit 1–100 and offset. |
| GET /transactions/{transaction_id} | Signed in | Details, label and signed feature contributions. |
| GET /fraud/alerts | Signed in | Same filters as the transaction list. Includes reviewed alerts. |
| GET /analytics/summary | Signed in | hours 1–168, default 24. Aggregates, time series, customers, drift and feedback metrics. |
| GET /models/metrics | Signed in | Model comparison, split counts, feature importance and versions. |
| POST /simulate | Signed in, demo only | JSON count 1–50 and group. 202 returns submitted IDs. Kafka persistence is asynchronous. |
| GET /settings | Signed in | Current integer band cutoffs. |
| PUT /settings | Admin | JSON low and medium satisfying 0 ≤ low < medium ≤ 99. |
| PUT /transactions/{transaction_id}/feedback | Admin | JSON fraud boolean. Records a known outcome and marks any alert reviewed. |

## Contract

Event fields include `transaction_id` (optional 5–64 letters, numbers, underscore or hyphen), `customer_id` (1–50), `merchant` (1–80), `amount` (0–10,000,000 with at most two decimal places), `seconds` (elapsed since the source origin), and `values` (28 finite numbers in V1–V28 order). Input cannot set model output or ground truth. The score includes probability on [0,1], risk_score, risk_level, prediction boolean, model version and 31 ordered explanation objects containing feature, value and impact.

401 indicates failed or expired authentication, 403 disallowed action, 404 missing ID, 409 duplicate transaction and 422 invalid input. A Kafka delivery failure produces 503. Check the submitted IDs and history before retrying after any ambiguous failure. Use unique transaction IDs for idempotent processing.
