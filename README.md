# ephios-services

Standalone **External services** plugin for stock [ephios](https://ephios.de/) (`>= 0.27`).

Provides a dedicated **Settings -> Management -> External services** page (`/services/`) where staff can configure optional credentials for external APIs, exposed cleanly to other plugins through stock ephios's `provide_dynamic_settings` signal:

- **Statens vegvesen (EU-kontroll)** — `INSPECTION_API_KEY`
- **BarentsWatch AIS** — `BARENTSWATCH_CLIENT_ID`, `BARENTSWATCH_CLIENT_SECRET`
- **Formbricks** — `FORMBRICKS_URL`, `FORMBRICKS_API_KEY`, `FORMBRICKS_WORKSPACE_ID`, `FORMBRICKS_PUBLIC_URL`

All services start strictly unconfigured out of the box. Stored secrets are redacted from audit logs and never echoed back into HTML form inputs.

## Installation

```bash
pip install ephios-services
python -m ephios migrate
```

Enable **External services** (`ephios_services`) under **Settings -> General -> Enabled plugins**.

## Compatibility

Built strictly on stock `ephios==0.27.1` plugin APIs (`PluginConfig`, `settings_sections`, `provide_dynamic_settings`, `StaffRequiredMixin`, `modellogging`) with zero core modifications and zero hard dependencies on other plugins.
