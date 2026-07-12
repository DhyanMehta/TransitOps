"""Direct test of signup service."""
import asyncio
import traceback
from app.db.session import get_session_factory
from app.schemas.auth import SignupRequest
from app.services.auth_service import signup
from fastapi import BackgroundTasks


async def test_signup_direct():
    session_factory = get_session_factory()
    async with session_factory() as session:
        try:
            payload = SignupRequest(
                first_name="Test",
                last_name="User",
                email="testflow099@example.com",
                password="password123"
            )
            bg = BackgroundTasks()
            result = await signup(session, payload, bg)
            print("SUCCESS:", result)
        except Exception as e:
            print("ERROR:", type(e).__name__, str(e))
            traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(test_signup_direct())
