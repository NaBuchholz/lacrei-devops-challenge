from django.test import SimpleTestCase


class HealthEndpointTests(SimpleTestCase):
    def test_health_should_return_ok_when_requested_with_get(self):
        response = self.client.get("/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_health_should_reject_post_requests(self):
        response = self.client.post("/health")

        self.assertEqual(response.status_code, 405)
