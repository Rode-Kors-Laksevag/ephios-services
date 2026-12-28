from django.db import models
from django.utils.translation import gettext_lazy as _

from ephios.modellogging.log import ModelFieldsLogConfig, register_model_for_logging


class ExternalService(models.Model):
    class Service(models.TextChoices):
        STATENS_VEGVESEN = "statens-vegvesen", _("Statens vegvesen (EU-kontroll)")
        BARENTSWATCH_AIS = "barentswatch-ais", _("BarentsWatch AIS")
        FORMBRICKS = "formbricks", _("Formbricks")

    service = models.CharField(
        max_length=32,
        unique=True,
        choices=Service.choices,
        verbose_name=_("Service"),
    )
    url = models.URLField(
        max_length=500,
        blank=True,
        default="",
        verbose_name=_("Base URL"),
    )
    public_url = models.URLField(
        max_length=500,
        blank=True,
        default="",
        verbose_name=_("Public URL"),
    )
    workspace_id = models.CharField(
        max_length=255,
        blank=True,
        default="",
        verbose_name=_("Workspace ID"),
    )
    api_key = models.CharField(
        max_length=255,
        blank=True,
        default="",
        verbose_name=_("API key"),
    )
    client_id = models.CharField(
        max_length=255,
        blank=True,
        default="",
        verbose_name=_("Client ID"),
    )
    client_secret = models.CharField(
        max_length=255,
        blank=True,
        default="",
        verbose_name=_("Client secret"),
    )

    class Meta:
        ordering = ["service"]
        verbose_name = _("External service")
        verbose_name_plural = _("External services")

    def __str__(self):
        return str(self.get_service_display())

    @property
    def is_configured(self):
        if self.service == self.Service.STATENS_VEGVESEN:
            return bool(self.api_key)
        if self.service == self.Service.BARENTSWATCH_AIS:
            return bool(self.client_id and self.client_secret)
        if self.service == self.Service.FORMBRICKS:
            return bool(self.url and self.api_key and self.workspace_id)
        return False

    def save(self, *args, **kwargs):
        if self.service == self.Service.STATENS_VEGVESEN:
            self.url = ""
            self.public_url = ""
            self.workspace_id = ""
            self.client_id = ""
            self.client_secret = ""
        elif self.service == self.Service.BARENTSWATCH_AIS:
            self.url = ""
            self.public_url = ""
            self.workspace_id = ""
            self.api_key = ""
        elif self.service == self.Service.FORMBRICKS:
            self.client_id = ""
            self.client_secret = ""
        super().save(*args, **kwargs)


register_model_for_logging(
    ExternalService,
    ModelFieldsLogConfig(
        unlogged_fields={"id"},
        redacted_fields={"api_key", "client_secret"},
    ),
)
