from django.utils.translation import gettext_lazy as _
from dynamic_preferences.preferences import Section
from dynamic_preferences.registries import global_preferences_registry
from dynamic_preferences.types import StringPreference

SECTION = Section("external_services", verbose_name=_("External services"))

# slug -> (title, description, [(dynamic_setting, pref_name, label, is_secret, required), ...])
SERVICES = {
    "statens-vegvesen": (
        _("Statens vegvesen (EU-kontroll)"),
        _("Automatic periodic vehicle inspection deadline lookups."),
        [("INSPECTION_API_KEY", "inspection_api_key", _("API key"), True, True)],
    ),
    "barentswatch-ais": (
        _("BarentsWatch AIS"),
        _("Live vessel AIS positions and ship stream for boat mode."),
        [
            ("BARENTSWATCH_CLIENT_ID", "barentswatch_client_id", _("Client ID"), False, True),
            ("BARENTSWATCH_CLIENT_SECRET", "barentswatch_client_secret", _("Client secret"), True, True),
        ],
    ),
    "formbricks": (
        _("Formbricks"),
        _("Self-hosted Formbricks API backend for in-app forms."),
        [
            ("FORMBRICKS_URL", "formbricks_url", _("Formbricks URL"), False, True),
            ("FORMBRICKS_API_KEY", "formbricks_api_key", _("API key"), True, True),
            ("FORMBRICKS_WORKSPACE_ID", "formbricks_workspace_id", _("Workspace ID"), False, True),
            ("FORMBRICKS_PUBLIC_URL", "formbricks_public_url", _("Public URL"), False, False),
        ],
    ),
}

SETTING_TO_PREF = {
    setting: f"{SECTION.name}__{pref}"
    for __, __, fields in SERVICES.values()
    for setting, pref, *__ in fields
}

for __, __, _fields in SERVICES.values():
    for __, _pref, _label, *__ in _fields:
        global_preferences_registry.register(
            type(
                _pref,
                (StringPreference,),
                {"name": _pref, "verbose_name": _label, "section": SECTION, "default": "", "required": False},
            )
        )
