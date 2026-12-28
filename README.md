# ephios-services

Standalone **External services** plugin for stock [ephios](https://ephios.de/) (`>= 0.27`).

Adds **Settings -> Management -> External services** (`/services/`) for optional external API credentials and exposes them via stock `provide_dynamic_settings`:

- **Statens vegvesen (EU-kontroll)** — `INSPECTION_API_KEY`
- **BarentsWatch AIS** — `BARENTSWATCH_CLIENT_ID`, `BARENTSWATCH_CLIENT_SECRET`
- **Formbricks** — `FORMBRICKS_URL`, `FORMBRICKS_API_KEY`, `FORMBRICKS_WORKSPACE_ID`, `FORMBRICKS_PUBLIC_URL`

Stores values in stock `django-dynamic-preferences` (zero extra models or migrations). All services start unconfigured; secrets are never echoed back into HTML inputs.

## Installation

```bash
pip install ephios-services
```

Enable **External services** (`ephios_services`) under **Settings -> General -> Enabled plugins**.
