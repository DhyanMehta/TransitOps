import { Navigate, useLocation } from "react-router-dom";
import { useAuth } from "@/context/AuthContext";
import { type ModuleName } from "@/lib/transitops";

export function AccessGate({ module, children }: { module: ModuleName; children: ReactNode }) {
  const { accessLevel, loading, isAuthenticated } = useAuth();
  const location = useLocation();

  if (loading) {
    return <div className="flex min-h-screen items-center justify-center text-sm text-muted">Loading...</div>;
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace state={{ from: location }} />;
  }

  if (accessLevel(module) === "None") {
    return (
      <div className="flex min-h-screen items-center justify-center bg-background px-6">
        <div className="max-w-lg rounded-3xl border border-rose-200 bg-white p-8 shadow-[0_20px_80px_rgba(109,40,217,0.08)]">
          <p className="text-xs font-semibold uppercase tracking-[0.24em] text-rose-500">Access blocked</p>
          <h1 className="mt-3 text-2xl font-semibold text-foreground">You do not have permission to open this module.</h1>
          <p className="mt-3 text-sm leading-6 text-muted">
            The current role is mapped to <span className="font-semibold">None</span> in the seeded permission table,
            so the route stays unreachable by design.
          </p>
        </div>
      </div>
    );
  }

  return <>{children}</>;
}
