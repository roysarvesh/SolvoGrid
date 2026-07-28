# Installation and Plugin Configuration

## Chrome plugin installation

Administrators install the Third AI Chrome plugin from the approved browser-extension catalog. After installation, users select **Sign in with Third AI** and authenticate with their organization identity provider. The plugin badge becomes green only after a workspace is selected.

If the badge remains gray, open the plugin menu and select the correct workspace. If no workspace is listed, the user needs a workspace membership assignment from an administrator.

## Plugin configuration

In Admin > Plugin Settings, configure the API base URL and allowed domains. The default API base URL is `https://api.thirdai.example/v1`. Do not place API keys in the browser plugin. The plugin uses a short-lived user session token obtained through sign-in.

After changing allowed domains, users must refresh the browser tab. Chrome may require a plugin reload before changed settings are visible.
