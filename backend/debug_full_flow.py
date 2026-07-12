"""Full end-to-end flow test via FastAPI TestClient (no HTTP needed)."""
import re
import sys
from fastapi.testclient import TestClient
from app.main import app

EMAIL = "e2e_flowtest_001@example.com"
PASSWORD = "password123"

client = TestClient(app, raise_server_exceptions=True)

print("\n=== STEP 1: SIGNUP ===")
r = client.post("/auth/signup", json={
    "first_name": "John",
    "last_name": "Doe",
    "email": EMAIL,
    "password": PASSWORD,
})
print(f"Status: {r.status_code}  Body: {r.text}")
assert r.status_code == 200, f"Signup failed: {r.text}"

# Grab OTP from stdout capture — look in combined output
# The OTP is also printed to stdout by _queue_otp_email with [DEV] prefix.
# Since we can't capture that here easily, use DB directly.
from app.db.session import get_session_factory
from app.repositories.user import get_user_by_email
import asyncio

async def get_otp():
    factory = get_session_factory()
    async with factory() as session:
        user = await get_user_by_email(session, EMAIL)
        return user.otp_code if user else None

otp = asyncio.run(get_otp())
print(f"\nOTP from DB: {otp}")

print("\n=== STEP 2: VERIFY OTP ===")
r = client.post("/auth/verify-otp", json={"email": EMAIL, "otp": otp})
print(f"Status: {r.status_code}  Body: {r.text}")
assert r.status_code == 200, f"Verify OTP failed: {r.text}"
data = r.json()
token = data["access_token"]
user = data["user"]
print(f"Token: {token[:30]}...")
print(f"User: {user}")
assert user["is_verified"] == True
assert user["first_name"] == "John"
assert user["last_name"] == "Doe"
assert user["email"] == EMAIL

print("\n=== STEP 3: GET /auth/me ===")
r = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
print(f"Status: {r.status_code}  Body: {r.text}")
assert r.status_code == 200

print("\n=== STEP 4: LOGIN ===")
r = client.post("/auth/login", json={"email": EMAIL, "password": PASSWORD})
print(f"Status: {r.status_code}  Body: {r.text}")
assert r.status_code == 200
login_data = r.json()
assert "access_token" in login_data
assert login_data["user"]["email"] == EMAIL

print("\n=== STEP 5: LOGIN WITH WRONG PASSWORD ===")
r = client.post("/auth/login", json={"email": EMAIL, "password": "wrongpass"})
print(f"Status: {r.status_code}  Body: {r.text}")
assert r.status_code == 401

print("\n=== STEP 6: RESEND OTP (already verified, should fail) ===")
r = client.post("/auth/resend-otp", json={"email": EMAIL})
print(f"Status: {r.status_code}  Body: {r.text}")
assert r.status_code == 400

print("\n\n✅ ALL TESTS PASSED")
