"""Quick test script to verify the signup endpoint works."""
import asyncio
import httpx


async def test_signup():
    async with httpx.AsyncClient(base_url="http://127.0.0.1:8000", timeout=30) as client:
        # Test signup
        resp = await client.post("/auth/signup", json={
            "first_name": "Test",
            "last_name": "User",
            "email": "testflow099@example.com",
            "password": "password123"
        })
        print(f"Signup status: {resp.status_code}")
        print(f"Signup body: {resp.text}")
        return resp.status_code, resp.json()


if __name__ == "__main__":
    asyncio.run(test_signup())
