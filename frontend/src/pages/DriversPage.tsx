import { useEffect, useMemo, useState } from "react";
import { Button } from "@/components/ui/button";
import { PageHeader, SectionCard } from "@/components/AppShell";
import { StatusBadge } from "@/components/StatusBadge";
import { useAuth } from "@/context/AuthContext";
import { useTransitOps } from "@/context/TransitOpsContext";
import { formatDate, formatNumber, getDriverCompletionRatio } from "@/lib/transitops";

export function DriversPage() {
  const { state, createDriver, updateDriver, refreshDrivers } = useTransitOps();

  useEffect(() => {
    void refreshDrivers();
  }, [refreshDrivers]);
  const { canEdit } = useAuth();
  const editable = canEdit("Drivers");
  const [selectedId, setSelectedId] = useState<number>(state.drivers[0]?.id ?? 0);
  const selectedDriver = useMemo(() => state.drivers?.find((driver) => driver.id === selectedId) ?? state.drivers?.[0], [selectedId, state.drivers]);
  
  const [formError, setFormError] = useState("");
  const [isSaving, setIsSaving] = useState(false);

  const [form, setForm] = useState(() => ({
    name: selectedDriver?.name ?? "",
    license_number: selectedDriver?.license_number ?? "",
    license_category: selectedDriver?.license_category ?? "",
    license_expiry_date: selectedDriver?.license_expiry_date ?? "",
    contact_number: selectedDriver?.contact_number ?? "",
    safety_score: selectedDriver?.safety_score ?? 0,
    status: selectedDriver?.status ?? "Available",
  }));

  const handleChange = (key: string, value: string | number) => {
    setForm((current) => ({ ...current, [key]: value }));
    setFormError("");
  };

  const syncForm = (driverId: number) => {
    const driver = state.drivers?.find((item) => item.id === driverId);
    if (!driver) {
      return;
    }

    setSelectedId(driverId);
    setForm({
      name: driver.name,
      license_number: driver.license_number,
      license_category: driver.license_category,
      license_expiry_date: driver.license_expiry_date,
      contact_number: driver.contact_number,
      safety_score: driver.safety_score,
      status: driver.status,
    });
    setFormError("");
  };

  const saveDriver = async () => {
    setFormError("");
    if (!editable) {
      return;
    }

    if (!form.name.trim()) {
      setFormError("Name is required.");
      return;
    }
    if (!form.license_number.trim()) {
      setFormError("License number is required.");
      return;
    }
    if (!form.license_category.trim()) {
      setFormError("License category is required.");
      return;
    }
    if (!form.contact_number.trim()) {
      setFormError("Contact number is required.");
      return;
    }
    if (!form.license_expiry_date.trim()) {
      setFormError("License expiry date is required.");
      return;
    }
    if (Number(form.safety_score) < 0 || Number(form.safety_score) > 100) {
      setFormError("Safety score must be between 0 and 100.");
      return;
    }

    setIsSaving(true);
    let result;
    if (selectedDriver && selectedDriver.id === selectedId) {
      result = await updateDriver(selectedId, { ...form, safety_score: Number(form.safety_score) });
    } else {
      result = await createDriver({ ...form, safety_score: Number(form.safety_score) });
    }
    setIsSaving(false);
    
    if (!result.ok) {
      setFormError(result.error ?? "Unable to save driver.");
    } else {
      alert("Driver saved successfully.");
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Driver Management"
        description="Drivers are master records, not login users. Their trip completion rate is computed live from the assigned trips."
        actions={
          editable ? (
            <Button onClick={saveDriver} disabled={isSaving} className="rounded-2xl bg-[#7d5c6d] px-5 py-2.5 font-semibold text-white hover:bg-[#5b4456] disabled:opacity-50">
              {isSaving ? "Saving..." : "Save driver"}
            </Button>
          ) : (
            <span className="rounded-2xl bg-slate-100 px-4 py-2 text-sm font-semibold text-muted" title="View-only for your role">View only</span>
          )
        }
      />

      <div className="grid gap-6 xl:grid-cols-[1.3fr_0.7fr]">
        <SectionCard title="Drivers" subtitle="Completion rate is a live percentage based on assigned trips." >
          <div className="overflow-auto rounded-2xl border border-border transitops-scrollbar">
            <table className="min-w-full divide-y divide-border text-left text-sm">
              <thead className="bg-slate-50 text-xs uppercase tracking-[0.16em] text-muted">
                <tr>
                  <th className="px-4 py-3">Driver</th>
                  <th className="px-4 py-3">License</th>
                  <th className="px-4 py-3">Expiry</th>
                  <th className="px-4 py-3">Completion</th>
                  <th className="px-4 py-3">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border bg-white">
                {state.drivers?.map((driver) => (
                  <tr key={driver.id} className={driver.id === selectedId ? "bg-[#f5f3ff]" : "hover:bg-slate-50/80"}>
                    <td className="px-4 py-3">
                      <button type="button" onClick={() => syncForm(driver.id)} className="text-left font-semibold text-foreground hover:text-[#7d5c6d]">{driver.name}</button>
                      <div className="text-xs text-muted">{driver.license_category}</div>
                    </td>
                    <td className="px-4 py-3 text-muted">{driver.license_number}</td>
                    <td className="px-4 py-3 text-muted">{formatDate(driver.license_expiry_date)}</td>
                    <td className="px-4 py-3 text-muted">{Math.round(getDriverCompletionRatio(driver.id, state.trips) * 100)}%</td>
                    <td className="px-4 py-3"><StatusBadge label={driver.status} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </SectionCard>

        <SectionCard title="Driver form" subtitle="No login fields, no portal, no extra attributes beyond the schema.">
          <div className="space-y-3">
            {formError ? <div className="rounded-2xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">{formError}</div> : null}
            {[
              ["name", "Name"],
              ["license_number", "License number"],
              ["license_category", "License category"],
              ["license_expiry_date", "License expiry date"],
              ["contact_number", "Contact number"],
            ].map(([key, label]) => (
              <label key={key} className="space-y-1.5 text-sm block">
                <span className="text-muted">{label}</span>
                <input
                  value={(form as Record<string, string | number>)[key] as string}
                  onChange={(event) => handleChange(key, event.target.value)}
                  disabled={!editable}
                  title={!editable ? "View-only for your role" : ""}
                  className="h-11 w-full rounded-2xl border border-border bg-white px-3 outline-none disabled:bg-slate-50"
                />
              </label>
            ))}

            <div className="grid gap-3 sm:grid-cols-2">
              <label className="space-y-1.5 text-sm block">
                <span className="text-muted">Safety score</span>
                <input 
                  type="number" 
                  value={String(form.safety_score)} 
                  onChange={(event) => handleChange("safety_score", Number(event.target.value))} 
                  disabled={!editable} 
                  title={!editable ? "View-only for your role" : ""}
                  className="h-11 w-full rounded-2xl border border-border bg-white px-3 outline-none disabled:bg-slate-50" 
                />
              </label>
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
                  <option>Off Duty</option>
                  <option>Suspended</option>
                </select>
              </label>
            </div>

            <div className="rounded-2xl bg-slate-50 p-4 text-sm text-muted">
              Completion: <span className="font-semibold text-foreground">{Math.round(getDriverCompletionRatio(selectedDriver?.id ?? 0, state.trips) * 100)}%</span>
              <div className="mt-1">Status changes are driven by trip/maintenance actions, not driver login.</div>
            </div>

            {editable ? <Button type="button" onClick={saveDriver} disabled={isSaving} className="rounded-2xl bg-[#7d5c6d] px-5 py-2.5 font-semibold text-white hover:bg-[#5b4456] disabled:opacity-50">Save changes</Button> : null}
          </div>
        </SectionCard>
      </div>
    </div>
  );
}
