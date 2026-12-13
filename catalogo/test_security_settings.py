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
    "email_backend": settings.EMAIL_BACKEND,
    "email_host": getattr(settings, "EMAIL_HOST", ""),
    "email_port": getattr(settings, "EMAIL_PORT", None),
    "email_host_user": getattr(settings, "EMAIL_HOST_USER", ""),
    "email_password_set": bool(getattr(settings, "EMAIL_HOST_PASSWORD", "")),
    "email_use_tls": getattr(settings, "EMAIL_USE_TLS", False),
    "email_use_ssl": getattr(settings, "EMAIL_USE_SSL", False),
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
            settings["email_backend"],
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
        environment = dict(PRODUCTION_ENV)
        environment.update({
            "DJANGO_EMAIL_USERNAME": "smtp-user",
            "DJANGO_EMAIL_PASSWORD": "test-password-only",
        })
        result = self.load_settings(environment)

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
            settings["email_backend"],
            "django.core.mail.backends.smtp.EmailBackend",
        )
        self.assertEqual(settings["email_host"], "smtp.example.test")
        self.assertEqual(settings["email_port"], 587)
        self.assertEqual(settings["email_host_user"], "smtp-user")
        self.assertTrue(settings["email_password_set"])
        self.assertEqual(settings["email_use_tls"], True)
        self.assertEqual(settings["email_use_ssl"], False)

    def test_production_without_smtp_discards_email(self):
        for smtp_host in ("", " "):
            with self.subTest(smtp_host=smtp_host):
                environment = dict(PRODUCTION_ENV)
                environment["DJANGO_EMAIL_HOST"] = smtp_host

                result = self.load_settings(environment)

                self.assertEqual(result.returncode, 0, result.stderr)
                settings = json.loads(result.stdout)
                self.assertEqual(
                    settings["email_backend"],
                    "django.core.mail.backends.dummy.EmailBackend",
                )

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
