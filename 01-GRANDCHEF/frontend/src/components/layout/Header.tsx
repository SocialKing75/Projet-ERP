import { Link, useLocation } from "react-router-dom";
import { Sun, Moon, LogOut, LayoutDashboard, ListTodo, Settings, Server } from "lucide-react";
import { useState, useEffect } from "react";
import { useAuthStore } from "../../stores/authStore";
import { cn } from "../../lib/utils";

const navItems = [
  { path: "/", label: "Dashboard", icon: LayoutDashboard },
  { path: "/workflows", label: "Workflows", icon: ListTodo },
  { path: "/export", label: "Export", icon: ListTodo },
  { path: "/qrcodes", label: "QR Codes", icon: ListTodo },
  { path: "/fidealis", label: "Fidealis", icon: Server },
  { path: "/settings", label: "Parametres", icon: Settings },
];

export function Header() {
  const location = useLocation();
  const { logout, user } = useAuthStore();
  const [isDark, setIsDark] = useState(() => {
    if (typeof globalThis !== "undefined" && globalThis.document) {
      return globalThis.document.documentElement.classList.contains("dark");
    }
    return true;
  });

  useEffect(() => {
    const DARK_THEME = "dark";
    const LIGHT_THEME = "light";
    const THEME_KEY = "theme";
    
    if (isDark) {
      globalThis.document?.documentElement.classList.add(DARK_THEME);
    } else {
      globalThis.document?.documentElement.classList.remove(DARK_THEME);
    }
    globalThis.localStorage?.setItem(THEME_KEY, isDark ? DARK_THEME : LIGHT_THEME);
  }, [isDark]);

  return (
    <header className="sticky top-0 z-50 border-b bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60">
      <div className="container flex h-14 items-center">
        {/* Logo */}
        <div className="mr-8 flex items-center gap-2">
          <div className="h-2.5 w-2.5 rounded-full bg-green-500 animate-pulse-dot" />
          <span className="font-semibold">
            Chef <span className="text-primary">d'Orchestre</span>
          </span>
        </div>

        {/* Navigation */}
        <nav className="flex items-center gap-1">
          {navItems.map((item) => (
            <Link
              key={item.path}
              to={item.path}
              className={cn(
                "flex items-center gap-2 rounded-md px-3 py-2 text-sm font-medium transition-colors",
                location.pathname === item.path
                  ? "bg-secondary text-secondary-foreground"
                  : "text-muted-foreground hover:bg-secondary hover:text-secondary-foreground"
              )}
            >
              <item.icon className="h-4 w-4" />
              {item.label}
            </Link>
          ))}
        </nav>

        {/* Actions */}
        <div className="ml-auto flex items-center gap-2">
          {user && (
            <span className="text-sm text-muted-foreground mr-2">
              {user.username}
            </span>
          )}

          <button
            onClick={() => setIsDark(!isDark)}
            className="inline-flex h-9 w-9 items-center justify-center rounded-md border bg-background hover:bg-accent hover:text-accent-foreground"
            title="Changer de theme"
          >
            {isDark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
          </button>

          <button
            onClick={logout}
            className="inline-flex h-9 w-9 items-center justify-center rounded-md border bg-background hover:bg-destructive hover:text-destructive-foreground"
            title="Deconnexion"
          >
            <LogOut className="h-4 w-4" />
          </button>
        </div>
      </div>
    </header>
  );
}
