# Security and Administration

Administrators manage users, workspace membership, API tokens, source connectors, and audit-log exports. Least privilege is required: assign users only to workspaces and sources they need.

Third AI encrypts data in transit using TLS and encrypts indexed content at rest. API tokens must never be committed to source control or included in browser configuration. Rotate a token immediately if it is exposed.

Audit logs record administrator actions, connector changes, token creation, and index operations. Audit-log exports are available to workspace administrators for 90 days.
