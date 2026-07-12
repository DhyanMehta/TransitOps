"""
Dev data seed script — seeds vehicles, drivers, trips, maintenance,
fuel_logs, and expenses with realistic, edge-case-covering data.

Does NOT touch users, roles, role_permissions, or settings.
Safe to rerun: truncates only the tables it seeds (in FK order), then reinserts.

Run with:  python -m app.db.seed_dev_data
           (from backend/ directory, with venv activated)
"""
from __future__ import annotations

import asyncio
import os
import sys
from datetime import date, datetime, timedelta
from decimal import Decimal

import asyncpg
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "")
if not DATABASE_URL:
    print("ERROR: DATABASE_URL not set in .env")
    sys.exit(1)

RAW_URL = DATABASE_URL.replace("postgresql+asyncpg://", "postgresql://")


async def seed_dev_data():
    """Seed realistic dev data covering all edge cases."""
    print(f"\n{'='*60}")
    print("  TransitOps — Dev Data Seed Script")
    print(f"{'='*60}\n")

    conn = await asyncpg.connect(RAW_URL, ssl="require")
    print("Connected to database.\n")

    try:
        # ── Truncate tables we own (FK order: children first) ──
        print("Step 1: Truncating data tables (not users/roles/settings)...")
        await conn.execute("""
            TRUNCATE expenses, fuel_logs, maintenance_logs, trips, drivers, vehicles
            RESTART IDENTITY CASCADE;
        """)
        print("  Done.\n")

        # ── Fetch a valid user ID for created_by on trips ──
        dispatcher_id = await conn.fetchval(
            "SELECT id FROM users WHERE role_id = 2 LIMIT 1"
        )
        if dispatcher_id is None:
            print("ERROR: No dispatcher user found. Run the auth seed first (python -m app.db.seed).")
            sys.exit(1)
        print(f"  Using dispatcher user_id={dispatcher_id} for trip.created_by\n")

        # ================================================================
        # VEHICLES (10 total)
        # ================================================================
        print("Step 2: Seeding vehicles...")
        vehicles = [
            # id=1: Available, Truck, North region, high capacity, will have completed trips
            ("MH-01-AB-1001", "Tata Prima 4928.S", "Truck", 25000, 15000, 2500000, 50, "North", "Available"),
            # id=2: Available, Van, South region, medium capacity, will have completed trips
            ("KA-02-CD-2002", "Mahindra Supro", "Van", 1000, 5000, 800000, 30, "South", "Available"),
            # id=3: Available, Mini, West region, LOW capacity (500kg) for capacity-exceeded test
            ("GJ-03-EF-3003", "Maruti Eeco Cargo", "Mini", 500, 8000, 350000, 20, "West", "Available"),
            # id=4: Available, Truck, North, HIGH capacity, zero trips (odometer = initial)
            ("DL-04-GH-4004", "Ashok Leyland 3520", "Truck", 35000, 0, 3200000, 55, "North", "Available"),
            # id=5: Available, Van, East, completed+cancelled trip mix
            ("WB-05-IJ-5005", "Force Traveller", "Van", 3000, 12000, 950000, 35, "East", "Available"),
            # id=6: On Trip (tied to a Dispatched trip below)
            ("RJ-06-KL-6006", "Volvo FH16", "Truck", 28000, 20000, 4500000, 65, "North", "On Trip"),
            # id=7: On Trip (tied to second Dispatched trip)
            ("TN-07-MN-7007", "BharatBenz 1617R", "Truck", 16000, 10000, 2800000, 45, "South", "On Trip"),
            # id=8: In Shop (tied to open maintenance record below)
            ("MH-08-OP-8008", "Tata 407 Gold", "Mini", 2500, 25000, 600000, 25, "West", "In Shop"),
            # id=9: Retired
            ("UP-09-QR-9009", "Eicher Pro 1110XP", "Truck", 10000, 50000, 1800000, 40, "North", "Retired"),
            # id=10: Available, Truck, South, will have completed trips across multiple months
            ("AP-10-ST-1010", "Tata Signa 4825.TK", "Truck", 25000, 30000, 3800000, 60, "South", "Available"),
        ]
        for v in vehicles:
            await conn.execute("""
                INSERT INTO vehicles (registration_number, name_model, type, max_load_capacity_kg,
                    initial_odometer_km, acquisition_cost, rate_per_km, region, status)
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
            """, *v)
        print(f"  Inserted {len(vehicles)} vehicles.\n")

        # ================================================================
        # DRIVERS (10 total)
        # ================================================================
        print("Step 3: Seeding drivers...")
        today = date.today()
        drivers = [
            # id=1: Available, HMV, valid license, will have completed trips
            ("Suresh Patil", "DL-HMV-1001", "HMV", today + timedelta(days=365), "9876543210", 95),
            # id=2: Available, LMV, valid license, completed+cancelled trip mix
            ("Ramesh Yadav", "DL-LMV-2002", "LMV", today + timedelta(days=180), "9876543211", 88),
            # id=3: Available, HMV, EXPIRED license (past date), status Available — dispatch precondition #4 test
            ("Kiran Desai", "DL-HMV-3003", "HMV", today - timedelta(days=30), "9876543212", 92),
            # id=4: Available, HMV, near-expiry license (3 days from now)
            ("Vijay Nair", "DL-HMV-4004", "HMV", today + timedelta(days=3), "9876543213", 90),
            # id=5: Available, LMV, valid, ZERO trips — tests 0% completion / no-divide-by-zero
            ("Manoj Tiwari", "DL-LMV-5005", "LMV", today + timedelta(days=500), "9876543214", 100),
            # id=6: On Trip (tied to Dispatched trip)
            ("Anil Verma", "DL-HMV-6006", "HMV", today + timedelta(days=200), "9876543215", 85),
            # id=7: On Trip (tied to second Dispatched trip)
            ("Deepak Kumar", "DL-HMV-7007", "HMV", today + timedelta(days=400), "9876543216", 78),
            # id=8: Suspended
            ("Rohit Sharma", "DL-LMV-8008", "LMV", today + timedelta(days=100), "9876543217", 60),
            # id=9: Off Duty
            ("Sanjay Gupta", "DL-HMV-9009", "HMV", today + timedelta(days=250), "9876543218", 82),
            # id=10: Available, will have completed trips across months
            ("Prakash Joshi", "DL-HMV-1010", "HMV", today + timedelta(days=600), "9876543219", 97),
        ]
        for d in drivers:
            await conn.execute("""
                INSERT INTO drivers (name, license_number, license_category, license_expiry_date,
                    contact_number, safety_score, status)
                VALUES ($1, $2, $3, $4, $5, $6, 'Available')
            """, *d)
        # Now set non-Available statuses directly
        await conn.execute("UPDATE drivers SET status = 'On Trip' WHERE id IN (6, 7)")
        await conn.execute("UPDATE drivers SET status = 'Suspended' WHERE id = 8")
        await conn.execute("UPDATE drivers SET status = 'Off Duty' WHERE id = 9")
        print(f"  Inserted {len(drivers)} drivers.\n")

        # ================================================================
        # TRIPS (15 total) — using real cascade logic
        # ================================================================
        print("Step 4: Seeding trips...")

        # We need completed trips spread across 3 months:
        # May 2026, June 2026, July 2026
        month1 = datetime(2026, 5, 15, 10, 0, 0)  # May
        month2 = datetime(2026, 6, 10, 14, 0, 0)  # June
        month3 = datetime(2026, 7, 5, 9, 0, 0)    # July (current month)

        # --- COMPLETED TRIPS (7) ---
        # Each completed trip fully replicates the cascade:
        # - trip row with all fields populated
        # - revenue = rate_per_km * (final_odometer - start_odometer)
        # - fuel_log row inserted (from the cascade)
        # - vehicle + driver set back to Available after completion

        completed_trips = [
            # (trip_code, source, dest, vehicle_id, driver_id, cargo_kg,
            #  start_odo, final_odo, fuel_liters, fuel_cost,
            #  dispatched_at, completed_at, rate_per_km)
            
            # TR001: Vehicle 1 (rate=50), May, 500km trip
            ("TR001", "Mumbai", "Ahmedabad", 1, 1, 15000,
             15000, 15500, 120, 11400,
             month1 - timedelta(hours=2), month1, 50),
            
            # TR002: Vehicle 2 (rate=30), May, 200km trip
            ("TR002", "Bangalore", "Mysore", 2, 2, 800,
             5000, 5200, 40, 3800,
             month1 + timedelta(days=5) - timedelta(hours=4), month1 + timedelta(days=5), 30),
            
            # TR003: Vehicle 1 (rate=50), June, 800km trip
            ("TR003", "Ahmedabad", "Delhi", 1, 1, 20000,
             15500, 16300, 200, 19000,
             month2 - timedelta(hours=6), month2, 50),
            
            # TR004: Vehicle 10 (rate=60), June, 600km trip
            ("TR004", "Hyderabad", "Chennai", 10, 10, 22000,
             30000, 30600, 150, 14250,
             month2 + timedelta(days=3) - timedelta(hours=3), month2 + timedelta(days=3), 60),
            
            # TR005: Vehicle 5 (rate=35), June, 350km trip
            ("TR005", "Kolkata", "Patna", 5, 2, 2500,
             12000, 12350, 70, 6650,
             month2 + timedelta(days=10) - timedelta(hours=5), month2 + timedelta(days=10), 35),
            
            # TR006: Vehicle 10 (rate=60), July, 450km trip
            ("TR006", "Chennai", "Coimbatore", 10, 10, 18000,
             30600, 31050, 110, 10450,
             month3 - timedelta(hours=3), month3, 60),
            
            # TR007: Vehicle 2 (rate=30), July, 150km trip
            ("TR007", "Mysore", "Ooty", 2, 1, 600,
             5200, 5350, 30, 2850,
             month3 + timedelta(days=2) - timedelta(hours=2), month3 + timedelta(days=2), 30),
        ]

        for ct in completed_trips:
            (code, src, dst, vid, did, cargo,
             s_odo, f_odo, fuel_l, fuel_c,
             disp_at, comp_at, rate) = ct
            
            distance = f_odo - s_odo
            revenue = Decimal(str(rate)) * Decimal(str(distance))
            
            trip_id = await conn.fetchval("""
                INSERT INTO trips (trip_code, source, destination, vehicle_id, driver_id,
                    cargo_weight_kg, start_odometer_km, final_odometer_km,
                    fuel_consumed_liters, revenue, status,
                    dispatched_at, completed_at, created_by)
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, 'Completed', $11, $12, $13)
                RETURNING id
            """, code, src, dst, vid, did, cargo,
                s_odo, f_odo, fuel_l, revenue,
                disp_at, comp_at, dispatcher_id)
            
            # Insert cascade fuel_log row (CONTEXT.md §7.2 step 4)
            await conn.execute("""
                INSERT INTO fuel_logs (vehicle_id, trip_id, liters, cost, log_date)
                VALUES ($1, $2, $3, $4, $5)
            """, vid, trip_id, fuel_l, fuel_c, comp_at.date())
        
        print(f"  Inserted {len(completed_trips)} Completed trips (with cascade fuel_logs).")

        # --- DISPATCHED TRIPS (2) — tied to On Trip vehicles/drivers ---
        dispatched_trips = [
            # TR008: Vehicle 6 (On Trip), Driver 6 (On Trip)
            ("TR008", "Delhi", "Jaipur", 6, 6, 25000, 20000,
             datetime(2026, 7, 11, 8, 0, 0)),
            # TR009: Vehicle 7 (On Trip), Driver 7 (On Trip)
            ("TR009", "Chennai", "Madurai", 7, 7, 14000, 10000,
             datetime(2026, 7, 11, 10, 0, 0)),
        ]
        for dt in dispatched_trips:
            code, src, dst, vid, did, cargo, s_odo, disp_at = dt
            await conn.execute("""
                INSERT INTO trips (trip_code, source, destination, vehicle_id, driver_id,
                    cargo_weight_kg, start_odometer_km, status, dispatched_at, created_by)
                VALUES ($1, $2, $3, $4, $5, $6, $7, 'Dispatched', $8, $9)
            """, code, src, dst, vid, did, cargo, s_odo, disp_at, dispatcher_id)
        print(f"  Inserted {len(dispatched_trips)} Dispatched trips.")

        # --- DRAFT TRIPS (4) ---
        draft_trips = [
            # TR010: Normal draft with vehicle and driver assigned
            ("TR010", "Mumbai", "Pune", 1, 1, 10000),
            # TR011: Draft with vehicle but no driver
            ("TR011", "Ahmedabad", "Surat", 3, None, 400),
            # TR012: Draft with NO vehicle and NO driver (mockup TR006 state)
            ("TR012", "Delhi", "Agra", None, None, 5000),
            # TR013: Draft with vehicle and driver
            ("TR013", "Bangalore", "Hubli", 4, 4, 30000),
        ]
        for dt in draft_trips:
            code, src, dst, vid, did, cargo = dt
            await conn.execute("""
                INSERT INTO trips (trip_code, source, destination, vehicle_id, driver_id,
                    cargo_weight_kg, status, created_by)
                VALUES ($1, $2, $3, $4, $5, $6, 'Draft', $7)
            """, code, src, dst, vid, did, cargo, dispatcher_id)
        print(f"  Inserted {len(draft_trips)} Draft trips.")

        # --- CANCELLED TRIPS (2) ---
        cancelled_trips = [
            # TR014: Cancelled from Draft (no vehicle/driver status change needed)
            ("TR014", "Pune", "Nashik", 5, 2, 1500, None, None,
             datetime(2026, 6, 20, 12, 0, 0)),
            # TR015: Cancelled from Dispatched (was dispatched, then cancelled)
            ("TR015", "Jaipur", "Udaipur", 5, 2, 2000,
             12350,  # start_odo from previous completed trip on vehicle 5
             datetime(2026, 7, 1, 8, 0, 0),
             datetime(2026, 7, 1, 14, 0, 0)),
        ]
        # TR014: cancelled from draft
        await conn.execute("""
            INSERT INTO trips (trip_code, source, destination, vehicle_id, driver_id,
                cargo_weight_kg, status, cancelled_at, created_by)
            VALUES ($1, $2, $3, $4, $5, $6, 'Cancelled', $7, $8)
        """, "TR014", "Pune", "Nashik", 5, 2, 1500,
            datetime(2026, 6, 20, 12, 0, 0), dispatcher_id)
        
        # TR015: cancelled from dispatched (had start_odometer, dispatched_at)
        await conn.execute("""
            INSERT INTO trips (trip_code, source, destination, vehicle_id, driver_id,
                cargo_weight_kg, start_odometer_km, status,
                dispatched_at, cancelled_at, created_by)
            VALUES ($1, $2, $3, $4, $5, $6, $7, 'Cancelled', $8, $9, $10)
        """, "TR015", "Jaipur", "Udaipur", 5, 2, 2000,
            12350, datetime(2026, 7, 1, 8, 0, 0),
            datetime(2026, 7, 1, 14, 0, 0), dispatcher_id)
        
        print(f"  Inserted 2 Cancelled trips.")
        print(f"  Total trips: 15\n")

        # ================================================================
        # MAINTENANCE LOGS (5)
        # ================================================================
        print("Step 5: Seeding maintenance logs...")
        maintenance_logs = [
            # id=1: In Shop — tied to vehicle 8 (In Shop), testable close in UI
            (8, "Engine Overhaul", "Major engine rebuild required", 75000, "In Shop",
             date(2026, 7, 10), None),
            # id=2: Completed — vehicle 1, high cost
            (1, "Transmission Repair", "Gearbox replaced", 120000, "Completed",
             date(2026, 5, 20), datetime(2026, 5, 25, 14, 0, 0)),
            # id=3: Completed — vehicle 2, medium cost
            (2, "Brake Pad Replacement", "All four brake pads", 8500, "Completed",
             date(2026, 6, 5), datetime(2026, 6, 7, 10, 0, 0)),
            # id=4: Completed — vehicle 5, low cost
            (5, "Oil Change", "Routine oil change + filter", 3500, "Completed",
             date(2026, 6, 15), datetime(2026, 6, 15, 16, 0, 0)),
            # id=5: Completed — vehicle 10, high cost for costliest spread
            (10, "Tyre Replacement", "All 6 tyres replaced", 180000, "Completed",
             date(2026, 7, 1), datetime(2026, 7, 3, 11, 0, 0)),
        ]
        for ml in maintenance_logs:
            vid, stype, desc, cost, status, sdate, closed = ml
            await conn.execute("""
                INSERT INTO maintenance_logs (vehicle_id, service_type, description, cost,
                    status, service_date, closed_at)
                VALUES ($1, $2, $3, $4, $5, $6, $7)
            """, vid, stype, desc, cost, status, sdate, closed)
        print(f"  Inserted {len(maintenance_logs)} maintenance logs.\n")

        # ================================================================
        # FUEL LOGS — standalone manual entries (3 extra, beyond cascade ones)
        # ================================================================
        print("Step 6: Seeding standalone fuel logs...")
        standalone_fuel = [
            # Manual fills not tied to any trip
            (1, None, 50, 4750, date(2026, 5, 10)),
            (4, None, 80, 7600, date(2026, 6, 1)),
            (5, None, 30, 2850, date(2026, 7, 8)),
        ]
        for fl in standalone_fuel:
            await conn.execute("""
                INSERT INTO fuel_logs (vehicle_id, trip_id, liters, cost, log_date)
                VALUES ($1, $2, $3, $4, $5)
            """, *fl)
        print(f"  Inserted {len(standalone_fuel)} standalone fuel logs.")
        cascade_fuel_count = await conn.fetchval("SELECT COUNT(*) FROM fuel_logs WHERE trip_id IS NOT NULL")
        print(f"  Cascade fuel logs (from completed trips): {cascade_fuel_count}")
        total_fuel = await conn.fetchval("SELECT COUNT(*) FROM fuel_logs")
        print(f"  Total fuel logs: {total_fuel}\n")

        # ================================================================
        # EXPENSES (8)
        # ================================================================
        print("Step 7: Seeding expenses...")
        # We need trip IDs for some. Trip IDs are sequential 1-15.
        expenses = [
            # Tolls tied to completed trips
            (1, 1, "Toll", 450, date(2026, 5, 15), "Mumbai-Ahmedabad expressway toll"),
            (3, 1, "Toll", 1200, date(2026, 6, 10), "Ahmedabad-Delhi highway toll"),
            (4, 10, "Toll", 800, date(2026, 6, 13), "Hyderabad-Chennai toll plaza"),
            # Tolls tied to dispatched trips
            (8, 6, "Toll", 350, date(2026, 7, 11), "Delhi-Jaipur toll"),
            # Standalone expenses (no trip)
            (None, 1, "Other", 5000, date(2026, 6, 20), "Roadside assistance call"),
            (None, 5, "Other", 2500, date(2026, 7, 5), "Tarpaulin replacement"),
            (None, 2, "Toll", 300, date(2026, 7, 7), "Local toll charges"),
            (None, 10, "Other", 15000, date(2026, 7, 8), "GPS tracker installation"),
        ]
        for e in expenses:
            tid, vid, etype, amt, edate, desc = e
            await conn.execute("""
                INSERT INTO expenses (trip_id, vehicle_id, type, amount, expense_date, description)
                VALUES ($1, $2, $3, $4, $5, $6)
            """, tid, vid, etype, amt, edate, desc)
        print(f"  Inserted {len(expenses)} expenses.\n")

        # ================================================================
        # VERIFICATION QUERIES (Part 1 Definition of Done)
        # ================================================================
        print(f"\n{'='*60}")
        print("  VERIFICATION — Part 1 Definition of Done")
        print(f"{'='*60}\n")

        # 1. SELECT count(*) per seeded table
        for table in ["vehicles", "drivers", "trips", "maintenance_logs", "fuel_logs", "expenses"]:
            count = await conn.fetchval(f"SELECT COUNT(*) FROM {table}")
            print(f"  {table}: {count} rows")

        # 2. Raw row for expired-license driver (id=3)
        print(f"\n  --- Expired-license driver (id=3) ---")
        row = await conn.fetchrow("SELECT id, name, license_number, license_expiry_date, status FROM drivers WHERE id = 3")
        print(f"  id={row['id']}, name={row['name']}, license={row['license_number']}, "
              f"expiry={row['license_expiry_date']}, status={row['status']}")

        # 3. Raw row for zero-trips driver (id=5)
        print(f"\n  --- Zero-trips driver (id=5) ---")
        row = await conn.fetchrow("SELECT id, name, license_number, license_expiry_date, status FROM drivers WHERE id = 5")
        trip_count = await conn.fetchval("SELECT COUNT(*) FROM trips WHERE driver_id = 5")
        print(f"  id={row['id']}, name={row['name']}, license={row['license_number']}, "
              f"expiry={row['license_expiry_date']}, status={row['status']}, trip_count={trip_count}")

        # 4. Raw row for Draft trip with null vehicle_id/driver_id (TR012)
        print(f"\n  --- Draft trip with null vehicle_id/driver_id (TR012) ---")
        row = await conn.fetchrow(
            "SELECT id, trip_code, vehicle_id, driver_id, status FROM trips WHERE trip_code = 'TR012'"
        )
        print(f"  id={row['id']}, trip_code={row['trip_code']}, vehicle_id={row['vehicle_id']}, "
              f"driver_id={row['driver_id']}, status={row['status']}")

        # 5. Completed trips without fuel_logs → must return zero rows
        print(f"\n  --- Completed trips missing fuel_logs (should be 0) ---")
        missing = await conn.fetch("""
            SELECT t.id FROM trips t
            LEFT JOIN fuel_logs f ON f.trip_id = t.id
            WHERE t.status = 'Completed' AND f.id IS NULL
        """)
        print(f"  Rows returned: {len(missing)}")
        if missing:
            print(f"  FAIL: Trip IDs missing fuel_logs: {[r['id'] for r in missing]}")
        else:
            print(f"  PASS: All completed trips have corresponding fuel_log rows.")

        # 6. Cancelled trips — confirm revenue is null
        print(f"\n  --- Cancelled trips revenue check ---")
        cancelled = await conn.fetch(
            "SELECT id, trip_code, revenue, status FROM trips WHERE status = 'Cancelled'"
        )
        for r in cancelled:
            print(f"  id={r['id']}, trip_code={r['trip_code']}, revenue={r['revenue']}, status={r['status']}")

        # 7. Monthly revenue breakdown (verify multi-month spread)
        print(f"\n  --- Monthly revenue breakdown ---")
        monthly = await conn.fetch("""
            SELECT TO_CHAR(completed_at, 'YYYY-MM') AS month, SUM(revenue) AS total
            FROM trips WHERE status = 'Completed' AND completed_at IS NOT NULL
            GROUP BY month ORDER BY month
        """)
        for r in monthly:
            print(f"  {r['month']}: {r['total']}")

        print(f"\n{'='*60}")
        print("  Dev data seed complete!")
        print(f"{'='*60}\n")

    finally:
        await conn.close()


if __name__ == "__main__":
    asyncio.run(seed_dev_data())
