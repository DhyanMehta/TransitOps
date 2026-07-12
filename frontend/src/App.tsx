import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AppShell } from "@/components/AppShell";
import { AuthProvider, useAuth } from "@/context/AuthContext";
import { TransitOpsProvider } from "@/context/TransitOpsContext";
import { AnalyticsPage } from "@/pages/AnalyticsPage";
import { DashboardPage } from "@/pages/DashboardPage";
import { DriversPage } from "@/pages/DriversPage";
import { FleetPage } from "@/pages/FleetPage";
import { FuelExpensesPage } from "@/pages/FuelExpensesPage";
import { LoginPage } from "@/pages/LoginPage";
import { MaintenancePage } from "@/pages/MaintenancePage";
import { SettingsPage } from "@/pages/SettingsPage";
import { TripsPage } from "@/pages/TripsPage";
import { getPrimaryModuleRoute } from "@/lib/transitops";
import { ProtectedRoute } from "@/components/ProtectedRoute";

function RootRedirect() {
  const { isAuthenticated, loading } = useAuth();

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center text-sm text-muted">
        Loading...
      </div>
    );
  }

  return <Navigate to={isAuthenticated ? "/dashboard" : "/login"} replace />;
}

export default function App() {
  return (
    <AuthProvider>
      <TransitOpsProvider>
        <BrowserRouter>
          <Routes>
            <Route path="/" element={<RootRedirect />} />
            <Route path="/login" element={<LoginPage />} />
            <Route
              path="/dashboard"
              element={
                <ProtectedRoute>
                  <AppShell>
                    <DashboardPage />
                  </AppShell>
                </ProtectedRoute>
              }
            />
            <Route
              path="/fleet"
              element={
                <ProtectedRoute>
                  <AppShell>
                    <FleetPage />
                  </AppShell>
                </ProtectedRoute>
              }
            />
            <Route
              path="/drivers"
              element={
                <ProtectedRoute>
                  <AppShell>
                    <DriversPage />
                  </AppShell>
                </ProtectedRoute>
              }
            />
            <Route
              path="/trips"
              element={
                <ProtectedRoute>
                  <AppShell>
                    <TripsPage />
                  </AppShell>
                </ProtectedRoute>
              }
            />
            <Route
              path="/maintenance"
              element={
                <ProtectedRoute>
                  <AppShell>
                    <MaintenancePage />
                  </AppShell>
                </ProtectedRoute>
              }
            />
            <Route
              path="/fuel-expenses"
              element={
                <ProtectedRoute>
                  <AppShell>
                    <FuelExpensesPage />
                  </AppShell>
                </ProtectedRoute>
              }
            />
            <Route
              path="/analytics"
              element={
                <ProtectedRoute>
                  <AppShell>
                    <AnalyticsPage />
                  </AppShell>
                </ProtectedRoute>
              }
            />
            <Route
              path="/settings"
              element={
                <ProtectedRoute>
                  <AppShell>
                    <SettingsPage />
                  </AppShell>
                </ProtectedRoute>
              }
            />
            <Route path="*" element={<Navigate to={getPrimaryModuleRoute("Dashboard")} replace />} />
          </Routes>
        </BrowserRouter>
      </TransitOpsProvider>
    </AuthProvider>
  );
}
