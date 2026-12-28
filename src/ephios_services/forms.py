from django import forms
from django.utils.translation import gettext_lazy as _

from ephios_services.models import ExternalService

NO_AUTOFILL_ATTRS = {
    "autocomplete": "off",
    "data-lpignore": "true",
    "data-1p-ignore": "true",
}
SECRET_INPUT_ATTRS = {
    "autocomplete": "new-password",
    "data-lpignore": "true",
    "data-1p-ignore": "true",
}


class BaseServiceForm(forms.ModelForm):
    secret_fields = ()
    required_fields = ()

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._existing_secrets = {}
        for name in self.required_fields:
            if name in self.fields:
                self.fields[name].required = True
        for name in self.secret_fields:
            if name not in self.fields:
                continue
            existing = getattr(self.instance, name, "") if self.instance.pk else ""
            self._existing_secrets[name] = existing
            attrs = dict(SECRET_INPUT_ATTRS)
            if existing:
                self.fields[name].required = False
                attrs["placeholder"] = _("Leave blank to keep existing value")
            self.fields[name].widget = forms.PasswordInput(render_value=False, attrs=attrs)

    def clean(self):
        cleaned = super().clean()
        for name in self.fields:
            value = cleaned.get(name)
            if isinstance(value, str):
                cleaned[name] = value.strip()
        for name, existing in self._existing_secrets.items():
            if not cleaned.get(name):
                if existing:
                    cleaned[name] = existing
                elif name in self.required_fields:
                    self.add_error(name, _("This field is required."))
        return cleaned


class StatensVegvesenForm(BaseServiceForm):
    secret_fields = ("api_key",)
    required_fields = ("api_key",)

    class Meta:
        model = ExternalService
        fields = ["api_key"]
        labels = {"api_key": _("API key")}
        help_texts = {
            "api_key": _("Statens vegvesen API key for automatic EU-kontroll deadline lookups."),
        }


class BarentsWatchForm(BaseServiceForm):
    secret_fields = ("client_secret",)
    required_fields = ("client_id", "client_secret")

    class Meta:
        model = ExternalService
        fields = ["client_id", "client_secret"]
        labels = {
            "client_id": _("Client ID"),
            "client_secret": _("Client secret"),
        }
        help_texts = {
            "client_id": _("BarentsWatch OAuth2 client ID with AIS scope."),
            "client_secret": _("BarentsWatch OAuth2 client secret."),
        }
        widgets = {
            "client_id": forms.TextInput(attrs=NO_AUTOFILL_ATTRS),
        }


class FormbricksForm(BaseServiceForm):
    secret_fields = ("api_key",)
    required_fields = ("url", "api_key", "workspace_id")

    class Meta:
        model = ExternalService
        fields = ["url", "api_key", "workspace_id", "public_url"]
        labels = {
            "url": _("Formbricks URL"),
            "api_key": _("API key"),
            "workspace_id": _("Workspace ID"),
            "public_url": _("Public URL"),
        }
        help_texts = {
            "url": _("Base URL of your Formbricks server (for example https://forms.example.org)."),
            "api_key": _("Formbricks API key with manage access to the workspace."),
            "workspace_id": _("Formbricks workspace ID for surveys, responses, and file storage."),
            "public_url": _(
                "Optional public base URL matching Formbricks' PUBLIC_URL for public links. "
                "Leave empty to disable public links."
            ),
        }
        widgets = {
            "url": forms.URLInput(
                attrs={**NO_AUTOFILL_ATTRS, "placeholder": "https://forms.example.org"}
            ),
            "workspace_id": forms.TextInput(attrs=NO_AUTOFILL_ATTRS),
            "public_url": forms.URLInput(attrs=NO_AUTOFILL_ATTRS),
        }
