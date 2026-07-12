import { useEffect, useMemo, useState } from "react";
import { ArrowRight, Filter, TrendingUp, Truck, Users } from "lucide-react";
import { MetricCard, PageHeader, SectionCard } from "@/components/AppShell";
import { StatusBadge } from "@/components/StatusBadge";
import { useTransitOps } from "@/context/TransitOpsContext";
import {
  formatCurrency,
  formatDate,
  formatNumber,
  getCurrentOdometer,
  getDriverCompletionRatio,
  getTripDistance,
  getTripRevenue,
  type DriverStatus,
  type VehicleStatus,
} from "@/lib/transitops";

export function DashboardPage() {
  const { state, refreshAll } = useTransitOps();

  useEffect(() => {
    void refreshAll();
  }, [refreshAll]);
  const [statusFilter, setStatusFilter] = useState<VehicleStatus | "All">("All");
  const [typeFilter, setTypeFilter] = useState<string>("All");
  const [regionFilter, setRegionFilter] = useState<string>("All");

  const filteredVehicles = useMemo(
    () =>
      state.vehicles?.filter((vehicle) => {
        const matchesStatus = statusFilter === "All" || vehicle.status === statusFilter;
        const matchesType = typeFilter === "All" || vehicle.type === typeFilter;
        const matchesRegion = regionFilter === "All" || vehicle.region === regionFilter;
        return matchesStatus && matchesType && matchesRegion;
      }),
    [regionFilter, state.vehicles, statusFilter, typeFilter],
  );

  const availableVehicles = filteredVehicles?.filter((vehicle) => vehicle.status === "Available")?.length || 0;
  const activeDrivers = state.drivers?.filter((driver) => driver.status === "Available" || driver.status === "On Trip")?.length || 0;
  const completedTrips = state.trips?.filter((trip) => trip.status === "Completed") || [];
  const monthlyRevenue = completedTrips.reduce((sum, trip) => sum + (trip.revenue ?? 0), 0);
  const fleetUtilization = (filteredVehicles?.filter((vehicle) => vehicle.status === "On Trip")?.length || 0) / Math.max(1, filteredVehicles?.filter((vehicle) => vehicle.status !== "Retired")?.length || 0);

  const regionOptions = Array.from(new Set(state.vehicles?.map((vehicle) => vehicle.region) || []));
  const typeOptions = Array.from(new Set(state.vehicles?.map((vehicle) => vehicle.type) || []));

  const exportSnapshot = () => {
    if (!filteredVehicles || filteredVehicles.length === 0) return;
    const headers = ["ID", "Registration", "Type", "Status", "Region", "Odometer", "Acquisition Cost", "Rate/km"];
    const rows = filteredVehicles.map(v => [
      v.id,
      v.registration_number,
      v.type,
      v.status,
      v.region || "N/A",
      v.current_odometer_km,
      v.acquisition_cost,
      v.rate_per_km
    ]);
    const csvContent = "data:text/csv;charset=utf-8," + 
      headers.join(",") + "\n" + 
      rows.map(e => e.join(",")).join("\n");
    const encodedUri = encodeURI(csvContent);
    const link = document.createElement("a");
    link.setAttribute("href", encodedUri);
    link.setAttribute("download", "fleet_snapshot.csv");
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Dashboard"
        description="Live overview of fleet health, route activity, and operational load. Filters are computed against the mock schema data."
        actions={
          <>
            <button className="inline-flex items-center gap-2 rounded-2xl border border-border bg-white px-4 py-2.5 text-sm font-semibold text-foreground shadow-sm">
              <Filter className="h-4 w-4" />
              Filters
            </button>
            <button onClick={exportSnapshot} className="inline-flex items-center gap-2 rounded-2xl bg-[#7d5c6d] px-4 py-2.5 text-sm font-semibold text-white shadow-[0_10px_30px_rgba(125,92,109,0.25)]">
              <TrendingUp className="h-4 w-4" />
              Export snapshot
            </button>
          </>
        }
      />

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <MetricCard label="Fleet utilization" value={`${Math.round(fleetUtilization * 100)}%`} detail={`${state.vehicles?.filter((vehicle) => vehicle.status !== "Retired")?.length || 0} active vehicles in service pool`} accent="On Trip" />
        <MetricCard label="Available vehicles" value={String(availableVehicles)} detail="Ready for dispatch from the vehicle picker" accent="Dispatch" />
        <MetricCard label="Active drivers" value={String(activeDrivers)} detail="Available or already assigned in live mock data" accent="Crew" />
        <MetricCard label="Monthly revenue" value={formatCurrency(monthlyRevenue)} detail={`${completedTrips.length} completed trips recorded in the mock set`} accent="Revenue" />
      </div>

      <div className="grid gap-6 xl:grid-cols-[1.35fr_0.65fr]">
        <SectionCard
          title="Fleet snapshot"
          subtitle="Filter by type, status, and region exactly the way the mockup groups information density."
          actions={<ArrowRight className="h-4 w-4 text-muted" />}
        >
          <div className="grid gap-3 md:grid-cols-3">
            <label className="space-y-1 text-sm">
              <span className="text-muted">Status</span>
              <select value={statusFilter} onChange={(event) => setStatusFilter(event.target.value as VehicleStatus | "All")} className="h-11 w-full rounded-2xl border border-border bg-white px-3 text-sm outline-none">
                <option value="All">All</option>
                <option value="Available">Available</option>
                <option value="On Trip">On Trip</option>
                <option value="In Shop">In Shop</option>
                <option value="Retired">Retired</option>
              </select>
            </label>
            <label className="space-y-1 text-sm">
              <span className="text-muted">Type</span>
              <select value={typeFilter} onChange={(event) => setTypeFilter(event.target.value)} className="h-11 w-full rounded-2xl border border-border bg-white px-3 text-sm outline-none">
                <option value="All">All</option>
                {typeOptions.map((type) => <option key={type} value={type}>{type}</option>)}
              </select>
            </label>
            <label className="space-y-1 text-sm">
              <span className="text-muted">Region</span>
              <select value={regionFilter} onChange={(event) => setRegionFilter(event.target.value)} className="h-11 w-full rounded-2xl border border-border bg-white px-3 text-sm outline-none">
                <option value="All">All</option>
                {regionOptions.map((region) => <option key={region} value={region}>{region}</option>)}
              </select>
            </label>
          </div>

          <div className="mt-5 overflow-auto rounded-2xl border border-border transitops-scrollbar">
            <table className="min-w-full divide-y divide-border text-left text-sm">
              <thead className="bg-slate-50 text-xs uppercase tracking-[0.16em] text-muted">
                <tr>
                  <th className="px-4 py-3">Vehicle</th>
                  <th className="px-4 py-3">Type</th>
                  <th className="px-4 py-3">Region</th>
                  <th className="px-4 py-3">Odometer</th>
                  <th className="px-4 py-3">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border bg-white">
                {filteredVehicles.map((vehicle) => (
                  <tr key={vehicle.id} className="hover:bg-slate-50/70">
                    <td className="px-4 py-3">
                      <div className="font-semibold text-foreground">{vehicle.registration_number}</div>
                      <div className="text-xs text-muted">{vehicle.name_model}</div>
                    </td>
                    <td className="px-4 py-3 text-muted">{vehicle.type}</td>
                    <td className="px-4 py-3 text-muted">{vehicle.region}</td>
                    <td className="px-4 py-3 text-muted">{formatNumber(getCurrentOdometer(vehicle, state.trips))} km</td>
                    <td className="px-4 py-3"><StatusBadge label={vehicle.status} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </SectionCard>

        <div className="space-y-6">
          <SectionCard title="Dispatch health" subtitle="Current status mix pulled from the seeded mock set.">
            <div className="space-y-4">
              {([
                ["Available", state.vehicles?.filter((vehicle) => vehicle.status === "Available")?.length || 0],
                ["On Trip", state.vehicles?.filter((vehicle) => vehicle.status === "On Trip")?.length || 0],
                ["In Shop", state.vehicles?.filter((vehicle) => vehicle.status === "In Shop")?.length || 0],
                ["Retired", state.vehicles?.filter((vehicle) => vehicle.status === "Retired")?.length || 0],
              ] as Array<[VehicleStatus, number]>).map(([status, count]) => (
                <div key={status} className="space-y-2">
                  <div className="flex items-center justify-between text-sm">
                    <span className="font-medium text-foreground">{status}</span>
                    <StatusBadge label={status} />
                  </div>
                  <div className="h-2 overflow-hidden rounded-full bg-slate-100">
                    <div
                      className="h-full rounded-full bg-[#7d5c6d]"
                      style={{ width: `${Math.max(6, (count / Math.max(1, state.vehicles?.length || 0)) * 100)}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </SectionCard>

          <SectionCard title="Driver completion" subtitle="Live completion rate by assigned trips.">
            <div className="space-y-4">
              {state.drivers?.map((driver) => {
                const ratio = getDriverCompletionRatio(driver.id, state.trips);
                return (
                  <div key={driver.id} className="space-y-1.5">
                    <div className="flex items-center justify-between text-sm">
                      <span className="font-medium text-foreground">{driver.name}</span>
                      <span className="text-muted">{Math.round(ratio * 100)}%</span>
                    </div>
                    <div className="h-2 overflow-hidden rounded-full bg-slate-100">
                      <div className="h-full rounded-full bg-[#a78b97]" style={{ width: `${Math.max(6, ratio * 100)}%` }} />
                    </div>
                  </div>
                );
              })}
            </div>
          </SectionCard>
        </div>
      </div>

      <SectionCard title="Trip activity" subtitle="Most recent trips and their revenue snapshot.">
        <div className="overflow-auto rounded-2xl border border-border transitops-scrollbar">
          <table className="min-w-full divide-y divide-border text-left text-sm">
            <thead className="bg-slate-50 text-xs uppercase tracking-[0.16em] text-muted">
              <tr>
                <th className="px-4 py-3">Trip</th>
                <th className="px-4 py-3">Route</th>
                <th className="px-4 py-3">Distance</th>
                <th className="px-4 py-3">Revenue</th>
                <th className="px-4 py-3">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border bg-white">
              {state.trips.slice(0, 4).map((trip) => {
                const vehicle = state.vehicles?.find((item) => item.id === trip.vehicle_id);
                return (
                  <tr key={trip.id} className="hover:bg-slate-50/70">
                    <td className="px-4 py-3 font-semibold text-foreground">{trip.trip_code}</td>
                    <td className="px-4 py-3 text-muted">{trip.source} → {trip.destination}</td>
                    <td className="px-4 py-3 text-muted">{formatNumber(getTripDistance(trip))} km</td>
                    <td className="px-4 py-3 text-muted">{formatCurrency(getTripRevenue(trip, vehicle))}</td>
                    <td className="px-4 py-3"><StatusBadge label={trip.status} /></td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </SectionCard>

      <div className="grid gap-4 md:grid-cols-3">
        <MetricCard label="Trip history" value={String(state.trips?.length || 0)} detail="Draft, dispatched, completed, and cancelled records" accent="Trips" />
        <MetricCard label="Current odometer span" value={`${formatNumber(state.vehicles?.length ? Math.max(...(state.vehicles?.map((vehicle) => getCurrentOdometer(vehicle, state.trips || [])) || [0])) : 0)} km`} detail="Based on completed trip odometer snapshots" accent="Mileage" />
        <MetricCard label="Fuel logs" value={String(state.fuel_logs?.length || 0)} detail="Includes trip-linked and standalone entries" accent="Fuel" />
      </div>
    </div>
  );
}
