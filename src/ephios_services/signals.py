from django.db.utils import OperationalError, ProgrammingError
from django.dispatch import receiver
from django.urls import reverse
from django.utils.translation import gettext_lazy as _

from ephios.core.signals import provide_dynamic_settings, settings_sections
from ephios.core.views.settings import SETTINGS_MANAGEMENT_SECTION_KEY
from ephios_services.models import ExternalService

DYNAMIC_SETTING_MAP = {
    "INSPECTION_API_KEY": (ExternalService.Service.STATENS_VEGVESEN, "api_key"),
    "BARENTSWATCH_CLIENT_ID": (ExternalService.Service.BARENTSWATCH_AIS, "client_id"),
    "BARENTSWATCH_CLIENT_SECRET": (ExternalService.Service.BARENTSWATCH_AIS, "client_secret"),
    "FORMBRICKS_URL": (ExternalService.Service.FORMBRICKS, "url"),
    "FORMBRICKS_API_KEY": (ExternalService.Service.FORMBRICKS, "api_key"),
    "FORMBRICKS_WORKSPACE_ID": (ExternalService.Service.FORMBRICKS, "workspace_id"),
    "FORMBRICKS_PUBLIC_URL": (ExternalService.Service.FORMBRICKS, "public_url"),
}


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
    mapping = DYNAMIC_SETTING_MAP.get(name)
    if mapping is None:
        return None
    service_slug, field_name = mapping
    try:
        value = (
            ExternalService.objects.filter(service=service_slug)
            .values_list(field_name, flat=True)
            .first()
        )
    except (OperationalError, ProgrammingError):
        return None
    return value or None
