from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime

class RemediationRun(BaseModel):
    started_at: datetime
    ended_at: Optional[datetime] = None
    result: str = "pending"
    details: Optional[Dict[str, Any]] = None

class Incident(BaseModel):
    id: str
    created_at: datetime
    severity: str
    services_affected: list[str] = Field(default_factory=list)
    summary: str
    correlation_ids: list[str] = Field(default_factory=list)
    correlated_logs: list[dict] = Field(default_factory=list)
    root_cause_hints: list[dict] = Field(default_factory=list)
    remediation_suggestions: list[dict] = Field(default_factory=list)
    status: str = "open"
    remediation_runs: list[RemediationRun] = Field(default_factory=list)

class SimulateIn(BaseModel):
    severity: str = "P2"
    service: str = "payments-api"
    message: str = "Database timeout executing query"
    correlation_id: Optional[str] = None
    region: Optional[str] = "eastus"
    latency_ms: Optional[int] = None
    tags: Optional[Dict[str, Any]] = None
    status: str = "open"

class SearchIn(BaseModel):
    query: str
    top_k: int = 10
