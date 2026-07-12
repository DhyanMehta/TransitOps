import { useEffect, useMemo, useState } from "react";
import { Button } from "@/components/ui/button";
import { PageHeader, SectionCard } from "@/components/AppShell";
import { StatusBadge } from "@/components/StatusBadge";
import { useAuth } from "@/context/AuthContext";
import { useTransitOps } from "@/context/TransitOpsContext";
import { formatCurrency } from "@/lib/transitops";

export function MaintenancePage() {
  const { state, createMaintenance, closeMaintenance, refreshMaintenance, refreshVehicles } = useTransitOps();

  useEffect(() => {
    void refreshMaintenance();
    void refreshVehicles();
  }, [refreshMaintenance, refreshVehicles]);
  const { canEdit } = useAuth();
  const editable = canEdit("Maintenance");
  const [form, setForm] = useState({ vehicleId: state.vehicles?.find((vehicle) => vehicle.status === "Available")?.id ?? 0, service_type: "", description: "", cost: 0 });
  const availableVehicles = useMemo(() => state.vehicles?.filter((vehicle) => vehicle.status === "Available") || [], [state.vehicles]);

  const [formError, setFormError] = useState("");
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const [isSaving, setIsSaving] = useState(false);
  const [closingId, setClosingId] = useState<number | null>(null);

  const handleChange = (key: string, value: string | number) => {
    setForm((current) => ({ ...current, [key]: value }));
    setFormError("");
    setFieldErrors((prev) => ({ ...prev, [key]: "" }));
  };

  const save = async () => {
    setFormError("");
    setFieldErrors({});

    if (!editable) {
      return;
    }

    const errors: Record<string, string> = {};
    if (form.vehicleId <= 0) errors.vehicleId = "Vehicle is required";
    if (!form.service_type.trim()) errors.service_type = "Service type is required";
    if (!form.description.trim()) errors.description = "Description is required";
    if (Number(form.cost) <= 0) errors.cost = "Cost must be > 0";

    if (Object.keys(errors).length > 0) {
      setFieldErrors(errors);
      return;
    }

    setIsSaving(true);
    const result = await createMaintenance({ ...form, cost: Number(form.cost) });
    setIsSaving(false);

    if (!result.ok) {
      setFormError(result.error ?? "Unable to log service record.");
    } else {
      setForm({ vehicleId: 0, service_type: "", description: "", cost: 0 });
      alert("Service record logged successfully.");
    }
  };

  const onCloseMaintenance = async (id: number) => {
    if (!editable) return;
    if (!window.confirm("Close this maintenance record?")) return;

    setClosingId(id);
    const result = await closeMaintenance(id);
    setClosingId(null);

    if (result.ok) {
      alert("Maintenance record closed successfully.");
    } else {
      alert(result.error ?? "Failed to close maintenance record.");
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader title="Maintenance" description="Maintenance intake moves a vehicle to In Shop, and closing the log returns it to Available unless the edge case is blocked." />
      <div className="grid gap-6 xl:grid-cols-[0.7fr_1.3fr]">
        <SectionCard title="Create maintenance" subtitle="Only available vehicles appear here.">
          <div className="space-y-3">
            {formError ? <div className="rounded-2xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">{formError}</div> : null}
            
            <label className="space-y-1.5 text-sm block">
              <span className="text-muted">Vehicle</span>
              <select 
                value={form.vehicleId} 
                onChange={(event) => handleChange("vehicleId", Number(event.target.value))} 
                disabled={!editable} 
                title={!editable ? "View-only for your role" : ""}
                className={`h-11 w-full rounded-2xl border ${fieldErrors.vehicleId ? 'border-rose-400' : 'border-border'} bg-white px-3 outline-none disabled:bg-slate-50`}
              >
                <option value={0}>Select vehicle</option>
                {availableVehicles?.map((vehicle) => <option key={vehicle.id} value={vehicle.id}>{vehicle.registration_number} - {vehicle.name_model}</option>)}
              </select>
              {fieldErrors.vehicleId && <span className="text-xs text-rose-500 mt-1 block">{fieldErrors.vehicleId}</span>}
            </label>
            
            <label className="space-y-1.5 text-sm block">
              <span className="text-muted">Service type</span>
              <input 
                value={form.service_type} 
                onChange={(event) => handleChange("service_type", event.target.value)} 
                disabled={!editable} 
                title={!editable ? "View-only for your role" : ""}
                className={`h-11 w-full rounded-2xl border ${fieldErrors.service_type ? 'border-rose-400' : 'border-border'} bg-white px-3 outline-none disabled:bg-slate-50`} 
              />
              {fieldErrors.service_type && <span className="text-xs text-rose-500 mt-1 block">{fieldErrors.service_type}</span>}
            </label>
            
            <label className="space-y-1.5 text-sm block">
              <span className="text-muted">Description</span>
              <textarea 
                value={form.description} 
                onChange={(event) => handleChange("description", event.target.value)} 
                disabled={!editable} 
                title={!editable ? "View-only for your role" : ""}
                rows={4} 
                className={`w-full rounded-2xl border ${fieldErrors.description ? 'border-rose-400' : 'border-border'} bg-white px-3 py-2 outline-none disabled:bg-slate-50`} 
              />
              {fieldErrors.description && <span className="text-xs text-rose-500 mt-1 block">{fieldErrors.description}</span>}
            </label>
            
            <label className="space-y-1.5 text-sm block">
              <span className="text-muted">Cost</span>
              <input 
                type="number" 
                value={String(form.cost)} 
                onChange={(event) => handleChange("cost", Number(event.target.value))} 
                disabled={!editable} 
                title={!editable ? "View-only for your role" : ""}
                className={`h-11 w-full rounded-2xl border ${fieldErrors.cost ? 'border-rose-400' : 'border-border'} bg-white px-3 outline-none disabled:bg-slate-50`} 
              />
              {fieldErrors.cost && <span className="text-xs text-rose-500 mt-1 block">{fieldErrors.cost}</span>}
            </label>
            
            {editable ? (
              <Button type="button" onClick={save} disabled={isSaving} className="rounded-2xl bg-[#7d5c6d] px-5 py-2.5 font-semibold text-white hover:bg-[#5b4456] disabled:opacity-50">
                {isSaving ? "Sending..." : "Send to shop"}
              </Button>
            ) : null}
          </div>
        </SectionCard>

        <SectionCard title="Maintenance logs" subtitle="Closing a maintenance record flips the vehicle back to Available unless it is retired.">
          <div className="overflow-auto rounded-2xl border border-border transitops-scrollbar">
            <table className="min-w-full divide-y divide-border text-left text-sm">
              <thead className="bg-slate-50 text-xs uppercase tracking-[0.16em] text-muted">
                <tr>
                  <th className="px-4 py-3">Vehicle</th>
                  <th className="px-4 py-3">Service</th>
                  <th className="px-4 py-3">Cost</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border bg-white">
                {state.maintenance_logs?.map((maintenance) => {
                  const vehicle = state.vehicles?.find((item) => item.id === maintenance.vehicle_id);
                  const isClosingThis = closingId === maintenance.id;
                  return (
                    <tr key={maintenance.id}>
                      <td className="px-4 py-3 font-semibold text-foreground">{vehicle?.registration_number ?? maintenance.vehicle_id}</td>
                      <td className="px-4 py-3 text-muted">{maintenance.service_type}</td>
                      <td className="px-4 py-3 text-muted">{formatCurrency(maintenance.cost)}</td>
                      <td className="px-4 py-3"><StatusBadge label={maintenance.status} /></td>
                      <td className="px-4 py-3">
                        <button 
                          type="button" 
                          onClick={() => onCloseMaintenance(maintenance.id)} 
                          disabled={!editable || maintenance.status !== "In Shop" || isClosingThis} 
                          title={!editable ? "View-only for your role" : ""}
                          className="rounded-2xl border border-border px-3 py-2 text-xs font-semibold text-muted disabled:cursor-not-allowed disabled:opacity-40"
                        >
                          {isClosingThis ? "Closing..." : "Close"}
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </SectionCard>
      </div>
    </div>
  );
}
