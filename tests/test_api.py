import tempfile
import unittest
from pathlib import Path
from fastapi.testclient import TestClient
from app import create_app

SAMPLE = {
    "title": "VPN not connecting",
    "description": "Connection fails from home.",
    "category": "Network",
    "priority": "High",
    "status": "Open",
}

class TicketTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "test.db"
        self.client = TestClient(create_app(self.path))

    def tearDown(self):
        self.client.close()
        self.temp.cleanup()

    def create(self, data=None):
        response = self.client.post("/api/tickets", json=data or SAMPLE)
        self.assertEqual(response.status_code, 201)
        return response.json()

    def test_create_and_read(self):
        ticket = self.create()
        self.assertEqual(self.client.get(f"/api/tickets/{ticket['id']}").json()["title"], SAMPLE["title"])
        self.assertEqual(len(self.client.get("/api/tickets").json()), 1)

    def test_update_and_filter(self):
        ticket = self.create()
        updated = self.client.put(f"/api/tickets/{ticket['id']}", json={**SAMPLE, "status": "Resolved"})
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(self.client.get("/api/tickets", params={"status":"Open"}).json(), [])
        self.assertEqual(self.client.get("/api/tickets", params={"status":"Resolved"}).json()[0]["id"], ticket["id"])

    def test_delete(self):
        ticket = self.create()
        self.assertEqual(self.client.delete(f"/api/tickets/{ticket['id']}").status_code, 204)
        self.assertEqual(self.client.get(f"/api/tickets/{ticket['id']}").status_code, 404)

    def test_invalid_input(self):
        for bad in [{"title":"   "}, {"priority":"Urgent"}, {"description":""}, {"title":"x"*101}, {"status":"Unknown"}]:
            with self.subTest(bad=bad):
                self.assertEqual(self.client.post("/api/tickets", json={**SAMPLE, **bad}).status_code, 422)
        self.assertEqual(self.client.get("/api/tickets").json(), [])

    def test_missing_ticket(self):
        self.assertEqual(self.client.get("/api/tickets/999").status_code, 404)
        self.assertEqual(self.client.put("/api/tickets/999", json=SAMPLE).status_code, 404)
        self.assertEqual(self.client.delete("/api/tickets/999").status_code, 404)

    def test_persistence(self):
        ticket = self.create()
        with TestClient(create_app(self.path)) as second:
            self.assertEqual(second.get(f"/api/tickets/{ticket['id']}").json(), ticket)

    def test_sql_injection_is_literal(self):
        value = "x'); DROP TABLE tickets; --"
        ticket = self.create({**SAMPLE, "title": value})
        self.assertEqual(self.client.get(f"/api/tickets/{ticket['id']}").json()["title"], value)

    def test_frontend_and_openapi(self):
        self.assertIn("Incidents & requests", self.client.get("/").text)
        self.assertEqual(self.client.get("/static/app.js").status_code, 200)
        self.assertIn("/api/tickets", self.client.get("/openapi.json").json()["paths"])

if __name__ == "__main__":
    unittest.main()
