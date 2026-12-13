import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from django.test import RequestFactory, SimpleTestCase, override_settings


BASE_DIR = Path(__file__).resolve().parent.parent
SETTINGS_PROBE = """
import json
import tienda_juegos.settings as settings

mailer_backend = getattr(settings, "MAILERS", {}).get("default", {}).get("BACKEND")
if mailer_backend is None:
    mailer_backend = settings.EMAIL_BACKEND

print(json.dumps({
    "debug": settings.DEBUG,
    "secret_key_set": bool(settings.SECRET_KEY),
    "allowed_hosts": settings.ALLOWED_HOSTS,
    "session_cookie_secure": settings.SESSION_COOKIE_SECURE,
    "csrf_cookie_secure": settings.CSRF_COOKIE_SECURE,
    "ssl_redirect": settings.SECURE_SSL_REDIRECT,
    "hsts_seconds": settings.SECURE_HSTS_SECONDS,
    "nosniff": settings.SECURE_CONTENT_TYPE_NOSNIFF,
    "x_frame_options": settings.X_FRAME_OPTIONS,
    "mailer_backend": mailer_backend,
    "data_dir": str(settings.DATA_DIR),
    "database_path": str(settings.DATABASES["default"]["NAME"]),
    "media_root": str(settings.MEDIA_ROOT),
    "proxy_ssl_header": settings.SECURE_PROXY_SSL_HEADER,
}))
"""

PRODUCTION_ENV = {
    "DJANGO_ENV": "production",
    "DJANGO_DEBUG": "false",
    "DJANGO_SECRET_KEY": "test-key-not-for-production-" + ("x" * 64),
    "DJANGO_ALLOWED_HOSTS": "tienda.example.test",
    "DJANGO_CSRF_TRUSTED_ORIGINS": "https://tienda.example.test",
    "DJANGO_DATA_DIR": str(Path(tempfile.gettempdir()) / "railway-settings-test"),
    "DJANGO_EMAIL_HOST": "smtp.example.test",
}


class ProductionSettingsTests(SimpleTestCase):
    def load_settings(self, overrides):
        environment = os.environ.copy()
        for name in tuple(environment):
            if name.startswith("DJANGO_"):
                environment.pop(name)
        environment.update(overrides)
        return subprocess.run(
            [sys.executable, "-c", SETTINGS_PROBE],
            cwd=BASE_DIR,
            env=environment,
            capture_output=True,
            text=True,
            check=False,
        )

    def test_development_defaults_remain_usable(self):
        result = self.load_settings({})

        self.assertEqual(result.returncode, 0, result.stderr)
        settings = json.loads(result.stdout)
        self.assertTrue(settings["debug"])
        self.assertTrue(settings["secret_key_set"])
        self.assertEqual(
            settings["allowed_hosts"],
            ["localhost", "127.0.0.1", "[::1]"],
        )
        self.assertFalse(settings["session_cookie_secure"])
        self.assertFalse(settings["csrf_cookie_secure"])
        self.assertFalse(settings["ssl_redirect"])
        self.assertEqual(settings["data_dir"], str(BASE_DIR))
        self.assertEqual(settings["database_path"], str(BASE_DIR / "db.sqlite3"))
        self.assertEqual(settings["media_root"], str(BASE_DIR / "media"))
        self.assertEqual(
            settings["mailer_backend"],
            "django.core.mail.backends.console.EmailBackend",
        )

    def test_production_requires_secret_key(self):
        environment = dict(PRODUCTION_ENV)
        environment.pop("DJANGO_SECRET_KEY")

        result = self.load_settings(environment)

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("DJANGO_SECRET_KEY es obligatorio", result.stderr)

    def test_production_rejects_debug_and_unrestricted_hosts(self):
        cases = (
            {"DJANGO_DEBUG": "true"},
            {"DJANGO_ALLOWED_HOSTS": ""},
            {"DJANGO_ALLOWED_HOSTS": "*"},
        )

        for changes in cases:
            with self.subTest(changes=changes):
                environment = dict(PRODUCTION_ENV)
                environment.update(changes)
                result = self.load_settings(environment)
                self.assertNotEqual(result.returncode, 0)

    def test_production_rejects_non_https_csrf_origins(self):
        environment = dict(PRODUCTION_ENV)
        environment["DJANGO_CSRF_TRUSTED_ORIGINS"] = (
            "http://tienda.example.test"
        )

        result = self.load_settings(environment)

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("solo acepta orígenes HTTPS", result.stderr)

    def test_production_enables_secure_settings_and_smtp(self):
        result = self.load_settings(PRODUCTION_ENV)

        self.assertEqual(result.returncode, 0, result.stderr)
        settings = json.loads(result.stdout)
        self.assertFalse(settings["debug"])
        self.assertTrue(settings["session_cookie_secure"])
        self.assertTrue(settings["csrf_cookie_secure"])
        self.assertTrue(settings["ssl_redirect"])
        self.assertEqual(settings["hsts_seconds"], 31536000)
        self.assertTrue(settings["nosniff"])
        self.assertEqual(settings["x_frame_options"], "DENY")
        self.assertEqual(
            settings["mailer_backend"],
            "django.core.mail.backends.smtp.EmailBackend",
        )

    def test_production_requires_smtp_host(self):
        environment = dict(PRODUCTION_ENV)
        environment.pop("DJANGO_EMAIL_HOST")

        result = self.load_settings(environment)

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("DJANGO_EMAIL_HOST es obligatorio", result.stderr)

    def test_production_requires_persistent_data_dir(self):
        invalid_paths = (
            None,
            "relative-data",
            str(BASE_DIR),
            str(BASE_DIR.parent),
        )

        for data_dir in invalid_paths:
            with self.subTest(data_dir=data_dir):
                environment = dict(PRODUCTION_ENV)
                if data_dir is None:
                    environment.pop("DJANGO_DATA_DIR")
                else:
                    environment["DJANGO_DATA_DIR"] = data_dir

                result = self.load_settings(environment)

                self.assertNotEqual(result.returncode, 0)

    def test_production_uses_volume_for_database_and_media(self):
        result = self.load_settings(PRODUCTION_ENV)

        self.assertEqual(result.returncode, 0, result.stderr)
        settings = json.loads(result.stdout)
        self.assertEqual(settings["data_dir"], PRODUCTION_ENV["DJANGO_DATA_DIR"])
        self.assertEqual(
            settings["database_path"],
            str(Path(PRODUCTION_ENV["DJANGO_DATA_DIR"]) / "db.sqlite3"),
        )
        self.assertEqual(
            settings["media_root"],
            str(Path(PRODUCTION_ENV["DJANGO_DATA_DIR"]) / "media"),
        )
        self.assertEqual(
            settings["proxy_ssl_header"],
            ["HTTP_X_FORWARDED_PROTO", "https"],
        )

    @override_settings(SECURE_PROXY_SSL_HEADER=("HTTP_X_FORWARDED_PROTO", "https"))
    def test_railway_https_forwarded_header_marks_request_secure(self):
        request = RequestFactory().get(
            "/", HTTP_X_FORWARDED_PROTO="https"
        )

        self.assertTrue(request.is_secure())

    def test_invalid_host_header_is_rejected(self):
        response = self.client.get("/", HTTP_HOST="not-allowed.example.test")

        self.assertEqual(response.status_code, 400)
