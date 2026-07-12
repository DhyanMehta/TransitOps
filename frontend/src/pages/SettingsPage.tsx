import { useState, useEffect } from "react";
import { Button } from "@/components/ui/button";
import { PageHeader, SectionCard } from "@/components/AppShell";
import { useAuth } from "@/context/AuthContext";
import { useTransitOps } from "@/context/TransitOpsContext";

export function SettingsPage() {
  const { state, updateSettings, refreshAll } = useTransitOps();

  useEffect(() => {
    void refreshAll();
  }, [refreshAll]);
  const { canEdit } = useAuth();
  const editable = canEdit("Settings");
  const settings = state.settings[0];

  const [formError, setFormError] = useState("");
  const [isSaving, setIsSaving] = useState(false);

  const [form, setForm] = useState({
    depot_name: "",
    currency: "",
    distance_unit: "",
  });

  useEffect(() => {
    if (settings) {
      setForm({
        depot_name: settings.depot_name,
        currency: settings.currency,
        distance_unit: settings.distance_unit,
      });
    }
  }, [settings]);

  const handleChange = (key: string, value: string) => {
    setForm((prev) => ({ ...prev, [key]: value }));
    setFormError("");
  };

  const onSave = async () => {
    setFormError("");
    if (!editable) return;
    
    if (!form.depot_name.trim()) {
      setFormError("Depot name is required.");
      return;
    }
    if (!form.currency.trim()) {
      setFormError("Currency is required.");
      return;
    }
    if (!form.distance_unit.trim()) {
      setFormError("Distance unit is required.");
      return;
    }

    setIsSaving(true);
    const result = await updateSettings(form);
    setIsSaving(false);

    if (!result.ok) {
      setFormError(result.error ?? "Failed to save settings.");
    } else {
      alert("Settings saved successfully.");
    }
  };

  if (!settings) return null;

  return (
    <div className="space-y-6">
      <PageHeader 
        title="Settings" 
        description="Depot configuration and system-wide preferences." 
        actions={
          editable ? (
            <Button className="rounded-2xl bg-[#7d5c6d] px-5 py-2.5 font-semibold text-white hover:bg-[#5b4456] disabled:opacity-50" disabled={isSaving} onClick={onSave}>
              {isSaving ? "Saving..." : "Save settings"}
            </Button>
          ) : (
            <span className="rounded-2xl bg-slate-100 px-4 py-2 text-sm font-semibold text-muted" title="View-only for your role">View only</span>
          )
        }
      />
      <SectionCard title="Depot configuration" subtitle="These controls are managed by authorized roles.">
        <div className="space-y-4">
          {formError ? <div className="rounded-2xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">{formError}</div> : null}
          <div className="grid gap-4 md:grid-cols-2">
            <label className="space-y-1.5 text-sm block">
              <span className="text-muted">Depot name</span>
              <input 
                value={form.depot_name} 
                onChange={(e) => handleChange("depot_name", e.target.value)}
                disabled={!editable} 
                title={!editable ? "View-only for your role" : ""}
                className="h-11 w-full rounded-2xl border border-border bg-white px-3 outline-none disabled:bg-slate-50" 
              />
            </label>
            <label className="space-y-1.5 text-sm block">
              <span className="text-muted">Currency</span>
              <input 
                value={form.currency} 
                onChange={(e) => handleChange("currency", e.target.value)}
                disabled={!editable} 
                title={!editable ? "View-only for your role" : ""}
                className="h-11 w-full rounded-2xl border border-border bg-white px-3 outline-none disabled:bg-slate-50" 
              />
            </label>
            <label className="space-y-1.5 text-sm block">
              <span className="text-muted">Distance unit</span>
              <select
                value={form.distance_unit}
                onChange={(e) => handleChange("distance_unit", e.target.value)}
                disabled={!editable}
                title={!editable ? "View-only for your role" : ""}
                className="h-11 w-full rounded-2xl border border-border bg-white px-3 outline-none disabled:bg-slate-50"
              >
                <option value="km">km</option>
                <option value="mi">mi</option>
              </select>
            </label>
            <label className="space-y-1.5 text-sm block">
              <span className="text-muted">Updated at</span>
              <input 
                value={settings.updated_at} 
                disabled 
                className="h-11 w-full rounded-2xl border border-border bg-slate-50 px-3 outline-none" 
              />
            </label>
          </div>
          {editable ? (
            <Button type="button" onClick={onSave} disabled={isSaving} className="rounded-2xl bg-[#7d5c6d] px-5 py-2.5 font-semibold text-white hover:bg-[#5b4456] disabled:opacity-50">
              Save changes
            </Button>
          ) : null}
        </div>
      </SectionCard>
    </div>
  );
}
