import { useEffect, useState } from "react";
import { Navbar } from "@/components/Navbar";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { useAuth } from "@/context/AuthContext";
import { api, getErrorMessage, type User } from "@/lib/api";
import { getInitials } from "@/lib/utils";

export function ProfilePage() {
  const { user, refreshUser } = useAuth();
  const [profile, setProfile] = useState<User | null>(user);
  const [loading, setLoading] = useState(!user);
  const [error, setError] = useState("");

  useEffect(() => {
    const loadProfile = async () => {
      setLoading(true);
      setError("");
      try {
        const response = await api.get<User>("/auth/me");
        setProfile(response.data);
        await refreshUser();
      } catch (profileError) {
        setError(getErrorMessage(profileError, "Unable to load profile."));
      } finally {
        setLoading(false);
      }
    };

    void loadProfile();
  }, [refreshUser]);

  const initials = profile ? getInitials(profile.first_name, profile.last_name) : "";

  return (
    <div className="min-h-screen bg-background">
      <Navbar />
      <main className="mx-auto flex max-w-5xl justify-center px-4 py-10">
        <Card className="w-full max-w-md">
          <CardHeader className="items-center text-center">
            <div className="mb-2 flex h-16 w-16 items-center justify-center rounded-full bg-accent text-lg font-medium text-accent-foreground">
              {initials}
            </div>
            <CardTitle>Profile</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            {loading ? <p className="text-sm text-muted">Loading profile...</p> : null}
            {error ? <p className="text-sm text-destructive">{error}</p> : null}
            {!loading && !error && profile ? (
              <dl className="space-y-3 text-sm">
                <div className="flex justify-between gap-4 border-b border-border pb-3">
                  <dt className="text-muted">First Name</dt>
                  <dd className="font-medium">{profile.first_name}</dd>
                </div>
                <div className="flex justify-between gap-4 border-b border-border pb-3">
                  <dt className="text-muted">Last Name</dt>
                  <dd className="font-medium">{profile.last_name}</dd>
                </div>
                <div className="flex justify-between gap-4">
                  <dt className="text-muted">Email</dt>
                  <dd className="font-medium">{profile.email}</dd>
                </div>
              </dl>
            ) : null}
          </CardContent>
        </Card>
      </main>
    </div>
  );
}
