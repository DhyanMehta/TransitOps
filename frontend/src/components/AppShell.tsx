import {
  BarChart3,
  Bell,
  ChevronRight,
  ClipboardList,
  Fuel,
  LayoutDashboard,
  LogOut,
  Settings,
  Truck,
  Users2,
  Wrench,
} from "lucide-react";
import { type ComponentType, type ReactNode } from "react";
import { NavLink, Navigate } from "react-router-dom";
import { useAuth } from "@/context/AuthContext";
import { MODULES, getPrimaryModuleRoute, type ModuleName } from "@/lib/transitops";
import { cn } from "@/lib/utils";

const ICONS: Record<ModuleName, ComponentType<{ className?: string }>> = {
  Dashboard: LayoutDashboard,
  Fleet: Truck,
  Drivers: Users2,
  Trips: ClipboardList,
  Maintenance: Wrench,
  FuelExpenses: Fuel,
  Analytics: BarChart3,
  Settings: Settings,
};

export function AppShell({ children }: { children: ReactNode }) {
  const { user, logout, canView } = useAuth();

  return (
    <div className="min-h-screen bg-background text-foreground">
      <aside className="fixed inset-y-0 left-0 z-30 flex w-72 flex-col overflow-hidden border-r border-[#4c3a4f] bg-[#7d5c6d] text-white shadow-[18px_0_60px_rgba(91,68,86,0.2)]">
        <div className="flex items-center gap-3 px-6 py-6">
          <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-[#8e7381] ring-1 ring-[#a78b97]">
            <Truck className="h-6 w-6" />
          </div>
          <div>
            <div className="text-lg font-semibold tracking-tight">TransitOps</div>
            <div className="text-xs text-white/75">Transport command center</div>
          </div>
        </div>

        <nav className="transitops-scrollbar flex-1 min-h-0 space-y-1 overflow-y-auto px-4 pb-6 pr-2">
          {MODULES.filter((module) => canView(module.name)).map((module) => {
            const Icon = ICONS[module.name];
            return (
              <NavLink
                key={module.name}
                to={getPrimaryModuleRoute(module.name)}
                className={({ isActive }) =>
                  cn(
                    "group flex items-center gap-3 rounded-2xl px-4 py-3 transition-all hover:bg-[#8e7381]",
                    isActive && "bg-[#a78b97] ring-1 ring-[#c0a8b2]",
                  )
                }
              >
                <Icon className="h-5 w-5 text-white/90" />
                <div className="min-w-0 flex-1">
                  <div className="text-sm font-semibold">{module.label}</div>
                  <div className="truncate text-xs text-white/65">{module.description}</div>
                </div>
                <ChevronRight className="h-4 w-4 text-white/60 opacity-0 transition group-hover:opacity-100" />
              </NavLink>
            );
          })}
        </nav>

        <div className="border-t border-[#4c3a4f] p-4">
          <div className="rounded-3xl border border-[#a78b97] bg-[#8e7381] p-4">
            <div className="flex items-center gap-3">
              <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-[#5b4456] text-sm font-bold">
                {user?.first_name?.[0] ?? "T"}
                {user?.last_name?.[0] ?? "O"}
              </div>
              <div className="min-w-0 flex-1">
                <div className="truncate text-sm font-semibold">{user?.name ?? "Session user"}</div>
                <div className="truncate text-xs text-white/75">{user?.role_name ?? "Unknown"}</div>
              </div>
            </div>
            <button
              type="button"
              onClick={logout}
              className="mt-4 inline-flex w-full items-center justify-center gap-2 rounded-2xl bg-[#5b4456] px-4 py-2.5 text-sm font-semibold transition hover:bg-[#4c3a4f]"
            >
              <LogOut className="h-4 w-4" />
              Logout
            </button>
          </div>
        </div>
      </aside>

      <div className="pl-72">
        <header className="sticky top-0 z-20 border-b border-border/70 bg-background">
          <div className="flex items-center justify-between gap-4 px-8 py-4">
            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.22em] text-muted">TransitOps</p>
              <h1 className="text-2xl font-semibold tracking-tight">Central transport operations</h1>
            </div>

            <div className="flex items-center gap-3">
              <button
                type="button"
                className="inline-flex h-11 w-11 items-center justify-center rounded-2xl border border-border bg-white text-muted shadow-sm"
                aria-label="Notifications"
              >
                <Bell className="h-4 w-4" />
              </button>
              <div className="flex items-center gap-3 rounded-2xl border border-border bg-white px-3 py-2 shadow-sm">
                <div className="leading-tight">
                  <div className="text-sm font-semibold">{user?.name ?? "Transit user"}</div>
                  <div className="text-xs text-muted">{user?.role_name ?? "Unknown"}</div>
                </div>
              </div>
            </div>
          </div>
        </header>

        <main className="px-8 py-8">{children}</main>
      </div>
    </div>
  );
}

export function PageHeader({
  title,
  description,
  actions,
}: {
  title: string;
  description: string;
  actions?: React.ReactNode;
}) {
  return (
    <div className="mb-6 flex flex-wrap items-end justify-between gap-4">
      <div>
        <p className="text-xs font-semibold uppercase tracking-[0.22em] text-[#7d5c6d]">TransitOps</p>
        <h2 className="mt-2 text-3xl font-semibold tracking-tight text-foreground">{title}</h2>
        <p className="mt-2 max-w-3xl text-sm leading-6 text-muted">{description}</p>
      </div>
      {actions ? <div className="flex flex-wrap items-center gap-3">{actions}</div> : null}
    </div>
  );
}

export function SectionCard({
  title,
  subtitle,
  actions,
  children,
}: {
  title: string;
  subtitle?: string;
  actions?: React.ReactNode;
  children: React.ReactNode;
}) {
  return (
    <section className="overflow-hidden rounded-3xl border border-border/80 bg-white shadow-[0_18px_60px_rgba(16,24,40,0.04)]">
      <div className="flex items-center justify-between gap-4 border-b border-border/70 px-6 py-4">
        <div>
          <h3 className="text-base font-semibold">{title}</h3>
          {subtitle ? <p className="mt-1 text-sm text-muted">{subtitle}</p> : null}
        </div>
        {actions ? <div className="flex items-center gap-2">{actions}</div> : null}
      </div>
      <div className="p-6">{children}</div>
    </section>
  );
}

export function MetricCard({
  label,
  value,
  detail,
  accent,
}: {
  label: string;
  value: string;
  detail?: string;
  accent?: string;
}) {
  return (
    <div className="rounded-3xl border border-border/70 bg-white p-5 shadow-[0_14px_40px_rgba(16,24,40,0.04)]">
      <div className="text-sm font-medium text-muted">{label}</div>
      <div className="mt-3 flex items-end justify-between gap-3">
        <div className="text-3xl font-semibold tracking-tight text-foreground">{value}</div>
        {accent ? (
          <div className="rounded-2xl bg-[#efe5e8] px-3 py-1.5 text-xs font-semibold text-[#7d5c6d]">{accent}</div>
        ) : null}
      </div>
      {detail ? <div className="mt-3 text-sm leading-6 text-muted">{detail}</div> : null}
    </div>
  );
}
