import json
import os
import logging
from datetime import datetime, timezone
import azure.functions as func
from azure.cosmos import CosmosClient


# Cosmos DB config from App Settings
COSMOS_URL = os.environ["COSMOS_URL"]
COSMOS_KEY = os.environ["COSMOS_KEY"]
COSMOS_DB = os.environ["COSMOS_DB"]
COSMOS_CONTAINER = os.environ["COSMOS_CONTAINER"]

client = CosmosClient(COSMOS_URL, COSMOS_KEY)
database = client.get_database_client(COSMOS_DB)
container = database.get_container_client(COSMOS_CONTAINER)

def main(msg: func.ServiceBusMessage) -> None:
    logging.info("Processing alert from Service Bus...")

    # Get message body
    body = msg.get_body().decode("utf-8")

    # Parse JSON safely
    try:
        payload = json.loads(body)
    except:
        logging.warning("Invalid JSON received")
        payload = {"raw": body}

    # Create Incident Record
    incident_id = f"INC-{datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')}"

    incident = {
        "id": incident_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "severity": payload.get("severity", "P3"),
        "services_affected": [payload.get("service", "unknown")],
        "summary": payload.get("message", "Alert from Service Bus"),
        "correlation_ids": [payload.get("correlation_id")] if payload.get("correlation_id") else [],
        "correlated_logs": [payload],
        "status": "open",
        "type": "function-incident"
    }

    # Save to Cosmos DB
    container.upsert_item(incident)

    logging.info(f"Incident stored in Cosmos DB: {incident_id}")
