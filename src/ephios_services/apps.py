from django.utils.translation import gettext_lazy as _

from ephios.core.plugins import PluginConfig


class PluginApp(PluginConfig):
    name = "ephios_services"
    label = "services"

    class EphiosPluginMeta:
        name = _("External services")
        author = "Laksevåg Røde Kors"
        description = _(
            "Configure optional credentials for external services such as Statens vegvesen "
            "(EU-kontroll), BarentsWatch AIS, and Formbricks."
        )

    def ready(self):
        from . import signals  # noqa: F401
