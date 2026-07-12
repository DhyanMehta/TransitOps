export type AccessLevel = "None" | "View" | "Edit";

export type ModuleName =
  | "Dashboard"
  | "Fleet"
  | "Drivers"
  | "Trips"
  | "Maintenance"
  | "FuelExpenses"
  | "Analytics"
  | "Settings";

export type VehicleStatus = "Available" | "On Trip" | "In Shop" | "Retired";
export type DriverStatus = "Available" | "On Trip" | "Off Duty" | "Suspended";
export type TripStatus = "Draft" | "Dispatched" | "Completed" | "Cancelled";
export type MaintenanceStatus = "In Shop" | "Completed";
export type UserStatus = "Active" | "Inactive";

export interface Role {
  id: number;
  name: string;
}

export interface RolePermission {
  id: number;
  role_id: number;
  module: ModuleName;
  access_level: AccessLevel;
}

export interface SettingsRow {
  id: number;
  depot_name: string;
  currency: string;
  distance_unit: "km" | "mi";
  updated_at: string;
}

export interface Vehicle {
  id: number;
  registration_number: string;
  name_model: string;
  type: string;
  max_load_capacity_kg: number;
  initial_odometer_km: number;
  acquisition_cost: number;
  rate_per_km: number;
  region: string;
  status: VehicleStatus;
  created_at: string;
  updated_at: string;
}

export interface Driver {
  id: number;
  name: string;
  license_number: string;
  license_category: string;
  license_expiry_date: string;
  contact_number: string;
  safety_score: number;
  status: DriverStatus;
  created_at: string;
  updated_at: string;
}

export interface Trip {
  id: number;
  trip_code: string;
  source: string;
  destination: string;
  vehicle_id: number | null;
  driver_id: number | null;
  cargo_weight_kg: number;
  start_odometer_km: number | null;
  final_odometer_km: number | null;
  fuel_consumed_liters: number | null;
  revenue: number | null;
  status: TripStatus;
  dispatched_at: string | null;
  completed_at: string | null;
  cancelled_at: string | null;
  created_by: number | null;
  created_at: string;
  updated_at: string;
}

export interface MaintenanceLog {
  id: number;
  vehicle_id: number;
  service_type: string;
  description: string;
  cost: number;
  status: MaintenanceStatus;
  service_date: string;
  closed_at: string | null;
  created_at: string;
}

export interface FuelLog {
  id: number;
  vehicle_id: number;
  trip_id: number | null;
  liters: number;
  cost: number;
  log_date: string;
  created_at: string;
}

export interface Expense {
  id: number;
  trip_id: number | null;
  vehicle_id: number;
  type: "Toll" | "Other";
  amount: number;
  expense_date: string;
  description: string;
  created_at: string;
}

export interface AppUser {
  id: number;
  name: string;
  first_name: string;
  last_name: string;
  email: string;
  password_hash: string;
  role_id: number;
  role_name: string;
  status: UserStatus;
  failed_login_attempts: number;
  locked_until: string | null;
  remember_token: string | null;
  created_at: string;
  updated_at: string;
}

export const MODULES: { name: ModuleName; label: string; description: string }[] = [
  { name: "Dashboard", label: "Dashboard", description: "KPIs, filters, and live fleet health" },
  { name: "Fleet", label: "Fleet", description: "Vehicle registry and current odometer" },
  { name: "Drivers", label: "Drivers", description: "Driver profiles and completion stats" },
  { name: "Trips", label: "Trips", description: "Draft, dispatch, completion, and cancellations" },
  { name: "Maintenance", label: "Maintenance", description: "Shop intake and closure workflow" },
  { name: "FuelExpenses", label: "Fuel & Expenses", description: "Fuel logs, tolls, and other expenses" },
  { name: "Analytics", label: "Analytics", description: "Operational cost, ROI, and revenue reports" },
  { name: "Settings", label: "Settings", description: "Depot, currency, distance unit, and permissions" },
];

export const STATUS_STYLES: Record<string, string> = {
  Available: "bg-emerald-100 text-emerald-700 ring-1 ring-emerald-200",
  "On Trip": "bg-indigo-100 text-indigo-700 ring-1 ring-indigo-200",
  "In Shop": "bg-amber-100 text-amber-700 ring-1 ring-amber-200",
  Retired: "bg-slate-200 text-slate-700 ring-1 ring-slate-300",
  Draft: "bg-slate-100 text-slate-700 ring-1 ring-slate-200",
  Dispatched: "bg-blue-100 text-blue-700 ring-1 ring-blue-200",
  Completed: "bg-emerald-100 text-emerald-700 ring-1 ring-emerald-200",
  Cancelled: "bg-rose-100 text-rose-700 ring-1 ring-rose-200",
  Active: "bg-emerald-100 text-emerald-700 ring-1 ring-emerald-200",
  Inactive: "bg-slate-100 text-slate-700 ring-1 ring-slate-200",
  "Off Duty": "bg-sky-100 text-sky-700 ring-1 ring-sky-200",
  Suspended: "bg-rose-100 text-rose-700 ring-1 ring-rose-200",
};



export function getAccessLevel(
  roleId: number | null,
  module: ModuleName,
  permissions: RolePermission[],
): AccessLevel {
  if (!roleId) {
    return "None";
  }

  return permissions.find((permission) => permission.role_id === roleId && permission.module === module)?.access_level ?? "None";
}

export function formatCurrency(value: number, currency = "INR"): string {
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency,
    maximumFractionDigits: 0,
  }).format(value);
}

export function formatNumber(value: number, maximumFractionDigits = 0): string {
  return new Intl.NumberFormat("en-IN", {
    maximumFractionDigits,
  }).format(value);
}

export function formatDate(value: string | null): string {
  if (!value) {
    return "—";
  }

  return new Intl.DateTimeFormat("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  }).format(new Date(value));
}

export function formatDateTime(value: string | null): string {
  if (!value) {
    return "—";
  }

  return new Intl.DateTimeFormat("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  }).format(new Date(value));
}

export function getCurrentOdometer(vehicle: Vehicle, trips: Trip[]): number {
  const completedTrips = trips.filter((trip) => trip.vehicle_id === vehicle.id && trip.status === "Completed" && trip.final_odometer_km !== null);
  const latest = completedTrips.reduce<number | null>((max, trip) => {
    if (trip.final_odometer_km === null) {
      return max;
    }

    return max === null || trip.final_odometer_km > max ? trip.final_odometer_km : max;
  }, null);

  return latest ?? vehicle.initial_odometer_km;
}

export function getTripDistance(trip: Trip): number {
  if (trip.start_odometer_km === null || trip.final_odometer_km === null) {
    return 0;
  }

  return Math.max(0, trip.final_odometer_km - trip.start_odometer_km);
}

export function getTripRevenue(trip: Trip, vehicle: Vehicle | undefined): number {
  if (!vehicle) {
    return 0;
  }

  return getTripDistance(trip) * vehicle.rate_per_km;
}

export function getDriverCompletionRatio(driverId: number, trips: Trip[]): number {
  const assignedTrips = trips.filter((trip) => trip.driver_id === driverId);
  if (assignedTrips.length === 0) {
    return 0;
  }

  const completedTrips = assignedTrips.filter((trip) => trip.status === "Completed");
  return completedTrips.length / assignedTrips.length;
}

export function canDispatchVehicle(vehicle: Vehicle): boolean {
  return vehicle.status === "Available";
}

export function canDispatchDriver(driver: Driver): boolean {
  const expiresOn = new Date(`${driver.license_expiry_date}T00:00:00`);
  return driver.status === "Available" && driver.status !== "Suspended" && expiresOn.getTime() > Date.now();
}

export function getPrimaryModuleRoute(module: ModuleName): string {
  switch (module) {
    case "Dashboard":
      return "/dashboard";
    case "Fleet":
      return "/fleet";
    case "Drivers":
      return "/drivers";
    case "Trips":
      return "/trips";
    case "Maintenance":
      return "/maintenance";
    case "FuelExpenses":
      return "/fuel-expenses";
    case "Analytics":
      return "/analytics";
    case "Settings":
      return "/settings";
    default:
      return "/dashboard";
  }
}

export function getRoleName(roleId: number | null, roles: Role[]): string {
  if (!roleId) {
    return "Unknown role";
  }

  const role = roles.find(r => r.id === roleId);
  return role?.name ?? "Unknown role";
}
