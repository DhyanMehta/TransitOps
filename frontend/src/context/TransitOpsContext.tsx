/**
 * TransitOps data context — fetches from the real backend API.
 *
 * Provides the same `state.*` shape that all pages currently consume,
 * plus mutation functions (createVehicle, dispatchTrip, etc.) that call
 * real endpoints and re-fetch after success.
 */
import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from "react";
import { api, getErrorMessage } from "@/lib/api";
import type {
  Vehicle,
  Driver,
  Trip,
  MaintenanceLog,
  FuelLog,
  Expense,
  SettingsRow,
  RolePermission,
  Role,
} from "@/lib/transitops";

// ── State shape (same keys every page expects) ──────────
interface TransitOpsState {
  vehicles: Vehicle[];
  drivers: Driver[];
  trips: Trip[];
  maintenance_logs: MaintenanceLog[];
  fuel_logs: FuelLog[];
  expenses: Expense[];
  settings: SettingsRow[];
  roles: Role[];
  role_permissions: RolePermission[];
}

interface MutationResult {
  ok: boolean;
  error?: string;
}

interface TransitOpsContextValue {
  state: TransitOpsState;
  loading: boolean;
  error: string | null;
  retry: () => void;

  // Vehicle mutations
  createVehicle: (data: Partial<Vehicle>) => Promise<MutationResult>;
  updateVehicle: (id: number, data: Partial<Vehicle>) => Promise<MutationResult>;
  deleteVehicle: (id: number) => Promise<MutationResult>;

  // Driver mutations
  createDriver: (data: Partial<Driver>) => Promise<MutationResult>;
  updateDriver: (id: number, data: Partial<Driver>) => Promise<MutationResult>;
  suspendDriver: (id: number) => Promise<MutationResult>;
  reinstateDriver: (id: number) => Promise<MutationResult>;

  // Trip mutations
  createTrip: (data: any) => Promise<MutationResult>;
  updateTrip: (id: number, data: any) => Promise<MutationResult>;
  dispatchTrip: (data: { tripId: number; vehicleId: number; driverId: number }) => Promise<MutationResult>;
  completeTrip: (data: { tripId: number; final_odometer_km: number; fuel_consumed_liters: number; fuel_cost: number }) => Promise<MutationResult>;
  cancelTrip: (id: number) => Promise<MutationResult>;

  // Maintenance mutations
  createMaintenance: (data: { vehicleId: number; service_type: string; description: string; cost: number }) => Promise<MutationResult>;
  closeMaintenance: (id: number) => Promise<MutationResult>;

  // Fuel & Expense mutations
  createFuelLog: (data: { vehicle_id: number; trip_id: number | null; liters: number; cost: number }) => Promise<MutationResult>;
  createExpense: (data: { vehicle_id: number; trip_id: number | null; type: string; amount: number; description: string; expense_date?: string }) => Promise<MutationResult>;

  // Settings mutation
  updateSettings: (data: Partial<SettingsRow>) => Promise<MutationResult>;

  // Refresh helpers
  refreshVehicles: () => Promise<void>;
  refreshDrivers: () => Promise<void>;
  refreshTrips: () => Promise<void>;
  refreshMaintenance: () => Promise<void>;
  refreshFuelLogs: () => Promise<void>;
  refreshExpenses: () => Promise<void>;
  refreshAll: () => Promise<void>;
}

const EMPTY_STATE: TransitOpsState = {
  vehicles: [],
  drivers: [],
  trips: [],
  maintenance_logs: [],
  fuel_logs: [],
  expenses: [],
  settings: [],
  roles: [],
  role_permissions: [],
};

const TransitOpsContext = createContext<TransitOpsContextValue | undefined>(undefined);

export function TransitOpsProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<TransitOpsState>(EMPTY_STATE);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // ── Fetchers ──────────────────────────────────────────
  const fetchVehicles = useCallback(async () => {
    const res = await api.get("/api/vehicles");
    return res.data.vehicles as Vehicle[];
  }, []);

  const fetchDrivers = useCallback(async () => {
    const res = await api.get("/api/drivers");
    return res.data.drivers as Driver[];
  }, []);

  const fetchTrips = useCallback(async () => {
    const res = await api.get("/api/trips");
    return res.data.trips as Trip[];
  }, []);

  const fetchMaintenance = useCallback(async () => {
    const res = await api.get("/api/maintenance");
    return res.data.records as MaintenanceLog[];
  }, []);

  const fetchFuelLogs = useCallback(async () => {
    const res = await api.get("/api/fuel-logs");
    return res.data.fuel_logs as FuelLog[];
  }, []);

  const fetchExpenses = useCallback(async () => {
    const res = await api.get("/api/expenses");
    return res.data.expenses as Expense[];
  }, []);

  const fetchSettings = useCallback(async () => {
    try {
      const res = await api.get("/api/settings");
      return [res.data] as SettingsRow[];
    } catch {
      return [] as SettingsRow[];
    }
  }, []);

  const fetchRolesPermissions = useCallback(async () => {
    try {
      const res = await api.get("/api/roles/permissions");
      return res.data as { roles: Role[]; permissions: RolePermission[] };
    } catch {
      return { roles: [] as Role[], permissions: [] as RolePermission[] };
    }
  }, []);

  // ── Refresh helpers ───────────────────────────────────
  const refreshVehicles = useCallback(async () => {
    const vehicles = await fetchVehicles();
    setState((prev) => ({ ...prev, vehicles }));
  }, [fetchVehicles]);

  const refreshDrivers = useCallback(async () => {
    const drivers = await fetchDrivers();
    setState((prev) => ({ ...prev, drivers }));
  }, [fetchDrivers]);

  const refreshTrips = useCallback(async () => {
    const trips = await fetchTrips();
    setState((prev) => ({ ...prev, trips }));
  }, [fetchTrips]);

  const refreshMaintenance = useCallback(async () => {
    const maintenance_logs = await fetchMaintenance();
    setState((prev) => ({ ...prev, maintenance_logs }));
  }, [fetchMaintenance]);

  const refreshFuelLogs = useCallback(async () => {
    const fuel_logs = await fetchFuelLogs();
    setState((prev) => ({ ...prev, fuel_logs }));
  }, [fetchFuelLogs]);

  const refreshExpenses = useCallback(async () => {
    const expenses = await fetchExpenses();
    setState((prev) => ({ ...prev, expenses }));
  }, [fetchExpenses]);

  const refreshAll = useCallback(async () => {
    const results = await Promise.allSettled([
      fetchVehicles(),
      fetchDrivers(),
      fetchTrips(),
      fetchMaintenance(),
      fetchFuelLogs(),
      fetchExpenses(),
      fetchSettings(),
      fetchRolesPermissions(),
    ]);

    const getValue = <T,>(index: number, fallback: T): T => {
      const res = results[index];
      return res.status === "fulfilled" ? (res.value as T) : fallback;
    };

    const rp = getValue(7, { roles: [] as Role[], permissions: [] as RolePermission[] });

    setState({
      vehicles: getValue(0, []),
      drivers: getValue(1, []),
      trips: getValue(2, []),
      maintenance_logs: getValue(3, []),
      fuel_logs: getValue(4, []),
      expenses: getValue(5, []),
      settings: getValue(6, []),
      roles: rp.roles,
      role_permissions: rp.permissions,
    });
  }, [fetchVehicles, fetchDrivers, fetchTrips, fetchMaintenance, fetchFuelLogs, fetchExpenses, fetchSettings, fetchRolesPermissions]);

  // ── Initial load ──────────────────────────────────────
  const loadAll = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      await refreshAll();
    } catch (err) {
      setError(getErrorMessage(err, "Failed to load data from server."));
    } finally {
      setLoading(false);
    }
  }, [refreshAll]);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const retry = useCallback(() => void loadAll(), [loadAll]);

  // ── Mutation helpers ──────────────────────────────────
  const mutate = useCallback(
    async (fn: () => Promise<void>, refreshFns: (() => Promise<void>)[]): Promise<MutationResult> => {
      try {
        await fn();
        await Promise.all(refreshFns.map((r) => r()));
        return { ok: true };
      } catch (err) {
        return { ok: false, error: getErrorMessage(err) };
      }
    },
    [],
  );

  // ── Vehicle mutations ─────────────────────────────────
  const createVehicle = useCallback(
    async (data: Partial<Vehicle>) =>
      mutate(
        async () => { await api.post("/api/vehicles", data); },
        [refreshVehicles],
      ),
    [mutate, refreshVehicles],
  );

  const updateVehicle = useCallback(
    async (id: number, data: Partial<Vehicle>) =>
      mutate(
        async () => { await api.put(`/api/vehicles/${id}`, data); },
        [refreshVehicles],
      ),
    [mutate, refreshVehicles],
  );

  const deleteVehicle = useCallback(
    async (id: number) =>
      mutate(
        async () => { await api.patch(`/api/vehicles/${id}/retire`); },
        [refreshVehicles],
      ),
    [mutate, refreshVehicles],
  );

  // ── Driver mutations ──────────────────────────────────
  const createDriver = useCallback(
    async (data: Partial<Driver>) =>
      mutate(
        async () => { await api.post("/api/drivers", data); },
        [refreshDrivers],
      ),
    [mutate, refreshDrivers],
  );

  const updateDriver = useCallback(
    async (id: number, data: Partial<Driver>) =>
      mutate(
        async () => { await api.put(`/api/drivers/${id}`, data); },
        [refreshDrivers],
      ),
    [mutate, refreshDrivers],
  );

  const suspendDriver = useCallback(
    async (id: number) =>
      mutate(
        async () => { await api.patch(`/api/drivers/${id}/suspend`); },
        [refreshDrivers],
      ),
    [mutate, refreshDrivers],
  );

  const reinstateDriver = useCallback(
    async (id: number) =>
      mutate(
        async () => { await api.patch(`/api/drivers/${id}/reinstate`); },
        [refreshDrivers],
      ),
    [mutate, refreshDrivers],
  );

  // ── Trip mutations ────────────────────────────────────
  const createTrip = useCallback(
    async (data: any) =>
      mutate(
        async () => { await api.post("/api/trips", data); },
        [refreshTrips],
      ),
    [mutate, refreshTrips],
  );

  const updateTrip = useCallback(
    async (id: number, data: any) =>
      mutate(
        async () => { await api.put(`/api/trips/${id}`, data); },
        [refreshTrips],
      ),
    [mutate, refreshTrips],
  );

  const dispatchTrip = useCallback(
    async (data: { tripId: number; vehicleId: number; driverId: number }) =>
      mutate(
        async () => {
          // First assign vehicle/driver via PUT if needed
          await api.put(`/api/trips/${data.tripId}`, {
            vehicle_id: data.vehicleId,
            driver_id: data.driverId,
          });
          // Then dispatch
          await api.post(`/api/trips/${data.tripId}/dispatch`);
        },
        [refreshTrips, refreshVehicles, refreshDrivers],
      ),
    [mutate, refreshTrips, refreshVehicles, refreshDrivers],
  );

  const completeTrip = useCallback(
    async (data: { tripId: number; final_odometer_km: number; fuel_consumed_liters: number; fuel_cost: number }) =>
      mutate(
        async () => {
          await api.post(`/api/trips/${data.tripId}/complete`, {
            final_odometer_km: data.final_odometer_km,
            fuel_consumed_liters: data.fuel_consumed_liters,
            fuel_cost: data.fuel_cost,
          });
        },
        [refreshTrips, refreshVehicles, refreshDrivers, refreshFuelLogs],
      ),
    [mutate, refreshTrips, refreshVehicles, refreshDrivers, refreshFuelLogs],
  );

  const cancelTrip = useCallback(
    async (id: number) =>
      mutate(
        async () => { await api.post(`/api/trips/${id}/cancel`); },
        [refreshTrips, refreshVehicles, refreshDrivers],
      ),
    [mutate, refreshTrips, refreshVehicles, refreshDrivers],
  );

  // ── Maintenance mutations ─────────────────────────────
  const createMaintenance = useCallback(
    async (data: { vehicleId: number; service_type: string; description: string; cost: number }) =>
      mutate(
        async () => {
          await api.post("/api/maintenance", {
            vehicle_id: data.vehicleId,
            service_type: data.service_type,
            description: data.description,
            cost: data.cost,
          });
        },
        [refreshMaintenance, refreshVehicles],
      ),
    [mutate, refreshMaintenance, refreshVehicles],
  );

  const closeMaintenance = useCallback(
    async (id: number) =>
      mutate(
        async () => { await api.patch(`/api/maintenance/${id}/close`); },
        [refreshMaintenance, refreshVehicles],
      ),
    [mutate, refreshMaintenance, refreshVehicles],
  );

  // ── Fuel & Expense mutations ──────────────────────────
  const createFuelLog = useCallback(
    async (data: { vehicle_id: number; trip_id: number | null; liters: number; cost: number }) =>
      mutate(
        async () => { await api.post("/api/fuel-logs", data); },
        [refreshFuelLogs],
      ),
    [mutate, refreshFuelLogs],
  );

  const createExpense = useCallback(
    async (data: { vehicle_id: number; trip_id: number | null; type: string; amount: number; description: string; expense_date?: string }) =>
      mutate(
        async () => { await api.post("/api/expenses", data); },
        [refreshExpenses],
      ),
    [mutate, refreshExpenses],
  );

  // ── Settings mutation ─────────────────────────────────
  const updateSettings = useCallback(
    async (data: Partial<SettingsRow>) =>
      mutate(
        async () => { await api.put("/api/settings", data); },
        [async () => {
          const settings = await fetchSettings();
          setState((prev) => ({ ...prev, settings }));
        }],
      ),
    [mutate, fetchSettings],
  );

  return (
    <TransitOpsContext.Provider
      value={{
        state,
        loading,
        error,
        retry,
        createVehicle,
        updateVehicle,
        deleteVehicle,
        createDriver,
        updateDriver,
        suspendDriver,
        reinstateDriver,
        createTrip,
        updateTrip,
        dispatchTrip,
        completeTrip,
        cancelTrip,
        createMaintenance,
        closeMaintenance,
        createFuelLog,
        createExpense,
        updateSettings,
        refreshVehicles,
        refreshDrivers,
        refreshTrips,
        refreshMaintenance,
        refreshFuelLogs,
        refreshExpenses,
        refreshAll,
      }}
    >
      {children}
    </TransitOpsContext.Provider>
  );
}

export function useTransitOps(): TransitOpsContextValue {
  const context = useContext(TransitOpsContext);
  if (!context) {
    throw new Error("useTransitOps must be used within a TransitOpsProvider");
  }
  return context;
}
