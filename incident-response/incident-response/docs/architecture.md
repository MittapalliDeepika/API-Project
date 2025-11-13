# Architecture (Local-first → Azure)

- **FastAPI** provides the REST interface.
- **Azure Functions** (Service Bus trigger) processes alerts into incidents.
- **Cosmos DB** is optional; local JSON store is used if env is missing.
- **Logic App** webhook is optional; remediation is simulated if URL not provided.
- **Semantic search** uses lightweight TF cosine similarity, no heavy models.

Switch env to Azure when ready by populating `.env` and `local.settings.json`.
