"""Run the full signup request through the FastAPI app directly (no HTTP layer)."""
import asyncio
import traceback

from fastapi.testclient import TestClient
from app.main import app


def test_sync():
    with TestClient(app, raise_server_exceptions=False) as client:
        resp = client.post("/auth/signup", json={
            "first_name": "Test",
            "last_name": "User",
            "email": "debugtest001@example.com",
            "password": "password123"
        })
        print(f"Status: {resp.status_code}")
        print(f"Body: {resp.text}")


if __name__ == "__main__":
    test_sync()
