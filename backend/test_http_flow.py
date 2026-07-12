"""Test the full flow with real HTTP requests."""
import httpx
import re
import sys

BASE_URL = "http://127.0.0.1:8001"
EMAIL = "realhttp_test@example.com"
PASSWORD = "password123"

print("=== TESTING FULL SIGNUP + OTP + LOGIN FLOW ===\n")

# Step 1: Signup
print("1. POST /auth/signup")
resp = httpx.post(f"{BASE_URL}/auth/signup", json={
    "first_name": "Real",
    "last_name": "HTTPTest",
    "email": EMAIL,
    "password": PASSWORD
}, timeout=30)
print(f"   Status: {resp.status_code}")
print(f"   Body: {resp.text}")
assert resp.status_code == 200, f"Signup failed: {resp.text}"
print("   ✓ Signup succeeded\n")

# Step 2: Get OTP from database (in production, user would get it from email)
print("2. Fetching OTP from database (simulating email)")
import asyncio
from app.db.session import get_session_factory
from app.repositories.user import get_user_by_email

async def get_otp():
    factory = get_session_factory()
    async with factory() as session:
        user = await get_user_by_email(session, EMAIL)
        return user.otp_code if user else None

otp = asyncio.run(get_otp())
print(f"   OTP: {otp}")
assert otp and len(otp) == 6, "OTP not found or invalid"
print("   ✓ OTP retrieved\n")

# Step 3: Verify OTP
print("3. POST /auth/verify-otp")
resp = httpx.post(f"{BASE_URL}/auth/verify-otp", json={
    "email": EMAIL,
    "otp": otp
}, timeout=30)
print(f"   Status: {resp.status_code}")
print(f"   Body: {resp.text}")
assert resp.status_code == 200, f"Verify OTP failed: {resp.text}"
data = resp.json()
token = data["access_token"]
user = data["user"]
print(f"   Token: {token[:40]}...")
print(f"   User verified: {user['is_verified']}")
print(f"   User name: {user['first_name']} {user['last_name']}")
assert user["is_verified"] == True
print("   ✓ OTP verified, got JWT token\n")

# Step 4: Get /auth/me with token
print("4. GET /auth/me (authenticated)")
resp = httpx.get(f"{BASE_URL}/auth/me", headers={
    "Authorization": f"Bearer {token}"
}, timeout=30)
print(f"   Status: {resp.status_code}")
print(f"   Body: {resp.text}")
assert resp.status_code == 200
me_data = resp.json()
assert me_data["email"] == EMAIL
print("   ✓ /auth/me works\n")

# Step 5: Login
print("5. POST /auth/login")
resp = httpx.post(f"{BASE_URL}/auth/login", json={
    "email": EMAIL,
    "password": PASSWORD
}, timeout=30)
print(f"   Status: {resp.status_code}")
print(f"   Body: {resp.text}")
assert resp.status_code == 200
login_data = resp.json()
assert "access_token" in login_data
print("   ✓ Login succeeded\n")

# Step 6: Login with wrong password
print("6. POST /auth/login (wrong password)")
resp = httpx.post(f"{BASE_URL}/auth/login", json={
    "email": EMAIL,
    "password": "wrongpassword"
}, timeout=30)
print(f"   Status: {resp.status_code}")
print(f"   Body: {resp.text}")
assert resp.status_code == 401
print("   ✓ Wrong password correctly rejected\n")

print("=" * 50)
print("✅ ALL BACKEND TESTS PASSED!")
print("=" * 50)
