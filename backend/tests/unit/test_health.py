import unittest
from unittest.mock import patch

from httpx import ASGITransport, AsyncClient

from app.main import app


class HealthTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self) -> None:
        self.client = AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        )
        self.addAsyncCleanup(self.client.aclose)

    async def test_liveness_does_not_require_database_configuration(self) -> None:
        with patch.dict("os.environ", {}, clear=True):
            response = await self.client.get("/health/live")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    async def test_readiness_is_unavailable_without_database_configuration(
        self,
    ) -> None:
        with patch.dict("os.environ", {}, clear=True):
            response = await self.client.get("/health/ready")

        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json(), {"status": "unavailable"})

    async def test_readiness_queries_configured_database(self) -> None:
        url = "postgresql://localhost/foundation"
        with (
            patch.dict("os.environ", {"DATABASE_URL": url}, clear=True),
            patch("app.main.psycopg.connect") as connect,
        ):
            response = await self.client.get("/health/ready")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})
        connect.return_value.__enter__.return_value.execute.assert_called_once_with(
            "SELECT 1"
        )

    async def test_readiness_hides_invalid_database_settings(self) -> None:
        with patch.dict(
            "os.environ", {"DATABASE_URL": "secret_fixture=example"}, clear=True
        ):
            response = await self.client.get("/health/ready")

        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json(), {"status": "unavailable"})
