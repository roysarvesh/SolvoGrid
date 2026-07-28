# Error Code Reference and Escalation Policy

| Code | Meaning | First action |
| --- | --- | --- |
| E401_CONNECTOR_AUTH | Connector credential is missing or expired | Reconnect the source in Admin > Sources. |
| E403_WORKSPACE_ACCESS | User or token lacks workspace access | Verify membership and token scope. |
| E409_INDEX_BUSY | An index operation is already running | Wait for the existing job to finish. |
| E429_RATE_LIMIT | API token exceeded 60 requests/minute | Back off and retry with exponential delay. |
| E503_INDEX_UNAVAILABLE | Search index is temporarily unavailable | Check index status and retry later. |

## Engineer escalation policy

Escalate to Technical Engineering when the issue cannot be resolved by the documentation, a documented step fails, an index remains `syncing` for more than 60 minutes, data appears to be missing after a successful sync, or a security incident is suspected. Include the workspace ID, timestamp, request ID if available, exact error code, and a short reproduction sequence.
