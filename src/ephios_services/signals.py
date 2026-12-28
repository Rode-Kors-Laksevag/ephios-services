from django.db.utils import OperationalError, ProgrammingError
from django.dispatch import receiver
from django.urls import reverse
from django.utils.translation import gettext_lazy as _
from dynamic_preferences.registries import global_preferences_registry

from ephios.core.signals import provide_dynamic_settings, settings_sections
from ephios.core.views.settings import SETTINGS_MANAGEMENT_SECTION_KEY
from ephios_services.dynamic_preferences_registry import SETTING_TO_PREF


@receiver(settings_sections, dispatch_uid="ephios_services.settings_sections")
def add_settings_section(sender, request, **kwargs):
    if not request.user.is_staff:
        return []
    match = request.resolver_match
    return [
        {
            "label": _("External services"),
            "url": reverse("services:list"),
            "group": SETTINGS_MANAGEMENT_SECTION_KEY,
            "active": bool(match and match.app_name == "services"),
        }
    ]


@receiver(provide_dynamic_settings, dispatch_uid="ephios_services.provide_dynamic_settings")
def provide_credentials(sender, name, **kwargs):
    if name == "EXTERNAL_SERVICES_MANAGES_FORMBRICKS":
        return True
    key = SETTING_TO_PREF.get(name)
    if not key:
        return None
    try:
        return global_preferences_registry.manager().get(key, no_cache=True) or None
    except (OperationalError, ProgrammingError):
        return None
