from __future__ import annotations
from fastapi import FastAPI, HTTPException, Query
from typing import Optional, Dict, Any
from datetime import datetime, timezone
import uuid
import json

from azure.servicebus import ServiceBusClient, ServiceBusMessage

from .models import SimulateIn, Incident, SearchIn, RemediationRun
from .db import store
from .semantic_search import rank, embed  # <-- import embed here
from .config import LOGIC_APP_URL, SERVICEBUS_CONNECTION, SERVICEBUS_QUEUE
from .logicapp_client import trigger_logic_app
print("MAIN.PY LOADED FROM:", __file__)


app = FastAPI(title="Automated Incident Response API", version="1.0.0")


# ==================================================
# SEND TO SERVICE BUS (FIXED VERSION)
# ==================================================
def send_to_service_bus(payload: dict):
    """Send incident to Azure Service Bus Queue with safe JSON serialization."""
    if not SERVICEBUS_CONNECTION:
        return {"status": "skipped", "reason": "SERVICEBUS_CONNECTION not set"}

    # Fix for datetime → convert to serializable JSON
    safe_payload = json.dumps(payload, default=str)

    client = ServiceBusClient.from_connection_string(SERVICEBUS_CONNECTION)
    with client:
        sender = client.get_queue_sender(queue_name=SERVICEBUS_QUEUE)
        with sender:
            sender.send_messages(ServiceBusMessage(safe_payload))

    return {"status": "sent", "queue": SERVICEBUS_QUEUE}


# ==================================================
# RULE-BASED HEURISTICS
# ==================================================
def _heuristics(sim: SimulateIn) -> tuple[list[dict], list[dict]]:
    hints: list[dict] = []
    sugg: list[dict] = []
    msg = (sim.message or "").lower()

    if "timeout" in msg:
        hints.append({"hint": "Probable DB/network timeout", "confidence": 0.7})
        sugg.append({"action": "scale-db-readreplica", "automatic": False})
        sugg.append({"action": "increase-connection-pool", "automatic": False})

    if "cpu" in msg:
        hints.append({"hint": "High CPU on dependent service", "confidence": 0.6})
        sugg.append({"action": "scale-out-service", "automatic": True})

    if "authentication" in msg or "token" in msg:
        hints.append({"hint": "Auth token validation failures", "confidence": 0.55})
        sugg.append({"action": "rotate-client-secrets", "automatic": False})

    if not hints:
        hints.append({"hint": "Check recent deployments/config drift", "confidence": 0.4})

    if not sugg:
        sugg.append({"action": "restart-service", "automatic": True})

    return hints, sugg


# ==================================================
# HEALTH CHECK
# ==================================================
@app.get("/health")
def health() -> Dict[str, Any]:
    return {"status": "ok", "time": datetime.now(timezone.utc).isoformat()}


# ==================================================
# CREATE NEW INCIDENT
# ==================================================
@app.post("/simulate")
def simulate(sim: SimulateIn):

    inc_id = f"INC-{datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:6]}"
    hints, sugg = _heuristics(sim)

    incident = {
        "id": inc_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "severity": sim.severity,
        "services_affected": [sim.service],
        "summary": sim.message,
        "correlation_ids": [sim.correlation_id] if sim.correlation_id else [],
        "correlated_logs": [
            {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "service": sim.service,
                "message": sim.message,
                "region": sim.region,
                "latency_ms": sim.latency_ms,
                "tags": sim.tags or {}
            }
        ],
        "root_cause_hints": hints,
        "remediation_suggestions": sugg,
        "status": sim.status,
        "remediation_runs": []
    }

    full_text = f"{sim.message or ''} {sim.service or ''} {sim.region or ''}"
    incident["embedding"] = embed(full_text)

    # Save into Cosmos
    store.upsert_incident(incident)

    # NEW — Generate logs via Service Bus too
    incident["service_bus_status"] = send_to_service_bus(incident)

    return incident


# ==================================================
# LIST INCIDENTS
# ==================================================
@app.get("/incidents")
def list_incidents(
    service: Optional[str] = None,
    severity: Optional[str] = None,
    status: Optional[str] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
):
    filters: Dict[str, Any] = {}

    if service:
        filters["service"] = service
    if severity:
        filters["severity"] = severity
    if status:
        filters["status"] = status

    return {
        "items": store.list_incidents(filters, skip, limit),
        "count": limit,
        "skip": skip,
    }


# ==================================================
# GET SINGLE INCIDENT
# ==================================================
@app.get("/incidents/{incident_id}", response_model=Incident)
def get_incident(incident_id: str):
    inc = store.get_incident(incident_id)
    if not inc:
        raise HTTPException(status_code=404, detail="Incident not found")
    return inc


# ==================================================
# REMEDIATION
# ==================================================
@app.post("/incidents/{incident_id}/remediate")
def remediate(incident_id: str):
    inc = store.get_incident(incident_id)
    if not inc:
        raise HTTPException(status_code=404, detail="Incident not found")

    run = RemediationRun(
        started_at=datetime.now(timezone.utc).isoformat(),
        result="running"
    ).model_dump()

    inc.setdefault("remediation_runs", []).append(run)
    store.upsert_incident(inc)

    result = trigger_logic_app(
        LOGIC_APP_URL,
        {"incident_id": incident_id, "actions": inc.get("remediation_suggestions", [])},
    )

    run["ended_at"] = datetime.now(timezone.utc).isoformat()
    run["result"] = "completed"
    run["details"] = result

    store.upsert_incident(inc)
    return {"status": "ok", 
            "run": run,
            "remediation_suggestions": inc.get("remediation_suggestions", [])}


# ==================================================
# SEMANTIC SEARCH
# ==================================================
@app.post("/search")
def semantic_search(q: SearchIn):
    items = store.list_incidents({}, 0, 1000)
    ranked = rank(q.query, items, "summary", q.top_k)
    return {"query": q.query, "results": ranked}
