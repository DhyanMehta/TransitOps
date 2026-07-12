import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import { type AccessLevel, type ModuleName } from "@/lib/transitops";
import { api, getStoredToken, setStoredToken, clearStoredToken } from "@/lib/api";

export interface AuthUser {
  id: number;
  name: string;
  email: string;
  role_id: number;
  role_name: string;
  permissions: Record<string, string>;
}

interface SignInResult {
  ok: boolean;
  error?: string;
}

interface AuthContextValue {
  user: AuthUser | null;
  token: string | null;
  loading: boolean;
  isAuthenticated: boolean;
  signIn: (email: string, password: string, rememberMe: boolean) => Promise<SignInResult>;
  logout: () => void;
  accessLevel: (module: ModuleName) => AccessLevel;
  canEdit: (module: ModuleName) => boolean;
  canView: (module: ModuleName) => boolean;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  // Single truth updater
  const setAuthState = useCallback((newToken: string | null, newUser: AuthUser | null) => {
    setToken(newToken);
    setUser(newUser);
  }, []);

  const logout = useCallback(() => {
    // Attempt backend logout, but don't await/block on it
    api.post("/api/auth/logout").catch(() => {});
    
    clearStoredToken();
    setAuthState(null, null);
    
    // Hard navigate to completely clear React state and trigger fresh mounting
    if (window.location.pathname !== "/login" && window.location.pathname !== "/signup") {
      window.location.href = "/login";
    }
  }, [setAuthState]);

  const signIn = useCallback(
    async (email: string, password: string, rememberMe: boolean): Promise<SignInResult> => {
      try {
        const response = await api.post("/api/auth/login", { email, password });
        const accessToken = response.data.access_token;
        
        // Immediately persist so the API interceptor can use it for the /me call
        setStoredToken(accessToken, rememberMe);
        
        // Fetch user data
        const meResponse = await api.get("/api/auth/me");
        
        setAuthState(accessToken, {
          id: meResponse.data.id,
          name: meResponse.data.name,
          email: meResponse.data.email,
          role_id: meResponse.data.role_id,
          role_name: meResponse.data.role_name,
          permissions: meResponse.data.permissions || {},
        });
        
        return { ok: true };
      } catch (error: any) {
        // If anything fails (even /me), treat as full login failure
        clearStoredToken();
        setAuthState(null, null);
        
        const detail = error.response?.data?.detail;
        if (typeof detail === "string") {
          return { ok: false, error: detail };
        }
        return { ok: false, error: "Failed to login. Please check your credentials." };
      }
    },
    [setAuthState],
  );

  useEffect(() => {
    let mounted = true;

    const initialize = async () => {
      const storedToken = getStoredToken();
      if (!storedToken) {
        if (mounted) setLoading(false);
        return;
      }

      try {
        const meResponse = await api.get("/api/auth/me");
        if (mounted) {
          setAuthState(storedToken, {
            id: meResponse.data.id,
            name: meResponse.data.name,
            email: meResponse.data.email,
            role_id: meResponse.data.role_id,
            role_name: meResponse.data.role_name,
            permissions: meResponse.data.permissions || [],
          });
        }
      } catch (error) {
        // If validation fails, completely wipe the token
        clearStoredToken();
        if (mounted) setAuthState(null, null);
      } finally {
        if (mounted) setLoading(false);
      }
    };

    void initialize();

    return () => {
      mounted = false;
    };
  }, [setAuthState]);

  const accessLevel = useCallback(
    (module: ModuleName): AccessLevel => {
        if (!user) return "None";
        const level = user.permissions[module];
      return (level as AccessLevel) || "None";
    },
    [user],
  );

  const canEdit = useCallback((module: ModuleName) => accessLevel(module) === "Edit", [accessLevel]);
  const canView = useCallback((module: ModuleName) => accessLevel(module) !== "None", [accessLevel]);

  const value = useMemo(
    () => ({
      user,
      token,
      loading,
      isAuthenticated: Boolean(token && user),
      signIn,
      logout,
      accessLevel,
      canEdit,
      canView,
    }),
    [user, token, loading, signIn, logout, accessLevel, canEdit, canView],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
}
