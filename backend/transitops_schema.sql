-- ============================================================
-- TransitOps: Smart Transport Operations Platform
-- Database Schema (PostgreSQL)
-- ============================================================

-- ============================================================
-- 1. SETTINGS & RBAC
-- ============================================================

CREATE TABLE roles (
    id              SERIAL PRIMARY KEY,
    name            VARCHAR(50) UNIQUE NOT NULL
    -- Fleet Manager, Dispatcher, Safety Officer, Financial Analyst
);

CREATE TABLE users (
    id                      SERIAL PRIMARY KEY,
    name                    VARCHAR(100) NOT NULL,
    email                   VARCHAR(150) UNIQUE NOT NULL,
    password_hash           VARCHAR(255) NOT NULL,
    role_id                 INTEGER NOT NULL REFERENCES roles(id),
    status                  VARCHAR(20) NOT NULL DEFAULT 'Active'
                                CHECK (status IN ('Active', 'Inactive')),
    failed_login_attempts   INTEGER NOT NULL DEFAULT 0,
    locked_until            TIMESTAMP NULL,
    remember_token          VARCHAR(255) NULL,
    created_at              TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at              TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE role_permissions (
    id              SERIAL PRIMARY KEY,
    role_id         INTEGER NOT NULL REFERENCES roles(id) ON DELETE CASCADE,
    module          VARCHAR(50) NOT NULL
                        CHECK (module IN (
                            'Dashboard','Fleet','Drivers','Trips',
                            'Maintenance','FuelExpenses','Analytics','Settings'
                        )),
    access_level    VARCHAR(10) NOT NULL DEFAULT 'None'
                        CHECK (access_level IN ('None','View','Edit')),
    UNIQUE (role_id, module)
);

CREATE TABLE settings (
    id              SERIAL PRIMARY KEY,
    depot_name      VARCHAR(150) NOT NULL DEFAULT 'Main Depot',
    currency        VARCHAR(10)  NOT NULL DEFAULT 'INR',
    distance_unit   VARCHAR(10)  NOT NULL DEFAULT 'km'
                        CHECK (distance_unit IN ('km','mi')),
    updated_at      TIMESTAMP NOT NULL DEFAULT NOW()
    -- Single-row config table; app enforces only one row exists.
);

-- ============================================================
-- 2. FLEET (VEHICLES)
-- ============================================================

CREATE TABLE vehicles (
    id                      SERIAL PRIMARY KEY,
    registration_number     VARCHAR(30) UNIQUE NOT NULL,
    name_model              VARCHAR(100) NOT NULL,
    type                    VARCHAR(50) NOT NULL,      -- Van, Truck, Mini, etc.
    max_load_capacity_kg    NUMERIC(10,2) NOT NULL,
    initial_odometer_km     NUMERIC(12,2) NOT NULL DEFAULT 0,
        -- baseline reading at registration (0 for new, actual reading for used vehicles)
        -- current odometer = MAX(trips.final_odometer_km) for this vehicle, else this baseline
        -- NOT updated directly; always derived via query, so there's one source of truth (trips)
    acquisition_cost        NUMERIC(12,2) NOT NULL,
        -- entered manually by Fleet Manager at registration (purchase invoice value)
        -- not derivable from any other table -- it's a one-time real-world figure
    rate_per_km             NUMERIC(10,2) NOT NULL DEFAULT 0,
        -- used to auto-compute trip revenue: revenue = rate_per_km * planned_distance
    region                  VARCHAR(100),
    status                  VARCHAR(20) NOT NULL DEFAULT 'Available'
                                CHECK (status IN ('Available','On Trip','In Shop','Retired')),
    created_at              TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at              TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_vehicles_status ON vehicles(status);
CREATE INDEX idx_vehicles_region ON vehicles(region);

-- ============================================================
-- 3. DRIVERS
-- ============================================================

CREATE TABLE drivers (
    id                  SERIAL PRIMARY KEY,
    name                VARCHAR(100) NOT NULL,
    license_number      VARCHAR(50) UNIQUE NOT NULL,
    license_category    VARCHAR(20) NOT NULL,      -- LMV, HMV, etc.
    license_expiry_date DATE NOT NULL,
    contact_number      VARCHAR(20) NOT NULL,
    safety_score        NUMERIC(5,2) NOT NULL DEFAULT 100,
    status              VARCHAR(20) NOT NULL DEFAULT 'Available'
                            CHECK (status IN ('Available','On Trip','Off Duty','Suspended')),
    created_at          TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_drivers_status ON drivers(status);

-- ============================================================
-- 4. TRIPS
-- ============================================================

CREATE TABLE trips (
    id                  SERIAL PRIMARY KEY,
    trip_code           VARCHAR(20) UNIQUE NOT NULL,   -- TR001, TR002...
    source               VARCHAR(150) NOT NULL,
    destination          VARCHAR(150) NOT NULL,
    vehicle_id           INTEGER REFERENCES vehicles(id),
    driver_id            INTEGER REFERENCES drivers(id),
    cargo_weight_kg       NUMERIC(10,2) NOT NULL,
    start_odometer_km     NUMERIC(12,2),          -- auto-filled at dispatch from vehicle's current computed odometer
    final_odometer_km     NUMERIC(12,2),          -- entered by Dispatcher on completion
    distance_km           NUMERIC(10,2) GENERATED ALWAYS AS (final_odometer_km - start_odometer_km) STORED,
        -- auto-derived once final_odometer_km is entered; NULL until trip is completed
    fuel_consumed_liters  NUMERIC(10,2),          -- entered on completion; also inserted into fuel_logs
    revenue               NUMERIC(12,2),
        -- auto-computed at COMPLETION (not dispatch, since distance is unknown until then):
        -- vehicles.rate_per_km * distance_km
        -- snapshotted at that moment so a later rate_per_km change doesn't alter past trips
    status                VARCHAR(20) NOT NULL DEFAULT 'Draft'
                              CHECK (status IN ('Draft','Dispatched','Completed','Cancelled')),
    dispatched_at         TIMESTAMP,
    completed_at          TIMESTAMP,
    cancelled_at          TIMESTAMP,
    created_by            INTEGER REFERENCES users(id),
    created_at            TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at            TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_trips_status ON trips(status);
CREATE INDEX idx_trips_vehicle ON trips(vehicle_id);
CREATE INDEX idx_trips_driver ON trips(driver_id);

-- ============================================================
-- 5. MAINTENANCE
-- ============================================================

CREATE TABLE maintenance_logs (
    id              SERIAL PRIMARY KEY,
    vehicle_id      INTEGER NOT NULL REFERENCES vehicles(id),
    service_type    VARCHAR(100) NOT NULL,     -- Oil Change, Engine Repair, Tyre Replace...
    description     TEXT,
    cost            NUMERIC(12,2) NOT NULL DEFAULT 0,
    status          VARCHAR(20) NOT NULL DEFAULT 'In Shop'
                        CHECK (status IN ('In Shop','Completed')),
    service_date    DATE NOT NULL DEFAULT CURRENT_DATE,
    closed_at       TIMESTAMP,
    created_at      TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_maintenance_vehicle ON maintenance_logs(vehicle_id);
CREATE INDEX idx_maintenance_status ON maintenance_logs(status);

-- ============================================================
-- 6. FUEL LOGS
-- ============================================================

CREATE TABLE fuel_logs (
    id              SERIAL PRIMARY KEY,
    vehicle_id      INTEGER NOT NULL REFERENCES vehicles(id),
    trip_id         INTEGER REFERENCES trips(id),   -- nullable: fuel can be logged outside a trip
    liters          NUMERIC(10,2) NOT NULL,
    cost            NUMERIC(12,2) NOT NULL,
    log_date        DATE NOT NULL DEFAULT CURRENT_DATE,
    created_at      TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_fuel_vehicle ON fuel_logs(vehicle_id);
CREATE INDEX idx_fuel_trip ON fuel_logs(trip_id);

-- ============================================================
-- 7. EXPENSES (Toll / Other — non-fuel, non-maintenance costs)
-- ============================================================

CREATE TABLE expenses (
    id              SERIAL PRIMARY KEY,
    trip_id         INTEGER REFERENCES trips(id),
    vehicle_id      INTEGER NOT NULL REFERENCES vehicles(id),
    type            VARCHAR(20) NOT NULL CHECK (type IN ('Toll','Other')),
    amount          NUMERIC(12,2) NOT NULL,
    expense_date    DATE NOT NULL DEFAULT CURRENT_DATE,
    description     VARCHAR(255),
    created_at      TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_expenses_vehicle ON expenses(vehicle_id);
CREATE INDEX idx_expenses_trip ON expenses(trip_id);

-- ============================================================
-- SEED DATA: Roles & default permissions (from Screen 8 grid)
-- ============================================================

INSERT INTO roles (name) VALUES
    ('Fleet Manager'),
    ('Dispatcher'),
    ('Safety Officer'),
    ('Financial Analyst');

-- Fleet Manager: Fleet + Maintenance = Edit, rest = View
INSERT INTO role_permissions (role_id, module, access_level) VALUES
    (1,'Dashboard','View'),(1,'Fleet','Edit'),(1,'Drivers','Edit'),
    (1,'Trips','View'),(1,'Maintenance','Edit'),(1,'FuelExpenses','View'),
    (1,'Analytics','View'),(1,'Settings','None');

-- Dispatcher: Dashboard + Trips = Edit
INSERT INTO role_permissions (role_id, module, access_level) VALUES
    (2,'Dashboard','Edit'),(2,'Fleet','None'),(2,'Drivers','View'),
    (2,'Trips','Edit'),(2,'Maintenance','None'),(2,'FuelExpenses','None'),
    (2,'Analytics','None'),(2,'Settings','None');

-- Safety Officer: Drivers + Compliance = Edit
INSERT INTO role_permissions (role_id, module, access_level) VALUES
    (3,'Dashboard','View'),(3,'Fleet','None'),(3,'Drivers','Edit'),
    (3,'Trips','None'),(3,'Maintenance','None'),(3,'FuelExpenses','None'),
    (3,'Analytics','None'),(3,'Settings','None');

-- Financial Analyst: Fuel/Expenses + Analytics = Edit/View
INSERT INTO role_permissions (role_id, module, access_level) VALUES
    (4,'Dashboard','None'),(4,'Fleet','None'),(4,'Drivers','None'),
    (4,'Trips','None'),(4,'Maintenance','None'),(4,'FuelExpenses','Edit'),
    (4,'Analytics','View'),(4,'Settings','None');

INSERT INTO settings (depot_name, currency, distance_unit)
    VALUES ('Gandhinagar Depot & DV', 'INR', 'km');