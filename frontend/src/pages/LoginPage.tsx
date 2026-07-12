import { useState, type FormEvent } from "react";
import { Navigate, useLocation, useNavigate } from "react-router-dom";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useAuth } from "@/context/AuthContext";

export function LoginPage() {
  const navigate = useNavigate();
  const location = useLocation();
  const { signIn, isAuthenticated, user } = useAuth();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [rememberMe, setRememberMe] = useState(true);
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  if (isAuthenticated && user) {
    const fromPath = (location.state as { from?: { pathname?: string } } | null)?.from?.pathname;
    return <Navigate to={fromPath ?? "/dashboard"} replace />;
  }

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setError("");

    if (!email.trim() || !password.trim()) {
      setError("Email and password are required.");
      return;
    }

    setSubmitting(true);
    const result = await signIn(email, password, rememberMe);
    if (result.ok) {
      navigate("/dashboard", { replace: true });
    } else {
      setError(result.error ?? "Unable to log in.");
    }
    setSubmitting(false);
  };

  return (
    <div className="grid min-h-screen grid-cols-1 lg:grid-cols-[1.15fr_0.85fr]">
      <aside className="flex flex-col justify-between bg-[#7d5c6d] px-8 py-10 text-white lg:px-12">
        <div className="flex h-full flex-col justify-between">
          <div>
            <div className="inline-flex items-center gap-3 rounded-2xl border border-[#a78b97] bg-[#8e7381] px-4 py-3">
              <div>
                <div className="text-xl font-semibold tracking-tight">TransitOps</div>
                <div className="text-xs text-white/75">Fleet operations for dispatch teams</div>
              </div>
            </div>

            <div className="mt-16 max-w-xl">
              <p className="text-xs font-semibold uppercase tracking-[0.28em] text-white/75">Command center</p>
              <h1 className="mt-4 text-4xl font-semibold tracking-tight lg:text-5xl">
                Dispatch, maintenance, and reporting in one workspace.
              </h1>
              <p className="mt-5 max-w-lg text-sm leading-7 text-white/80">
                This build uses the seeded schema and permission matrix directly, so every screen stays aligned with the
                roles, statuses, and workflow rules already defined for the hackathon.
              </p>
            </div>
          </div>
        </div>
      </aside>

      <main className="flex items-center justify-center px-6 py-10">
        <Card className="w-full max-w-lg border-border/80 shadow-[0_20px_80px_rgba(16,24,40,0.08)]">
          <CardHeader className="pb-4">
            <CardTitle className="text-2xl">Sign in</CardTitle>
            <CardDescription>Use one of the seeded demo accounts to open the role-filtered workspace.</CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSubmit} className="space-y-4">
              <div className="space-y-2">
                <Label htmlFor="email">Email</Label>
                <Input id="email" type="email" value={email} onChange={(event) => setEmail(event.target.value)} />
              </div>

              <div className="space-y-2">
                <Label htmlFor="password">Password</Label>
                <Input
                  id="password"
                  type="password"
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                />
              </div>

              <div className="flex items-center justify-between">
                <div className="flex items-center space-x-2">
                  <input
                    type="checkbox"
                    id="remember"
                    className="h-4 w-4 rounded border-gray-300 text-[#7d5c6d] focus:ring-[#7d5c6d]"
                    checked={rememberMe}
                    onChange={(e) => setRememberMe(e.target.checked)}
                  />
                  <Label htmlFor="remember" className="font-normal text-muted cursor-pointer text-sm">Remember me</Label>
                </div>
                <span className="text-sm font-medium text-muted cursor-not-allowed opacity-70" title="Contact your administrator">Forgot password?</span>
              </div>

              {error ? <p className="rounded-2xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">{error}</p> : null}

              <Button type="submit" className="w-full rounded-2xl bg-[#7d5c6d] py-6 text-base font-semibold hover:bg-[#5b4456]" disabled={submitting}>
                {submitting ? "Signing in..." : "Enter TransitOps"}
              </Button>
            </form>

            <div className="mt-8 rounded-2xl border border-border bg-slate-50 p-4 text-sm text-muted">
              <div className="font-semibold text-foreground mb-2">Demo accounts</div>
              <ul className="space-y-1.5 text-xs">
                <li><span className="font-medium text-foreground">Fleet Manager</span> — fleet@transitops.dev / fleet123</li>
                <li><span className="font-medium text-foreground">Dispatcher</span> — dispatch@transitops.dev / dispatch123</li>
                <li><span className="font-medium text-foreground">Safety Officer</span> — safety@transitops.dev / safety123</li>
                <li><span className="font-medium text-foreground">Financial Analyst</span> — finance@transitops.dev / finance123</li>
              </ul>
            </div>
          </CardContent>
        </Card>
      </main>
    </div>
  );
}

