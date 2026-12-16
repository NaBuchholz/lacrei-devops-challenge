import os
import subprocess
import sys
from pathlib import Path

from django.test import SimpleTestCase


class HealthEndpointTests(SimpleTestCase):
    def test_health_should_return_ok_when_requested_with_get(self):
        response = self.client.get("/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_health_should_reject_post_requests(self):
        response = self.client.post("/health")

        self.assertEqual(response.status_code, 405)


class SettingsStartupTests(SimpleTestCase):
    def test_application_should_fail_to_start_when_secret_key_is_missing(self):
        project_root = Path(__file__).resolve().parents[1]
        environment = os.environ.copy()
        environment.pop("DJANGO_SECRET_KEY", None)

        result = subprocess.run(
            [sys.executable, str(project_root / "manage.py"), "check"],
            cwd=project_root,
            env=environment,
            capture_output=True,
            text=True,
            timeout=10,
        )

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("DJANGO_SECRET_KEY must be set.", result.stderr)
