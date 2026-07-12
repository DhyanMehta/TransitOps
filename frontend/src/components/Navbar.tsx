import { useNavigate } from "react-router-dom";
import { useAuth } from "@/context/AuthContext";
import { getInitials } from "@/lib/utils";

export function Navbar() {
  const { user } = useAuth();
  const navigate = useNavigate();

  if (!user) {
    return null;
  }

  const initials = getInitials(user.first_name, user.last_name);

  return (
    <header className="border-b border-border bg-card">
      <div className="mx-auto flex h-14 max-w-5xl items-center justify-between px-4">
        <button
          type="button"
          onClick={() => navigate("/home")}
          className="text-sm font-medium text-foreground hover:text-accent"
        >
          Odoo Virtual
        </button>

        <button
          type="button"
          onClick={() => navigate("/profile")}
          aria-label="Open profile"
          className="flex h-9 w-9 items-center justify-center rounded-full bg-accent text-xs font-medium text-accent-foreground"
        >
          {initials}
        </button>
      </div>
    </header>
  );
}
