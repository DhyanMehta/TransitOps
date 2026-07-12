# TransitOps

TransitOps is a centralized transport operations platform designed for a logistics/fleet organization, digitizing vehicle, driver, dispatch, maintenance, and expense management.

## Tech Stack

- **Frontend:** React (Vite, TailwindCSS)
- **Backend:** FastAPI (Python)
- **Database:** PostgreSQL (with `asyncpg` for asynchronous database connections)
- **Auth:** JWT-based sessions with bcrypt password hashing

## Getting Started

### Backend Setup
1. Navigate to the `backend/` directory.
2. Install dependencies using your preferred package manager (e.g. `pip install -r requirements.txt`).
3. Set up a standard PostgreSQL database locally or via Docker.
4. Copy `.env.example` to `.env` and configure your `DATABASE_URL` (format: `postgresql+asyncpg://user:password@host:port/dbname`).
5. Initialize the database using the provided SQL schema in `transitops_schema.sql`.
6. Start the server using `uvicorn app.main:app --reload`.

### Frontend Setup
1. Navigate to the `frontend/` directory.
2. Install dependencies with `npm install`.
3. Start the development server with `npm run dev`.

## Database Schema

The database schema encompasses core domains such as Vehicles, Drivers, Trips, Maintenance, and Fuel Logs.

![Database Schema](./Database_tables_image.jpeg)

*Note: For exact constraints and triggers, always refer to the source `transitops_schema.sql`.*

## Roles & Access Control

TransitOps utilizes a strictly defined Role-Based Access Control (RBAC) model. There are exactly 4 operational roles:

* **Fleet Manager**: Full management of the fleet and maintenance records. Can view dashboards, driver statistics, trip history, fuel expenses, and analytics.
* **Dispatcher**: Creates and manages trips and the dispatch dashboard. Can view the fleet and driver availability.
* **Safety Officer**: Manages driver profiles and compliance. Can view the overall dashboard and trip status.
* **Financial Analyst**: Full management of fuel and expense logs. Can view the analytics and revenue reporting.

*Drivers are treated as master data records managed by the Fleet Manager or Safety Officer. They are not login accounts.*
