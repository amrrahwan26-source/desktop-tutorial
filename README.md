# Digital Twin Network — Network Doctor

Educational network simulation + diagnostics platform. Flask + SQLAlchemy + SQLite backend, vanilla JS dashboard.

## Run
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # set SECRET_KEY
python -m backend.app           # http://localhost:5000  (demo user: demo / demo12345)
```
Database: tables are auto-created on first start (`dtn.db`). Migrations: `flask --app backend.app db init && flask --app backend.app db migrate && flask --app backend.app db upgrade`.
Set `ENABLE_DEMO_USER=0` for any non-demo deployment.

## Tests
```bash
python -m unittest backend.tests.test_engine   # engine + simulation (stdlib only)
pytest                                          # also API + DB tests
```
API index: `GET /api/openapi.json` (auto-generated paths/methods; no request schemas yet).

## Architecture
- `backend/services/validation.py` — deterministic rules + reachability model (source of truth)
- `backend/services/doctor.py` — diagnosis, safe repair verification, optional AI text (never alters findings)
- `backend/services/simulation.py` — What-If on a copy of the topology
- `backend/routes/api.py`, `backend/models/` — REST API, SQLAlchemy models
- `network_connector/` — isolated read-only GNS3 and real-network connectors
- `frontend/` — dashboard (REST only)

## Demo scenario
1. Open **Topology** → sample network (R1, SW1, PC1–3) is preloaded (**Reset sample** restores it).
2. **Monitoring** → all pairs reachable (simulation engine).
3. Topology → select PC2 → set IP to `192.168.1.10` (same as PC1) → Save.
4. **AI Doctor** → Run diagnosis → critical *Duplicate IP* with explanation/cause/recommendation.
5. *Preview fix* → shows proposed change → *Confirm & apply* → verification result from a real re-run of the rules + connectivity model.
6. **What If** → *Fail all routers* (or disconnect R1) → compare reachability/health.
7. **Reports** → Export PDF.

## Honest status
| Area | State |
|---|---|
| Topology editor, DB persistence, auth, REST API | Implemented (UI/API/DB tests are written but were NOT executed in the authoring sandbox — run `pytest` first) |
| Rules engine, repair verification, What-If | Implemented and unit-tested (12 tests pass) |
| Monitoring values | **Simulated** (hop-count latency model); no real traffic is shown |
| AI explanations | Optional via `AI_API_KEY`; off by default; rules work without it |
| GNS3 connector | Code written against GNS3 v2 REST API, **untested against a live server**; GNS3 does not expose interface IPs |
| Real network | ICMP ping against an allow-list only; no SNMP/SSH yet |
| Model limits | No VLANs, routing protocols, ACLs, NAT; routers route directly connected subnets only |
