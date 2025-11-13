# Example Runbook: DB Timeout

**Symptoms**: 5xx errors, latency spikes, `Database timeout` in logs.

**Checks**
1. Verify DB CPU/memory and connection pool usage.
2. Check recent deployments for config drift.
3. Validate network latency to DB region.

**Remediations**
- Scale DB read replicas.
- Increase connection pool limits.
- Restart dependent service after DB change.
