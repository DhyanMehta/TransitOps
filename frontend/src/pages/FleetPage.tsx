import { useEffect, useMemo, useState } from "react";
import { Trash2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { PageHeader, SectionCard } from "@/components/AppShell";
import { StatusBadge } from "@/components/StatusBadge";
import { useAuth } from "@/context/AuthContext";
import { useTransitOps } from "@/context/TransitOpsContext";
import { formatCurrency, formatNumber, getCurrentOdometer } from "@/lib/transitops";

export function FleetPage() {
  const { state, createVehicle, updateVehicle, deleteVehicle, refreshVehicles, refreshTrips } = useTransitOps();

  useEffect(() => {
    void refreshVehicles();
    void refreshTrips();
  }, [refreshVehicles, refreshTrips]);
  const { canEdit } = useAuth();
  const editable = canEdit("Fleet");
  const [selectedId, setSelectedId] = useState<number>(state.vehicles[0]?.id ?? 0);
  const selectedVehicle = useMemo(() => state.vehicles?.find((vehicle) => vehicle.id === selectedId) ?? state.vehicles?.[0], [selectedId, state.vehicles]);
  
  const [formError, setFormError] = useState("");
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const [isSaving, setIsSaving] = useState(false);
  const [retiringId, setRetiringId] = useState<number | null>(null);

  const [form, setForm] = useState(() => ({
    registration_number: selectedVehicle?.registration_number ?? "",
    name_model: selectedVehicle?.name_model ?? "",
    type: selectedVehicle?.type ?? "",
    max_load_capacity_kg: selectedVehicle?.max_load_capacity_kg ?? 0,
    initial_odometer_km: selectedVehicle?.initial_odometer_km ?? 0,
    acquisition_cost: selectedVehicle?.acquisition_cost ?? 0,
    rate_per_km: selectedVehicle?.rate_per_km ?? 0,
    region: selectedVehicle?.region ?? "",
    status: selectedVehicle?.status ?? "Available",
  }));

  const handleChange = (key: string, value: string | number) => {
    setForm((current) => ({ ...current, [key]: value }));
    setFormError("");
    setFieldErrors((prev) => ({ ...prev, [key]: "" }));
  };

  const syncForm = (vehicleId: number) => {
    const vehicle = state.vehicles?.find((item) => item.id === vehicleId);
    if (!vehicle) {
      return;
    }

    setSelectedId(vehicleId);
    setForm({
      registration_number: vehicle.registration_number,
      name_model: vehicle.name_model,
      type: vehicle.type,
      max_load_capacity_kg: vehicle.max_load_capacity_kg,
      initial_odometer_km: vehicle.initial_odometer_km,
      acquisition_cost: vehicle.acquisition_cost,
      rate_per_km: vehicle.rate_per_km,
      region: vehicle.region,
      status: vehicle.status,
    });
    setFormError("");
    setFieldErrors({});
  };

  const onRetire = async (vehicleId: number) => {
    if (!editable) return;
    if (!window.confirm("Retire this vehicle? This cannot be undone.")) return;
    
    setRetiringId(vehicleId);
    const result = await deleteVehicle(vehicleId);
    setRetiringId(null);
    
    if (result.ok) {
      alert("Vehicle retired successfully.");
    } else {
      alert(result.error ?? "Failed to retire vehicle.");
    }
  };

  const onSave = async () => {
    setFormError("");
    setFieldErrors({});
    
    if (!editable) {
      return;
    }

    const errors: Record<string, string> = {};
    if (!form.registration_number.trim()) errors.registration_number = "Registration number is required";
    if (!form.name_model.trim()) errors.name_model = "Model is required";
    if (!form.type.trim()) errors.type = "Type is required";
    if (!form.region.trim()) errors.region = "Region is required";
    if (Number(form.max_load_capacity_kg) <= 0) errors.max_load_capacity_kg = "Capacity must be > 0";
    if (Number(form.acquisition_cost) <= 0) errors.acquisition_cost = "Acquisition cost must be > 0";
    if (Number(form.rate_per_km) < 0) errors.rate_per_km = "Rate per km must be >= 0";

    if (Object.keys(errors).length > 0) {
      setFieldErrors(errors);
      return;
    }

    setIsSaving(true);
    let result;
    if (selectedVehicle && selectedVehicle.id === selectedId) {
      result = await updateVehicle(selectedId, {
        ...form,
        max_load_capacity_kg: Number(form.max_load_capacity_kg),
        initial_odometer_km: Number(form.initial_odometer_km),
        acquisition_cost: Number(form.acquisition_cost),
        rate_per_km: Number(form.rate_per_km),
      });
    } else {
      result = await createVehicle({
        ...form,
        max_load_capacity_kg: Number(form.max_load_capacity_kg),
        initial_odometer_km: Number(form.initial_odometer_km),
        acquisition_cost: Number(form.acquisition_cost),
        rate_per_km: Number(form.rate_per_km),
      });
    }
    
    setIsSaving(false);
    if (!result.ok) {
      setFormError(result.error ?? "Unable to save vehicle.");
    } else {
      alert("Vehicle saved successfully.");
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Fleet Registry"
        description="Vehicles are managed against the schema fields only. Current odometer is computed at read time, and retired/in-shop vehicles are clearly separated."
        actions={
          editable ? (
            <Button className="rounded-2xl bg-[#7d5c6d] px-5 py-2.5 font-semibold text-white hover:bg-[#5b4456] disabled:opacity-50" onClick={onSave} disabled={isSaving}>
              {isSaving ? "Saving..." : "Save vehicle"}
            </Button>
          ) : (
            <span className="rounded-2xl bg-slate-100 px-4 py-2 text-sm font-semibold text-muted" title="View-only for your role">View only</span>
          )
        }
      />

      <div className="grid gap-6 xl:grid-cols-[1.3fr_0.7fr]">
        <SectionCard title="Vehicle list" subtitle="Select a record to edit or inspect. The mock data mirrors the table shape from the schema.">
          <div className="overflow-auto rounded-2xl border border-border transitops-scrollbar">
            <table className="min-w-full divide-y divide-border text-left text-sm">
              <thead className="bg-slate-50 text-xs uppercase tracking-[0.16em] text-muted">
                <tr>
                  <th className="px-4 py-3">Registration</th>
                  <th className="px-4 py-3">Model</th>
                  <th className="px-4 py-3">Region</th>
                  <th className="px-4 py-3">Odometer</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border bg-white">
                {state.vehicles?.map((vehicle) => (
                  <tr key={vehicle.id} className={vehicle.id === selectedId ? "bg-[#f5f3ff]" : "hover:bg-slate-50/80"}>
                    <td className="px-4 py-3">
                      <button type="button" onClick={() => syncForm(vehicle.id)} className="text-left font-semibold text-foreground hover:text-[#7d5c6d]">
                        {vehicle.registration_number}
                      </button>
                    </td>
                    <td className="px-4 py-3 text-muted">{vehicle.name_model}</td>
                    <td className="px-4 py-3 text-muted">{vehicle.region}</td>
                    <td className="px-4 py-3 text-muted">{formatNumber(getCurrentOdometer(vehicle, state.trips))} km</td>
                    <td className="px-4 py-3"><StatusBadge label={vehicle.status} /></td>
                    <td className="px-4 py-3">
                      <button
                        type="button"
                        onClick={() => onRetire(vehicle.id)}
                        disabled={!editable || retiringId === vehicle.id || vehicle.status === "Retired"}
                        title={!editable ? "View-only for your role" : ""}
                        className="inline-flex items-center gap-2 rounded-2xl border border-border px-3 py-2 text-xs font-semibold text-muted disabled:cursor-not-allowed disabled:opacity-40"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                        {retiringId === vehicle.id ? "Retiring..." : vehicle.status === "Retired" ? "Retired" : "Retire"}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </SectionCard>

        <SectionCard title="Vehicle form" subtitle="Acquisition cost and rate per km stay manual. Current odometer stays read-only.">
          <div className="space-y-3">
            {formError ? <div className="rounded-2xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">{formError}</div> : null}
            {[
              ["registration_number", "Registration number"],
              ["name_model", "Model"],
              ["type", "Type"],
              ["region", "Region"],
            ].map(([key, label]) => (
              <label key={key} className="space-y-1.5 text-sm block">
                <span className="text-muted">{label}</span>
                <input
                  value={(form as Record<string, string | number>)[key] as string}
                  onChange={(event) => handleChange(key, event.target.value)}
                  disabled={!editable}
                  title={!editable ? "View-only for your role" : ""}
                  className={`h-11 w-full rounded-2xl border ${fieldErrors[key] ? 'border-rose-400' : 'border-border'} bg-white px-3 outline-none disabled:bg-slate-50`}
                />
                {fieldErrors[key] && <span className="text-xs text-rose-500 mt-1 block">{fieldErrors[key]}</span>}
              </label>
            ))}

            <div className="grid gap-3 sm:grid-cols-2">
              {[
                ["max_load_capacity_kg", "Max load (kg)"],
                ["initial_odometer_km", "Initial odometer"],
                ["acquisition_cost", "Acquisition cost"],
                ["rate_per_km", "Rate per km"],
              ].map(([key, label]) => (
                <label key={key} className="space-y-1.5 text-sm block">
                  <span className="text-muted">{label}</span>
                  <input
                    type="number"
                    value={String((form as Record<string, string | number>)[key])}
                    onChange={(event) => handleChange(key, Number(event.target.value))}
                    disabled={!editable}
                    title={!editable ? "View-only for your role" : ""}
                    className={`h-11 w-full rounded-2xl border ${fieldErrors[key] ? 'border-rose-400' : 'border-border'} bg-white px-3 outline-none disabled:bg-slate-50`}
                  />
                  {fieldErrors[key] && <span className="text-xs text-rose-500 mt-1 block">{fieldErrors[key]}</span>}
                </label>
              ))}
            </div>

            <label className="space-y-1.5 text-sm block">
              <span className="text-muted">Status</span>
              <select
                value={form.status}
                onChange={(event) => handleChange("status", event.target.value)}
                disabled={!editable}
                title={!editable ? "View-only for your role" : ""}
                className="h-11 w-full rounded-2xl border border-border bg-white px-3 outline-none disabled:bg-slate-50"
              >
                <option>Available</option>
                <option>On Trip</option>
                <option>In Shop</option>
                <option>Retired</option>
              </select>
            </label>

            <div className="rounded-2xl bg-slate-50 p-4 text-sm text-muted">
              Current odometer: <span className="font-semibold text-foreground">{selectedVehicle ? formatNumber(getCurrentOdometer(selectedVehicle, state.trips)) : "0"} km</span>
              <div className="mt-1">Acquisition cost: {selectedVehicle ? formatCurrency(selectedVehicle.acquisition_cost) : "—"}</div>
            </div>

            {editable ? (
              <div className="flex items-center gap-3">
                <Button type="button" onClick={onSave} disabled={isSaving} className="rounded-2xl bg-[#7d5c6d] px-5 py-2.5 font-semibold text-white hover:bg-[#5b4456] disabled:opacity-50">
                  {isSaving ? "Saving..." : "Save changes"}
                </Button>
                <button type="button" onClick={() => { setFormError(""); setFieldErrors({}); }} className="rounded-2xl border border-border px-5 py-2.5 text-sm font-semibold text-muted">
                  Clear errors
                </button>
              </div>
            ) : null}
          </div>
        </SectionCard>
      </div>
    </div>
  );
}
