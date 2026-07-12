import { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { PageHeader, SectionCard } from "@/components/AppShell";
import { StatusBadge } from "@/components/StatusBadge";
import { useAuth } from "@/context/AuthContext";
import { useTransitOps } from "@/context/TransitOpsContext";
import { formatCurrency } from "@/lib/transitops";

export function FuelExpensesPage() {
  const { state, createFuelLog, createExpense, refreshFuelLogs, refreshExpenses, refreshVehicles, refreshTrips } = useTransitOps();

  useEffect(() => {
    void refreshFuelLogs();
    void refreshExpenses();
    void refreshVehicles();
    void refreshTrips();
  }, [refreshFuelLogs, refreshExpenses, refreshVehicles, refreshTrips]);
  const { canEdit } = useAuth();
  const editable = canEdit("FuelExpenses");
  const [fuelForm, setFuelForm] = useState({ vehicle_id: state.vehicles[0]?.id ?? 0, trip_id: 0, liters: 0, cost: 0 });
  const [expenseForm, setExpenseForm] = useState({ vehicle_id: state.vehicles[0]?.id ?? 0, trip_id: 0, type: "Toll" as const, amount: 0, description: "" });

  const [fuelError, setFuelError] = useState("");
  const [expenseError, setExpenseError] = useState("");
  const [isSavingFuel, setIsSavingFuel] = useState(false);
  const [isSavingExpense, setIsSavingExpense] = useState(false);

  const handleFuelChange = (key: string, value: string | number) => {
    setFuelForm((current) => ({ ...current, [key]: value }));
    setFuelError("");
  };

  const handleExpenseChange = (key: string, value: string | number) => {
    setExpenseForm((current) => ({ ...current, [key]: value }));
    setExpenseError("");
  };

  const saveFuel = async () => {
    setFuelError("");
    if (!editable) return;
    
    if (fuelForm.vehicle_id <= 0) {
      setFuelError("Please select a valid vehicle.");
      return;
    }
    if (Number(fuelForm.liters) <= 0) {
      setFuelError("Liters must be greater than 0.");
      return;
    }
    if (Number(fuelForm.cost) <= 0) {
      setFuelError("Cost must be greater than 0.");
      return;
    }

    setIsSavingFuel(true);
    const result = await createFuelLog({ vehicle_id: fuelForm.vehicle_id, trip_id: fuelForm.trip_id || null, liters: Number(fuelForm.liters), cost: Number(fuelForm.cost) });
    setIsSavingFuel(false);
    
    if (!result.ok) {
      setFuelError(result.error ?? "Failed to log fuel.");
    } else {
      setFuelForm({ vehicle_id: state.vehicles[0]?.id ?? 0, trip_id: 0, liters: 0, cost: 0 });
      alert("Fuel logged successfully.");
    }
  };

  const saveExpense = async () => {
    setExpenseError("");
    if (!editable) return;
    
    if (expenseForm.vehicle_id <= 0) {
      setExpenseError("Please select a valid vehicle.");
      return;
    }
    if (Number(expenseForm.amount) <= 0) {
      setExpenseError("Amount must be greater than 0.");
      return;
    }
    if (!expenseForm.description.trim()) {
      setExpenseError("Description is required.");
      return;
    }

    setIsSavingExpense(true);
    const result = await createExpense({ vehicle_id: expenseForm.vehicle_id, trip_id: expenseForm.trip_id || null, type: expenseForm.type, amount: Number(expenseForm.amount), description: expenseForm.description, expense_date: new Date().toISOString().slice(0, 10) });
    setIsSavingExpense(false);

    if (!result.ok) {
      setExpenseError(result.error ?? "Failed to add expense.");
    } else {
      setExpenseForm({ vehicle_id: state.vehicles[0]?.id ?? 0, trip_id: 0, type: "Toll", amount: 0, description: "" });
      alert("Expense added successfully.");
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader title="Fuel & Expenses" description="Fuel logs and non-fuel expenses stay separate, with schema-shaped fields only." />
      <div className="grid gap-6 xl:grid-cols-2">
        <SectionCard title="Fuel log" subtitle="Fuel cost is recorded here and on trip completion in this mock build.">
          <div className="space-y-3">
            {fuelError ? <div className="rounded-2xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">{fuelError}</div> : null}
            <label className="space-y-1.5 text-sm block">
              <span className="text-muted">Vehicle</span>
              <select value={fuelForm.vehicle_id} onChange={(event) => handleFuelChange("vehicle_id", Number(event.target.value))} disabled={!editable} title={!editable ? "View-only for your role" : ""} className="h-11 w-full rounded-2xl border border-border bg-white px-3 outline-none disabled:bg-slate-50">
                {state.vehicles?.map((vehicle) => <option key={vehicle.id} value={vehicle.id}>{vehicle.registration_number}</option>)}
              </select>
            </label>
            <label className="space-y-1.5 text-sm block">
              <span className="text-muted">Trip</span>
              <select value={fuelForm.trip_id} onChange={(event) => handleFuelChange("trip_id", Number(event.target.value))} disabled={!editable} title={!editable ? "View-only for your role" : ""} className="h-11 w-full rounded-2xl border border-border bg-white px-3 outline-none disabled:bg-slate-50">
                <option value={0}>Standalone fuel log</option>
                {state.trips?.map((trip) => <option key={trip.id} value={trip.id}>{trip.trip_code}</option>)}
              </select>
            </label>
            <label className="space-y-1.5 text-sm block">
              <span className="text-muted">Liters</span>
              <input type="number" value={String(fuelForm.liters)} onChange={(event) => handleFuelChange("liters", Number(event.target.value))} disabled={!editable} title={!editable ? "View-only for your role" : ""} className="h-11 w-full rounded-2xl border border-border bg-white px-3 outline-none disabled:bg-slate-50" />
            </label>
            <label className="space-y-1.5 text-sm block">
              <span className="text-muted">Cost</span>
              <input type="number" value={String(fuelForm.cost)} onChange={(event) => handleFuelChange("cost", Number(event.target.value))} disabled={!editable} title={!editable ? "View-only for your role" : ""} className="h-11 w-full rounded-2xl border border-border bg-white px-3 outline-none disabled:bg-slate-50" />
            </label>
            {editable ? <Button type="button" onClick={saveFuel} disabled={isSavingFuel} className="rounded-2xl bg-[#7d5c6d] px-5 py-2.5 font-semibold text-white hover:bg-[#5b4456] disabled:opacity-50">{isSavingFuel ? "Logging..." : "Log fuel"}</Button> : null}
          </div>
        </SectionCard>

        <SectionCard title="Expense log" subtitle="Toll and Other are the only allowed types.">
          <div className="space-y-3">
            {expenseError ? <div className="rounded-2xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">{expenseError}</div> : null}
            <label className="space-y-1.5 text-sm block">
              <span className="text-muted">Vehicle</span>
              <select value={expenseForm.vehicle_id} onChange={(event) => handleExpenseChange("vehicle_id", Number(event.target.value))} disabled={!editable} title={!editable ? "View-only for your role" : ""} className="h-11 w-full rounded-2xl border border-border bg-white px-3 outline-none disabled:bg-slate-50">
                {state.vehicles?.map((vehicle) => <option key={vehicle.id} value={vehicle.id}>{vehicle.registration_number}</option>)}
              </select>
            </label>
            <label className="space-y-1.5 text-sm block">
              <span className="text-muted">Trip</span>
              <select value={expenseForm.trip_id} onChange={(event) => handleExpenseChange("trip_id", Number(event.target.value))} disabled={!editable} title={!editable ? "View-only for your role" : ""} className="h-11 w-full rounded-2xl border border-border bg-white px-3 outline-none disabled:bg-slate-50">
                <option value={0}>No trip link</option>
                {state.trips?.map((trip) => <option key={trip.id} value={trip.id}>{trip.trip_code}</option>)}
              </select>
            </label>
            <label className="space-y-1.5 text-sm block">
              <span className="text-muted">Type</span>
              <select value={expenseForm.type} onChange={(event) => handleExpenseChange("type", event.target.value)} disabled={!editable} title={!editable ? "View-only for your role" : ""} className="h-11 w-full rounded-2xl border border-border bg-white px-3 outline-none disabled:bg-slate-50">
                <option>Toll</option>
                <option>Other</option>
              </select>
            </label>
            <label className="space-y-1.5 text-sm block">
              <span className="text-muted">Amount</span>
              <input type="number" value={String(expenseForm.amount)} onChange={(event) => handleExpenseChange("amount", Number(event.target.value))} disabled={!editable} title={!editable ? "View-only for your role" : ""} className="h-11 w-full rounded-2xl border border-border bg-white px-3 outline-none disabled:bg-slate-50" />
            </label>
            <label className="space-y-1.5 text-sm block">
              <span className="text-muted">Description</span>
              <input value={expenseForm.description} onChange={(event) => handleExpenseChange("description", event.target.value)} disabled={!editable} title={!editable ? "View-only for your role" : ""} className="h-11 w-full rounded-2xl border border-border bg-white px-3 outline-none disabled:bg-slate-50" />
            </label>
            {editable ? <Button type="button" onClick={saveExpense} disabled={isSavingExpense} className="rounded-2xl bg-[#7d5c6d] px-5 py-2.5 font-semibold text-white hover:bg-[#5b4456] disabled:opacity-50">{isSavingExpense ? "Adding..." : "Add expense"}</Button> : null}
          </div>
        </SectionCard>
      </div>

      <div className="grid gap-6 xl:grid-cols-2">
        <SectionCard title="Fuel logs" subtitle="Operational cost calculations pull from these rows.">
          <div className="space-y-3">
            {state.fuel_logs?.map((log) => (
              <div key={log.id} className="flex items-center justify-between rounded-2xl border border-border bg-slate-50 px-4 py-3 text-sm">
                <div>
                  <div className="font-semibold text-foreground">Vehicle #{log.vehicle_id}</div>
                  <div className="text-muted">Trip {log.trip_id ?? "standalone"}</div>
                </div>
                <div className="text-right">
                  <div className="font-semibold text-foreground">{formatCurrency(log.cost)}</div>
                  <div className="text-muted">{log.liters} L</div>
                </div>
              </div>
            ))}
          </div>
        </SectionCard>

        <SectionCard title="Expenses" subtitle="Only Toll or Other entries are supported.">
          <div className="space-y-3">
            {state.expenses?.map((expense) => (
              <div key={expense.id} className="flex items-center justify-between rounded-2xl border border-border bg-slate-50 px-4 py-3 text-sm">
                <div>
                  <div className="font-semibold text-foreground">{expense.description}</div>
                  <div className="text-muted">Vehicle #{expense.vehicle_id}</div>
                </div>
                <div className="flex items-center gap-3">
                  <StatusBadge label={expense.type} />
                  <div className="font-semibold text-foreground">{formatCurrency(expense.amount)}</div>
                </div>
              </div>
            ))}
          </div>
        </SectionCard>
      </div>
    </div>
  );
}
