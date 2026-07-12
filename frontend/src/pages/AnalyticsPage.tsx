import { useEffect, useMemo } from "react";
import { Download } from "lucide-react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { MetricCard, PageHeader, SectionCard } from "@/components/AppShell";
import { useTransitOps } from "@/context/TransitOpsContext";
import { formatCurrency, formatNumber, getCurrentOdometer } from "@/lib/transitops";

export function AnalyticsPage() {
  const { state, refreshAll } = useTransitOps();

  useEffect(() => {
    void refreshAll();
  }, [refreshAll]);

  const monthlyRevenue = useMemo(
    () => [
      { month: "Jan", revenue: 0 },
      { month: "Feb", revenue: 0 },
      { month: "Mar", revenue: 0 },
      { month: "Apr", revenue: 0 },
      { month: "May", revenue: 0 },
      { month: "Jun", revenue: 6210 },
      { month: "Jul", revenue: state.trips?.filter((trip) => trip.status === "Completed")?.reduce((sum, trip) => sum + (trip.revenue ?? 0), 0) || 0 },
    ],
    [state.trips],
  );

  const operationalCost = (state.fuel_logs?.reduce((sum, fuel) => sum + fuel.cost, 0) || 0) + (state.maintenance_logs?.reduce((sum, maintenance) => sum + maintenance.cost, 0) || 0);
  const completedTrips = state.trips?.filter((trip) => trip.status === "Completed") || [];
  const totalRevenue = completedTrips.reduce((sum, trip) => sum + (trip.revenue ?? 0), 0);
  const totalDistance = completedTrips.reduce((sum, trip) => sum + (trip.final_odometer_km && trip.start_odometer_km ? Math.max(0, trip.final_odometer_km - trip.start_odometer_km) : 0), 0);
  const fuelEfficiency = totalDistance / Math.max(1, state.fuel_logs?.reduce((sum, fuel) => sum + fuel.liters, 0) || 0);
  const roi = ((totalRevenue - operationalCost) / Math.max(1, state.vehicles?.reduce((sum, vehicle) => sum + vehicle.acquisition_cost, 0) || 0)) * 100;

  const csvLines = [
    ["vehicle_id", "registration_number", "current_odometer_km", "operational_cost"].join(","),
    ...(state.vehicles?.map((vehicle) => [vehicle.id, vehicle.registration_number, getCurrentOdometer(vehicle, state.trips || []), (state.fuel_logs?.filter((fuel) => fuel.vehicle_id === vehicle.id)?.reduce((sum, fuel) => sum + fuel.cost, 0) || 0) + (state.maintenance_logs?.filter((maintenance) => maintenance.vehicle_id === vehicle.id)?.reduce((sum, maintenance) => sum + maintenance.cost, 0) || 0)].join(",")) || []),
  ];

  const downloadCsv = () => {
    const blob = new Blob([csvLines.join("\n")], { type: "text/csv;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = "transitops-analytics.csv";
    anchor.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Analytics"
        description="One chart only, backed by Recharts, with live cost and ROI calculations from the mock schema data."
        actions={<button onClick={downloadCsv} className="inline-flex items-center gap-2 rounded-2xl bg-[#7d5c6d] px-4 py-2.5 text-sm font-semibold text-white"><Download className="h-4 w-4" /> CSV export</button>}
      />

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <MetricCard label="Operational cost" value={formatCurrency(operationalCost)} detail="Fuel + maintenance only" accent="Costs" />
        <MetricCard label="Fuel efficiency" value={`${formatNumber(fuelEfficiency, 1)} km/L`} detail="Distance divided by fuel consumed" accent="Efficiency" />
        <MetricCard label="ROI" value={`${formatNumber(roi, 1)}%`} detail="Revenue minus cost over acquisition cost" accent="ROI" />
        <MetricCard label="Top line revenue" value={formatCurrency(totalRevenue)} detail="Completed trips only" accent="Revenue" />
      </div>

      <SectionCard title="Monthly revenue" subtitle="Single bar chart, no extra charting library beyond Recharts.">
        <div className="h-80">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={monthlyRevenue}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="month" stroke="#64748b" />
              <YAxis stroke="#64748b" />
              <Tooltip />
              <Bar dataKey="revenue" fill="#7d5c6d" radius={[12, 12, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </SectionCard>

      <SectionCard title="Top costliest vehicles" subtitle="Operational cost breakdown from the same mock state.">
        <div className="space-y-3">
          {state.vehicles
            .map((vehicle) => ({
              ...vehicle,
              operational_cost: (state.fuel_logs?.filter((fuel) => fuel.vehicle_id === vehicle.id)?.reduce((sum, fuel) => sum + fuel.cost, 0) || 0) + (state.maintenance_logs?.filter((maintenance) => maintenance.vehicle_id === vehicle.id)?.reduce((sum, maintenance) => sum + maintenance.cost, 0) || 0),
            }))
            .sort((left, right) => right.operational_cost - left.operational_cost)
            .map((vehicle) => (
              <div key={vehicle.id} className="rounded-2xl border border-border bg-slate-50 px-4 py-3 text-sm">
                <div className="flex items-center justify-between gap-3">
                  <div>
                    <div className="font-semibold text-foreground">{vehicle.registration_number}</div>
                    <div className="text-muted">{vehicle.name_model}</div>
                  </div>
                  <div className="text-right font-semibold text-foreground">{formatCurrency(vehicle.operational_cost)}</div>
                </div>
              </div>
            ))}
        </div>
      </SectionCard>
    </div>
  );
}
