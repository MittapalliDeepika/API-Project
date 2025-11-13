from __future__ import annotations
import json, os, threading
from typing import Optional, List, Dict, Any
from datetime import datetime
from .config import COSMOS_URL, COSMOS_KEY, COSMOS_DB, COSMOS_CONTAINER, LOCAL_STORE

_lock = threading.Lock()

# Try import Cosmos
try:
    from azure.cosmos import CosmosClient, PartitionKey
    cosmos_available = True
except Exception:
    cosmos_available = False
    CosmosClient = None


class IncidentStore:
    def __init__(self) -> None:

        # Enable cosmos only if all values exist
        self.use_cosmos = (
            bool(COSMOS_URL and COSMOS_KEY)
            and cosmos_available
        )

        self.local_path = os.path.join(os.path.dirname(__file__), LOCAL_STORE)
        if not os.path.exists(self.local_path):
            with open(self.local_path, "w", encoding="utf-8") as f:
                json.dump([], f)

        if self.use_cosmos:
            try:
                self._client = CosmosClient(COSMOS_URL, credential=COSMOS_KEY)
                self._db = self._client.create_database_if_not_exists(id=COSMOS_DB)
                self._container = self._db.create_container_if_not_exists(
                    id=COSMOS_CONTAINER,
                    partition_key=PartitionKey(path="/severity"),
                    offer_throughput=400
                )
                print("🚀 Connected to Cosmos DB successfully")
            except Exception as e:
                print("❌ Cosmos DB connection failed:", e)
                self.use_cosmos = False
        else:
            print("⚠️ Cosmos DB disabled — Using local JSON")

    # =====================================
    # Local functions
    # =====================================
    def _read_local(self) -> list:
        with _lock:
            with open(self.local_path, "r", encoding="utf-8") as f:
                return json.load(f)

    def _write_local(self, data: list):
        with _lock:
            with open(self.local_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, default=str)

    # =====================================
    # Utility: JSON Safe Conversion
    # =====================================
    def _sanitize(self, obj):
        """Convert datetimes and other non-serializable types to JSON-safe values."""
        if isinstance(obj, datetime):
            return obj.isoformat()
        if isinstance(obj, (set, tuple)):
            return list(obj)
        if isinstance(obj, bytes):
            return obj.decode("utf-8", errors="ignore")
        return obj

    def _make_json_safe(self, incident: dict) -> dict:
        """Deeply sanitize the incident dict before storing in Cosmos."""
        return json.loads(json.dumps(incident, default=self._sanitize))

    # =====================================
    # UPSERT (Create or Update)
    # =====================================
    def upsert_incident(self, incident: dict) -> dict:
        """Insert or update incident safely (handles Cosmos JSON serialization)."""
        safe_incident = self._make_json_safe(incident)

        if self.use_cosmos:
            try:
                self._container.upsert_item(safe_incident)
                print(f"✅ Incident {safe_incident.get('id')} stored in Cosmos DB.")
                return safe_incident
            except Exception as e:
                print(f"❌ Cosmos upsert failed for incident {safe_incident.get('id')}: {e}")
                print("⚠️ Falling back to local JSON store...")

        # Local fallback
        data = self._read_local()
        data = [d for d in data if d["id"] != safe_incident["id"]]
        data.append(safe_incident)
        self._write_local(data)
        print(f"💾 Incident {safe_incident.get('id')} stored locally.")
        return safe_incident

    # =====================================
    # Get Single Incident
    # =====================================
    def get_incident(self, incident_id: str) -> Optional[dict]:
        """Retrieve one incident from Cosmos or fallback JSON store."""
        if self.use_cosmos:
            try:
                query = "SELECT * FROM c WHERE c.id=@id"
                params = [{"name": "@id", "value": incident_id}]
                items = list(self._container.query_items(
                    query=query,
                    parameters=params,
                    enable_cross_partition_query=True
                ))
                if items:
                    incident = items[0]
                    # ensure the key exists even if empty
                    incident.setdefault("remediation_suggestions", [])
                    return incident
            except Exception as e:
                print(f"❌ Cosmos read failed for {incident_id}: {e}")

        # Local fallback
        data = self._read_local()
        for d in data:
            if d["id"] == incident_id:
                d.setdefault("remediation_suggestions", [])
                return d
        return None

    # =====================================
    # List Incidents
    # =====================================
    def list_incidents(self, filters: dict, skip: int = 0, limit: int = 50):
        """List all incidents with optional filtering."""
        if self.use_cosmos:
            try:
                query = "SELECT * FROM c"
                clauses = []
                params = []

                if "service" in filters:
                    clauses.append("ARRAY_CONTAINS(c.services_affected, @service)")
                    params.append({"name": "@service", "value": filters["service"]})

                if "severity" in filters:
                    clauses.append("c.severity = @severity")
                    params.append({"name": "@severity", "value": filters["severity"]})

                if "status" in filters:
                    clauses.append("c.status = @status")
                    params.append({"name": "@status", "value": filters["status"]})

                if clauses:
                    query += " WHERE " + " AND ".join(clauses)

                query += " ORDER BY c.created_at DESC"

                results = list(self._container.query_items(
                    query=query,
                    parameters=params,
                    enable_cross_partition_query=True
                ))

                for r in results:
                    r.setdefault("remediation_suggestions", [])
                return results[skip:skip + limit]

            except Exception as e:
                print("❌ Cosmos query failed:", e)

        # Local fallback
        data = sorted(self._read_local(), key=lambda x: x.get("created_at", ""), reverse=True)

        def match(d):
            if "service" in filters and filters["service"] not in d.get("services_affected", []):
                return False
            if "severity" in filters and d.get("severity") != filters["severity"]:
                return False
            if "status" in filters and d.get("status") != filters["status"]:
                return False
            return True

        filtered = [d for d in data if match(d)]
        for d in filtered:
            d.setdefault("remediation_suggestions", [])
        return filtered[skip:skip + limit]


# Global store instance
store = IncidentStore()
