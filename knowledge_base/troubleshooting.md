# Troubleshooting Guide

## No search results

First confirm the workspace ID and that the index status is `ready`. Then verify the connector completed an initial sync and that the searching user has permission to the source document. A newly uploaded source can take up to 15 minutes to appear after the connector reports successful synchronization.

## Connector authentication failed

For `E401_CONNECTOR_AUTH`, reconnect the source from Admin > Sources. The administrator must authorize the connector using an account that can read the selected source. Do not repeatedly retry with the same expired credential; it will not refresh the connector authorization.

## Plugin cannot sign in

Check that third-party cookies are allowed for the organization identity provider and that the browser clock is accurate. If the error persists after signing out and reopening the plugin, collect the plugin version and the exact error code before escalating.
