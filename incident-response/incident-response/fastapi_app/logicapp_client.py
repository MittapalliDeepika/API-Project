from __future__ import annotations
import json, urllib.request
from typing import Optional

def trigger_logic_app(url: Optional[str], payload: dict) -> dict:
    if not url:
        return {"status":"simulated","detail":"No LOGIC_APP_URL set; simulated remediation."}
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={"Content-Type":"application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=20) as resp:
        body = resp.read()
        try:
            return json.loads(body.decode("utf-8"))
        except Exception:
            return {"status":"ok","raw":body.decode("utf-8", errors="ignore")}
