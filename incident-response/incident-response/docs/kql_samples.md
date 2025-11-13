# KQL Samples

> Use against your Log Analytics workspace once you wire Azure resources.

## Errors over time
traces
| where timestamp > ago(24h)
| where severityLevel >= 3
| summarize count() by bin(timestamp, 5m)

## Top services by incidents (from custom table you might ingest)
Incidents_CL
| summarize count() by Service_s, Severity_s
| order by count_ desc
