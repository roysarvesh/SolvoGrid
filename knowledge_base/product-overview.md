# Third AI Product Overview

Third AI is an enterprise retrieval and workflow platform. Organizations connect approved content sources, create an indexed workspace, and let authorized users search that workspace through the Third AI API or plugin interface.

Each workspace has an administrator, a unique workspace identifier, source connectors, and an embedding index. Search results only include documents the requesting user is permitted to access. Workspace owners can view ingestion health in Admin > Sources.

The supported deployment regions are `us-central` and `eu-west`. A workspace cannot change region after creation. Contact Technical Engineering for a region migration.

## Supported integrations

Third AI currently supports the Chrome plugin, the REST API, and source connectors for Google Drive, SharePoint, and S3. A connector is active only after the initial synchronization has completed successfully.
