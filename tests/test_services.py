from django.test import TestCase, override_settings
from django.urls import reverse

from ephios.core.models import UserProfile
from ephios.core.signals import provide_dynamic_settings
from ephios.modellogging.models import LogEntry
from ephios_services.models import ExternalService


def read_dynamic(name):
    for __, value in provide_dynamic_settings.send(None, name=name):
        if value is not None:
            return value
    return None


@override_settings(SECURE_SSL_REDIRECT=False, ALLOWED_HOSTS=["testserver"])
class ExternalServicesTests(TestCase):
    def setUp(self):
        self.member = UserProfile.objects.create(email="member@example.test", display_name="Member")
        self.staff = UserProfile.objects.create(
            email="staff@example.test", display_name="Staff", is_staff=True
        )

    def test_unconfigured_by_default_and_staff_only(self):
        list_url = reverse("services:list")
        self.assertEqual(self.client.get(list_url).status_code, 302)
        self.client.force_login(self.member)
        self.assertEqual(self.client.get(list_url).status_code, 403)
        self.assertEqual(
            self.client.get(reverse("services:edit", args=["statens-vegvesen"])).status_code, 403
        )

        for key in (
            "INSPECTION_API_KEY",
            "BARENTSWATCH_CLIENT_ID",
            "BARENTSWATCH_CLIENT_SECRET",
            "FORMBRICKS_URL",
            "FORMBRICKS_API_KEY",
            "FORMBRICKS_WORKSPACE_ID",
            "FORMBRICKS_PUBLIC_URL",
        ):
            self.assertIsNone(read_dynamic(key), key)
        self.assertTrue(read_dynamic("EXTERNAL_SERVICES_MANAGES_FORMBRICKS"))

        self.client.force_login(self.staff)
        instance_page = self.client.get(reverse("core:settings_instance"))
        self.assertContains(instance_page, list_url)

        page = self.client.get(list_url)
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, "Statens vegvesen (EU-kontroll)")
        self.assertContains(page, "BarentsWatch AIS")
        self.assertContains(page, "Formbricks")
        self.assertNotContains(page, "http://formbricks:3000")
        self.assertEqual(self.client.get(reverse("services:edit", args=["unknown"])).status_code, 404)

    def test_statens_vegvesen_configure_keep_secret_and_remove(self):
        self.client.force_login(self.staff)
        list_url = reverse("services:list")
        edit_url = reverse("services:edit", args=["statens-vegvesen"])
        delete_url = reverse("services:delete", args=["statens-vegvesen"])

        form_page = self.client.get(edit_url)
        self.assertEqual(form_page.status_code, 200)
        self.assertContains(form_page, 'autocomplete="off"')
        self.assertContains(form_page, 'autocomplete="new-password"')
        self.assertContains(form_page, 'name="api_key"')
        for absent in ('name="name"', 'name="service"', 'name="client_id"', 'name="is_active"'):
            self.assertNotContains(form_page, absent)

        # Blank submit rejected on initial setup
        self.assertEqual(self.client.post(edit_url, {"api_key": ""}).status_code, 200)
        self.assertIsNone(read_dynamic("INSPECTION_API_KEY"))

        # Save secret
        self.assertRedirects(self.client.post(edit_url, {"api_key": "svv-top-secret"}), list_url)
        self.assertEqual(read_dynamic("INSPECTION_API_KEY"), "svv-top-secret")

        # Edit page never echoes secret back into HTML
        edit_again = self.client.get(edit_url)
        self.assertNotContains(edit_again, "svv-top-secret")
        self.assertContains(edit_again, "Leave blank to keep existing value")

        # Submitting blank keeps existing secret
        self.assertRedirects(self.client.post(edit_url, {"api_key": ""}), list_url)
        self.assertEqual(read_dynamic("INSPECTION_API_KEY"), "svv-top-secret")

        # Audit log redacts api_key
        for entry in LogEntry.objects.all():
            self.assertNotIn("svv-top-secret", str(entry.data))

        # Remove credentials
        self.assertEqual(self.client.get(delete_url).status_code, 200)
        self.assertRedirects(self.client.post(delete_url), list_url)
        self.assertIsNone(read_dynamic("INSPECTION_API_KEY"))
        self.assertFalse(ExternalService.objects.exists())

    def test_barentswatch_configure_and_update_without_leaking_secret(self):
        self.client.force_login(self.staff)
        list_url = reverse("services:list")
        edit_url = reverse("services:edit", args=["barentswatch-ais"])

        form_page = self.client.get(edit_url)
        self.assertContains(form_page, 'name="client_id"')
        self.assertContains(form_page, 'name="client_secret"')
        self.assertNotContains(form_page, 'name="api_key"')

        # Missing secret rejected on initial setup
        self.assertEqual(
            self.client.post(edit_url, {"client_id": "bw-client", "client_secret": ""}).status_code,
            200,
        )

        self.assertRedirects(
            self.client.post(
                edit_url, {"client_id": "bw-client", "client_secret": "bw-super-secret"}
            ),
            list_url,
        )
        self.assertEqual(read_dynamic("BARENTSWATCH_CLIENT_ID"), "bw-client")
        self.assertEqual(read_dynamic("BARENTSWATCH_CLIENT_SECRET"), "bw-super-secret")

        edit_page = self.client.get(edit_url)
        self.assertContains(edit_page, "bw-client")
        self.assertNotContains(edit_page, "bw-super-secret")

        # Update client_id while keeping existing secret
        self.assertRedirects(
            self.client.post(edit_url, {"client_id": "bw-client-2", "client_secret": ""}),
            list_url,
        )
        self.assertEqual(read_dynamic("BARENTSWATCH_CLIENT_ID"), "bw-client-2")
        self.assertEqual(read_dynamic("BARENTSWATCH_CLIENT_SECRET"), "bw-super-secret")

        for entry in LogEntry.objects.all():
            self.assertNotIn("bw-super-secret", str(entry.data))

    def test_formbricks_configure_and_optional_public_url(self):
        self.client.force_login(self.staff)
        list_url = reverse("services:list")
        edit_url = reverse("services:edit", args=["formbricks"])

        form_page = self.client.get(edit_url)
        self.assertNotContains(form_page, "http://formbricks:3000")
        for field in ("url", "api_key", "workspace_id", "public_url"):
            self.assertContains(form_page, f'name="{field}"')

        self.assertRedirects(
            self.client.post(
                edit_url,
                {
                    "url": "https://forms.internal.test",
                    "api_key": "fb-key-123",
                    "workspace_id": "ws-abc",
                    "public_url": "",
                },
            ),
            list_url,
        )
        self.assertEqual(read_dynamic("FORMBRICKS_URL"), "https://forms.internal.test")
        self.assertEqual(read_dynamic("FORMBRICKS_API_KEY"), "fb-key-123")
        self.assertEqual(read_dynamic("FORMBRICKS_WORKSPACE_ID"), "ws-abc")
        self.assertIsNone(read_dynamic("FORMBRICKS_PUBLIC_URL"))

        # Add public URL while preserving existing api_key
        self.assertRedirects(
            self.client.post(
                edit_url,
                {
                    "url": "https://forms.internal.test",
                    "api_key": "",
                    "workspace_id": "ws-abc",
                    "public_url": "https://forms.example.test",
                },
            ),
            list_url,
        )
        self.assertEqual(read_dynamic("FORMBRICKS_API_KEY"), "fb-key-123")
        self.assertEqual(read_dynamic("FORMBRICKS_PUBLIC_URL"), "https://forms.example.test")
