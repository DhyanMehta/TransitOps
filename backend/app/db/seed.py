"""
Seed script — Step 1 from the build prompt.

1. Drops all existing tables in the public schema.
2. Recreates the schema by executing transitops_schema.sql exactly as written.
3. Inserts one test user per role (credentials logged to console).

Run with:  python -m app.db.seed
"""
from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path

import asyncpg
from passlib.context import CryptContext

# ─── Config ──────────────────────────────────────────────

# Load .env manually (we don't need the full FastAPI app for seeding)
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "")
if not DATABASE_URL:
    print("ERROR: DATABASE_URL not set in .env")
    sys.exit(1)

# Convert SQLAlchemy URL to raw asyncpg URL if needed
RAW_URL = DATABASE_URL.replace("postgresql+asyncpg://", "postgresql://")

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Path to schema SQL file
SCHEMA_FILE = Path(__file__).resolve().parent.parent.parent / "transitops_schema.sql"

# ─── Test Users ──────────────────────────────────────────

TEST_USERS = [
    {
        "name": "Rajesh Kumar",
        "email": "fleet@transitops.dev",
        "password": "fleet123",
        "role_id": 1,  # Fleet Manager
    },
    {
        "name": "Priya Sharma",
        "email": "dispatch@transitops.dev",
        "password": "dispatch123",
        "role_id": 2,  # Dispatcher
    },
    {
        "name": "Amit Patel",
        "email": "safety@transitops.dev",
        "password": "safety123",
        "role_id": 3,  # Safety Officer
    },
    {
        "name": "Neha Gupta",
        "email": "finance@transitops.dev",
        "password": "finance123",
        "role_id": 4,  # Financial Analyst
    },
]


async def seed():
    """Run the full seed process."""
    print(f"\n{'='*60}")
    print("  TransitOps — Database Seed Script")
    print(f"{'='*60}\n")

    # Connect
    print(f"Connecting to database...")
    conn = await asyncpg.connect(RAW_URL, ssl="require")
    print("Connected!\n")

    try:
        # Step 1: Drop all tables in public schema
        print("Step 1: Dropping all existing tables...")
        tables = await conn.fetch(
            """
            SELECT tablename FROM pg_tables
            WHERE schemaname = 'public'
            """
        )
        if tables:
            table_names = ", ".join(f'"{t["tablename"]}"' for t in tables)
            await conn.execute(f"DROP TABLE IF EXISTS {table_names} CASCADE")
            print(f"  Dropped: {table_names}")
        else:
            print("  No existing tables found.")

        # Step 2: Execute transitops_schema.sql
        print(f"\nStep 2: Executing transitops_schema.sql...")
        if not SCHEMA_FILE.exists():
            print(f"  ERROR: Schema file not found at {SCHEMA_FILE}")
            sys.exit(1)

        schema_sql = SCHEMA_FILE.read_text(encoding="utf-8")
        await conn.execute(schema_sql)
        print("  Schema created successfully!")

        # Verify seed data loaded
        role_count = await conn.fetchval("SELECT COUNT(*) FROM roles")
        perm_count = await conn.fetchval("SELECT COUNT(*) FROM role_permissions")
        settings_count = await conn.fetchval("SELECT COUNT(*) FROM settings")
        print(f"  Roles loaded: {role_count}")
        print(f"  Role permissions loaded: {perm_count}")
        print(f"  Settings row loaded: {settings_count}")

        # Step 3: Insert test users
        print(f"\nStep 3: Inserting test users...")
        for user in TEST_USERS:
            hashed = pwd_context.hash(user["password"])
            await conn.execute(
                """
                INSERT INTO users (name, email, password_hash, role_id, status)
                VALUES ($1, $2, $3, $4, 'Active')
                """,
                user["name"],
                user["email"],
                hashed,
                user["role_id"],
            )

        # Fetch role names for display
        roles = await conn.fetch("SELECT id, name FROM roles ORDER BY id")
        role_map = {r["id"]: r["name"] for r in roles}

        print(f"\n{'='*60}")
        print("  TEST USER CREDENTIALS")
        print(f"{'='*60}")
        for user in TEST_USERS:
            role_name = role_map.get(user["role_id"], "Unknown")
            print(f"  {role_name}:")
            print(f"    Email:    {user['email']}")
            print(f"    Password: {user['password']}")
            print()

        print(f"{'='*60}")
        print("  Seed complete! All 4 test users created.")
        print(f"{'='*60}\n")

    finally:
        await conn.close()


if __name__ == "__main__":
    asyncio.run(seed())
