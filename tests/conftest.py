import pytest
from django.core.cache import cache
from django.utils import translation
from dynamic_preferences.registries import global_preferences_registry

from ephios.core.models import UserProfile


@pytest.fixture(autouse=True)
def _stock_ephios_test_env(settings, db):
    """Run all tests in English with ephios_services enabled against stock ephios.settings."""
    settings.LANGUAGE_CODE = "en"
    settings.COMPRESS_ENABLED = False
    settings.COMPRESS_PRECOMPILERS = ()
    settings.SECURE_SSL_REDIRECT = False
    settings.ALLOWED_HOSTS = ["testserver", "localhost", "127.0.0.1"]
    settings.PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]

    lang_field = UserProfile._meta.get_field("preferred_language")
    previous_lang_default = lang_field.default
    lang_field.default = "en"

    cache.clear()
    preferences = global_preferences_registry.manager()
    previous_plugins = list(preferences["general__enabled_plugins"])
    if "ephios_services" not in previous_plugins:
        preferences["general__enabled_plugins"] = [*previous_plugins, "ephios_services"]

    try:
        with translation.override("en"):
            yield
    finally:
        lang_field.default = previous_lang_default
        preferences["general__enabled_plugins"] = previous_plugins
        cache.clear()
