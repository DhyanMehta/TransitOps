import { useEffect, useMemo, useState } from "react";
import { Button } from "@/components/ui/button";
import { PageHeader, SectionCard } from "@/components/AppShell";
import { StatusBadge } from "@/components/StatusBadge";
import { useAuth } from "@/context/AuthContext";
import { useTransitOps } from "@/context/TransitOpsContext";
import { canDispatchDriver, canDispatchVehicle, formatCurrency, formatNumber, getTripDistance } from "@/lib/transitops";

export function TripsPage() {
  const { state, createTrip, updateTrip, dispatchTrip, completeTrip, cancelTrip, refreshTrips, refreshVehicles, refreshDrivers } = useTransitOps();

  useEffect(() => {
    void refreshTrips();
    void refreshVehicles();
    void refreshDrivers();
  }, [refreshTrips, refreshVehicles, refreshDrivers]);
  const { canEdit, user } = useAuth();
  const editable = canEdit("Trips");
  
  // tripId = 0 means "Create New Draft" mode
  const [tripId, setTripId] = useState<number>(0);
  const selectedTrip = useMemo(() => tripId === 0 ? null : state.trips?.find((trip) => trip.id === tripId), [tripId, state.trips]);
  
  const [error, setError] = useState("");
  const [isSaving, setIsSaving] = useState(false);
  const [draftForm, setDraftForm] = useState({ source: "", destination: "", cargo_weight_kg: 0 });
  const [dispatchForm, setDispatchForm] = useState({ vehicleId: 0, driverId: 0 });
  const [completionForm, setCompletionForm] = useState({ final_odometer_km: 0, fuel_consumed_liters: 0, fuel_cost: 0 });

  const availableVehicles = state.vehicles?.filter(canDispatchVehicle) || [];
  const availableDrivers = state.drivers?.filter(canDispatchDriver) || [];

  useEffect(() => {
    if (selectedTrip) {
      setDraftForm({
        source: selectedTrip.source,
        destination: selectedTrip.destination,
        cargo_weight_kg: selectedTrip.cargo_weight_kg,
      });
      setDispatchForm({
        vehicleId: selectedTrip.vehicle_id || 0,
        driverId: selectedTrip.driver_id || 0,
      });
      setCompletionForm({
        final_odometer_km: selectedTrip.final_odometer_km || selectedTrip.start_odometer_km || 0,
        fuel_consumed_liters: selectedTrip.fuel_consumed_liters || 0,
        fuel_cost: 0, // Not stored directly on trip in some setups, or we can leave 0
      });
    } else {
      setDraftForm({ source: "", destination: "", cargo_weight_kg: 0 });
      setDispatchForm({ vehicleId: 0, driverId: 0 });
      setCompletionForm({ final_odometer_km: 0, fuel_consumed_liters: 0, fuel_cost: 0 });
    }
    setError("");
  }, [selectedTrip]);

  const handleDraftChange = (key: string, value: string | number) => {
    setDraftForm((current) => ({ ...current, [key]: value }));
    setError("");
  };

  const handleDispatchChange = (key: string, value: number) => {
    setDispatchForm((current) => ({ ...current, [key]: value }));
    setError("");
  };

  const handleCompletionChange = (key: string, value: number) => {
    setCompletionForm((current) => ({ ...current, [key]: value }));
    setError("");
  };

  const saveDraft = async () => {
    setError("");
    if (!editable) return;
    
    if (!draftForm.source.trim()) {
      setError("Source is required.");
      return;
    }
    if (!draftForm.destination.trim()) {
      setError("Destination is required.");
      return;
    }
    if (Number(draftForm.cargo_weight_kg) <= 0) {
      setError("Cargo weight must be greater than 0.");
      return;
    }

    setIsSaving(true);
    let result;
    if (selectedTrip && selectedTrip.status === "Draft") {
      result = await updateTrip(selectedTrip.id, {
        ...draftForm,
        cargo_weight_kg: Number(draftForm.cargo_weight_kg),
      });
    } else {
      result = await createTrip({
        ...draftForm,
        cargo_weight_kg: Number(draftForm.cargo_weight_kg),
        created_by: user?.id ?? null,
        status: "Draft",
      });
    }
    
    setIsSaving(false);
    if (!result.ok) {
      setError(result.error ?? "Failed to save draft.");
    } else {
      if (!selectedTrip) {
        setDraftForm({ source: "", destination: "", cargo_weight_kg: 0 });
        setTripId(0);
      }
      alert("Draft saved successfully.");
    }
  };

  const dispatchSelected = async () => {
    setError("");
    if (!selectedTrip || !editable) return;
    
    if (dispatchForm.vehicleId <= 0) {
      setError("Please select a valid vehicle.");
      return;
    }
    if (dispatchForm.driverId <= 0) {
      setError("Please select a valid driver.");
      return;
    }

    setIsSaving(true);
    const result = await dispatchTrip({ tripId: selectedTrip.id, vehicleId: dispatchForm.vehicleId, driverId: dispatchForm.driverId });
    setIsSaving(false);
    if (!result.ok) {
      setError(result.error ?? "Failed to dispatch trip.");
    } else {
      alert("Trip dispatched successfully.");
    }
  };

  const completeSelected = async () => {
    setError("");
    if (!selectedTrip || !editable) return;

    if (Number(completionForm.final_odometer_km) <= 0) {
      setError("Final odometer must be greater than 0.");
      return;
    }
    if (selectedTrip.start_odometer_km != null && Number(completionForm.final_odometer_km) <= selectedTrip.start_odometer_km) {
      setError(`Final odometer must be greater than the start odometer (${selectedTrip.start_odometer_km}).`);
      return;
    }
    if (Number(completionForm.fuel_consumed_liters) <= 0) {
      setError("Fuel consumed must be greater than 0.");
      return;
    }

    setIsSaving(true);
    const result = await completeTrip({
      tripId: selectedTrip.id,
      final_odometer_km: Number(completionForm.final_odometer_km),
      fuel_consumed_liters: Number(completionForm.fuel_consumed_liters),
      fuel_cost: Number(completionForm.fuel_cost),
    });
    setIsSaving(false);
    if (!result.ok) {
      setError(result.error ?? "Failed to complete trip.");
    } else {
      alert("Trip completed successfully.");
    }
  };

  const cancelSelected = async () => {
    setError("");
    if (!selectedTrip || !editable) return;
    
    if (!window.confirm("Are you sure you want to cancel this trip?")) {
      return;
    }

    setIsSaving(true);
    const result = await cancelTrip(selectedTrip.id);
    setIsSaving(false);
    if (!result.ok) {
      setError(result.error ?? "Failed to cancel trip.");
    } else {
      alert("Trip cancelled successfully.");
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader title="Trip Dispatcher" description="Draft, dispatch, complete, or cancel trips as atomic state changes. Dropdowns only show valid dispatch candidates." />

      <div className="grid gap-6 xl:grid-cols-[0.8fr_1.2fr]">
        <SectionCard title={selectedTrip ? "Edit draft" : "Create draft"} subtitle="Draft trips can be created or updated without vehicle or driver assignments.">
          <div className="space-y-3">
            <label className="space-y-1.5 text-sm block">
              <span className="text-muted">Source</span>
              <input value={draftForm.source} onChange={(event) => handleDraftChange("source", event.target.value)} disabled={!editable || (selectedTrip ? selectedTrip.status !== "Draft" : false)} title={!editable ? "View-only for your role" : ""} className="h-11 w-full rounded-2xl border border-border bg-white px-3 outline-none disabled:bg-slate-50" />
            </label>
            <label className="space-y-1.5 text-sm block">
              <span className="text-muted">Destination</span>
              <input value={draftForm.destination} onChange={(event) => handleDraftChange("destination", event.target.value)} disabled={!editable || (selectedTrip ? selectedTrip.status !== "Draft" : false)} title={!editable ? "View-only for your role" : ""} className="h-11 w-full rounded-2xl border border-border bg-white px-3 outline-none disabled:bg-slate-50" />
            </label>
            <label className="space-y-1.5 text-sm block">
              <span className="text-muted">Cargo weight (kg)</span>
              <input type="number" value={String(draftForm.cargo_weight_kg)} onChange={(event) => handleDraftChange("cargo_weight_kg", Number(event.target.value))} disabled={!editable || (selectedTrip ? selectedTrip.status !== "Draft" : false)} title={!editable ? "View-only for your role" : ""} className="h-11 w-full rounded-2xl border border-border bg-white px-3 outline-none disabled:bg-slate-50" />
            </label>
            
            <div className="flex gap-3 pt-2">
              {editable && (!selectedTrip || selectedTrip.status === "Draft") ? (
                <Button type="button" onClick={saveDraft} disabled={isSaving} className="rounded-2xl bg-[#7d5c6d] px-5 py-2.5 font-semibold text-white hover:bg-[#5b4456] disabled:opacity-50">
                  {isSaving ? "Saving..." : (selectedTrip ? "Update draft" : "Create draft")}
                </Button>
              ) : null}
              {selectedTrip ? (
                <Button type="button" onClick={() => setTripId(0)} disabled={isSaving} className="rounded-2xl bg-[#efe5e8] px-5 py-2.5 font-semibold text-[#7d5c6d] hover:bg-[#e2d5da] disabled:opacity-50">
                  New draft
                </Button>
              ) : null}
            </div>
          </div>
        </SectionCard>

        <SectionCard title="Dispatch / complete" subtitle="Valid candidates are filtered from the schema rules before the action can run.">
          {error ? <div className="mb-4 rounded-2xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">{error}</div> : null}
          <div className="grid gap-4 lg:grid-cols-3">
            <label className="space-y-1.5 text-sm block">
              <span className="text-muted">Trip</span>
              <select value={tripId} onChange={(event) => setTripId(Number(event.target.value))} className="h-11 w-full rounded-2xl border border-border bg-white px-3 outline-none">
                <option value={0}>-- Select a trip to manage --</option>
                {state.trips?.map((trip) => <option key={trip.id} value={trip.id}>{trip.trip_code} - {trip.status}</option>)}
              </select>
            </label>
            <label className="space-y-1.5 text-sm block">
              <span className="text-muted">Vehicle</span>
              <select value={dispatchForm.vehicleId} onChange={(event) => handleDispatchChange("vehicleId", Number(event.target.value))} disabled={!editable || (selectedTrip ? selectedTrip.status !== "Draft" : true)} title={!editable ? "View-only for your role" : ""} className="h-11 w-full rounded-2xl border border-border bg-white px-3 outline-none disabled:bg-slate-50">
                <option value={0}>Select valid vehicle</option>
                {availableVehicles?.map((vehicle) => <option key={vehicle.id} value={vehicle.id}>{vehicle.registration_number} - {vehicle.name_model}</option>)}
              </select>
            </label>
            <label className="space-y-1.5 text-sm block">
              <span className="text-muted">Driver</span>
              <select value={dispatchForm.driverId} onChange={(event) => handleDispatchChange("driverId", Number(event.target.value))} disabled={!editable || (selectedTrip ? selectedTrip.status !== "Draft" : true)} title={!editable ? "View-only for your role" : ""} className="h-11 w-full rounded-2xl border border-border bg-white px-3 outline-none disabled:bg-slate-50">
                <option value={0}>Select valid driver</option>
                {availableDrivers?.map((driver) => <option key={driver.id} value={driver.id}>{driver.name} - {driver.license_number}</option>)}
              </select>
            </label>
          </div>

          {selectedTrip ? (
            <div className="mt-4 rounded-3xl border border-border bg-slate-50 p-4">
              <div className="flex flex-wrap items-center gap-3">
                <StatusBadge label={selectedTrip.status} />
                <div className="text-sm text-muted">{selectedTrip.source} → {selectedTrip.destination}</div>
              </div>
              <div className="mt-3 grid gap-3 md:grid-cols-3 text-sm text-muted">
                <div>Weight: <span className="font-semibold text-foreground">{formatNumber(selectedTrip.cargo_weight_kg)} kg</span></div>
                <div>Distance: <span className="font-semibold text-foreground">{formatNumber(getTripDistance(selectedTrip))} km</span></div>
                <div>Revenue: <span className="font-semibold text-foreground">{formatCurrency(selectedTrip.revenue ?? 0)}</span></div>
              </div>
            </div>
          ) : null}

          {editable && selectedTrip ? (
            <div className="mt-4 flex flex-wrap gap-3">
              {selectedTrip.status === "Draft" && (
                <Button type="button" onClick={dispatchSelected} disabled={isSaving} className="rounded-2xl bg-[#7d5c6d] px-5 py-2.5 font-semibold text-white hover:bg-[#5b4456] disabled:opacity-50">Dispatch</Button>
              )}
              {selectedTrip.status === "Dispatched" && (
                <Button type="button" onClick={completeSelected} disabled={isSaving} className="rounded-2xl bg-[#8e7381] px-5 py-2.5 font-semibold text-white hover:bg-[#7d5c6d] disabled:opacity-50">Complete</Button>
              )}
              {(selectedTrip.status === "Draft" || selectedTrip.status === "Dispatched") && (
                <Button type="button" onClick={cancelSelected} disabled={isSaving} className="rounded-2xl bg-[#5b4456] px-5 py-2.5 font-semibold text-white hover:bg-[#4c3a4f] disabled:opacity-50">Cancel</Button>
              )}
            </div>
          ) : null}

          {selectedTrip && selectedTrip.status === "Dispatched" && (
            <div className="mt-5 grid gap-3 lg:grid-cols-3">
              <label className="space-y-1.5 text-sm block"><span className="text-muted">Final odometer (km)</span><input type="number" value={String(completionForm.final_odometer_km)} onChange={(event) => handleCompletionChange("final_odometer_km", Number(event.target.value))} disabled={!editable} title={!editable ? "View-only for your role" : ""} className="h-11 w-full rounded-2xl border border-border bg-white px-3 outline-none disabled:bg-slate-50" /></label>
              <label className="space-y-1.5 text-sm block"><span className="text-muted">Fuel consumed (L)</span><input type="number" value={String(completionForm.fuel_consumed_liters)} onChange={(event) => handleCompletionChange("fuel_consumed_liters", Number(event.target.value))} disabled={!editable} title={!editable ? "View-only for your role" : ""} className="h-11 w-full rounded-2xl border border-border bg-white px-3 outline-none disabled:bg-slate-50" /></label>
              <label className="space-y-1.5 text-sm block"><span className="text-muted">Fuel cost</span><input type="number" value={String(completionForm.fuel_cost)} onChange={(event) => handleCompletionChange("fuel_cost", Number(event.target.value))} disabled={!editable} title={!editable ? "View-only for your role" : ""} className="h-11 w-full rounded-2xl border border-border bg-white px-3 outline-none disabled:bg-slate-50" /></label>
            </div>
          )}
        </SectionCard>
      </div>

      <SectionCard title="Trips" subtitle="Trip rows show the lifecycle exactly as seeded or mutated in this frontend state.">
        <div className="overflow-auto rounded-2xl border border-border transitops-scrollbar">
          <table className="min-w-full divide-y divide-border text-left text-sm">
            <thead className="bg-slate-50 text-xs uppercase tracking-[0.16em] text-muted">
              <tr>
                <th className="px-4 py-3">Trip</th>
                <th className="px-4 py-3">Route</th>
                <th className="px-4 py-3">Vehicle / Driver</th>
                <th className="px-4 py-3">Distance</th>
                <th className="px-4 py-3">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border bg-white">
              {state.trips?.map((trip) => (
                <tr key={trip.id} className={trip.id === tripId ? "bg-[#f5f3ff]" : "hover:bg-slate-50/70"} onClick={() => setTripId(trip.id)} style={{ cursor: "pointer" }}>
                  <td className="px-4 py-3 font-semibold text-foreground">{trip.trip_code}</td>
                  <td className="px-4 py-3 text-muted">{trip.source} → {trip.destination}</td>
                  <td className="px-4 py-3 text-muted">{trip.vehicle_id ?? "—"} / {trip.driver_id ?? "—"}</td>
                  <td className="px-4 py-3 text-muted">{formatNumber(getTripDistance(trip))} km</td>
                  <td className="px-4 py-3"><StatusBadge label={trip.status} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </SectionCard>
    </div>
  );
}
