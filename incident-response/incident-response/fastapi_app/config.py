import os
from dotenv import load_dotenv


# Load .env from root directory
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV_PATH = os.path.join(BASE_DIR, ".env")
load_dotenv(ENV_PATH)

# ---------------------------
# Cosmos DB Settings
# ---------------------------
COSMOS_URL = os.getenv("COSMOS_URL")
COSMOS_KEY = os.getenv("COSMOS_KEY")
COSMOS_DB = os.getenv("COSMOS_DB", "IncidentDB")
COSMOS_CONTAINER = os.getenv("COSMOS_CONTAINER", "Incidents")

# ---------------------------
# Logic App (optional)
# ---------------------------
LOGIC_APP_URL = os.getenv("LOGIC_APP_URL")

# ---------------------------
# Local fallback
# ---------------------------
LOCAL_STORE = os.getenv("LOCAL_STORE", "incidents.json")

# ---------------------------
# Service Bus Settings
# ---------------------------
SERVICEBUS_CONNECTION = os.getenv("SERVICEBUS_CONNECTION")
SERVICEBUS_QUEUE = os.getenv("SERVICEBUS_QUEUE", "queue-remedian")
