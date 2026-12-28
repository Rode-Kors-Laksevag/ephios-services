from django.test import TestCase, override_settings
from django.urls import reverse

from ephios.core.models import UserProfile
from ephios.core.signals import provide_dynamic_settings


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
        self.assertEqual(
            self.client.post(reverse("services:remove", args=["statens-vegvesen"])).status_code,
            403,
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
        self.assertContains(self.client.get(reverse("core:settings_instance")), list_url)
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
        remove_url = reverse("services:remove", args=["statens-vegvesen"])

        form_page = self.client.get(edit_url)
        self.assertContains(form_page, 'autocomplete="off"')
        self.assertContains(form_page, 'autocomplete="new-password"')
        self.assertContains(form_page, 'name="inspection_api_key"')
        for absent in ('name="name"', 'name="service"', 'name="is_active"'):
            self.assertNotContains(form_page, absent)

        self.assertEqual(self.client.post(edit_url, {"inspection_api_key": ""}).status_code, 200)
        self.assertRedirects(
            self.client.post(edit_url, {"inspection_api_key": "svv-top-secret"}), list_url
        )
        self.assertEqual(read_dynamic("INSPECTION_API_KEY"), "svv-top-secret")

        # Edit page never echoes secret back and blank keeps existing value
        edit_again = self.client.get(edit_url)
        self.assertNotContains(edit_again, "svv-top-secret")
        self.assertContains(edit_again, "Leave blank to keep existing value")
        self.assertRedirects(self.client.post(edit_url, {"inspection_api_key": ""}), list_url)
        self.assertEqual(read_dynamic("INSPECTION_API_KEY"), "svv-top-secret")

        # Remove via POST clears credentials
        self.assertEqual(self.client.get(remove_url).status_code, 405)
        self.assertRedirects(self.client.post(remove_url), list_url)
        self.assertIsNone(read_dynamic("INSPECTION_API_KEY"))

    def test_barentswatch_and_formbricks_roundtrip(self):
        self.client.force_login(self.staff)
        list_url = reverse("services:list")

        bw_url = reverse("services:edit", args=["barentswatch-ais"])
        self.assertRedirects(
            self.client.post(
                bw_url,
                {
                    "barentswatch_client_id": "bw-client",
                    "barentswatch_client_secret": "bw-secret",
                },
            ),
            list_url,
        )
        self.assertEqual(read_dynamic("BARENTSWATCH_CLIENT_ID"), "bw-client")
        self.assertEqual(read_dynamic("BARENTSWATCH_CLIENT_SECRET"), "bw-secret")
        self.assertNotContains(self.client.get(bw_url), "bw-secret")

        fb_url = reverse("services:edit", args=["formbricks"])
        self.assertRedirects(
            self.client.post(
                fb_url,
                {
                    "formbricks_url": "https://forms.internal.test",
                    "formbricks_api_key": "fb-key-123",
                    "formbricks_workspace_id": "ws-abc",
                    "formbricks_public_url": "",
                },
            ),
            list_url,
        )
        self.assertEqual(read_dynamic("FORMBRICKS_URL"), "https://forms.internal.test")
        self.assertEqual(read_dynamic("FORMBRICKS_API_KEY"), "fb-key-123")
        self.assertEqual(read_dynamic("FORMBRICKS_WORKSPACE_ID"), "ws-abc")
        self.assertIsNone(read_dynamic("FORMBRICKS_PUBLIC_URL"))
