import { useEffect, useState } from "react";
import { NavLink, Outlet, useLocation } from "react-router-dom";
import { useAuth } from "../../context/AuthContext";
import { Icon, type IconName } from "./icons";
import { ScrollTopButton } from "./ScrollTopButton";

type NavEntry = { to: string; label: string; icon: IconName; group: string };

const NAV: NavEntry[] = [
  { to: "/", label: "Dashboard", icon: "dashboard", group: "Overview" },
  { to: "/farms", label: "My farms", icon: "farms", group: "Overview" },
  { to: "/intelligence", label: "Intelligence Centre", icon: "intelligence", group: "Analyse" },
  { to: "/planting", label: "Planting advisor", icon: "planting", group: "Analyse" },
  { to: "/soil-weather", label: "Soil & weather", icon: "soil", group: "Analyse" },
  { to: "/irrigation", label: "Irrigation advisor", icon: "irrigation", group: "Analyse" },
  { to: "/yield", label: "Yield predictor", icon: "yield", group: "Analyse" },
  { to: "/disease", label: "Crop disease", icon: "disease", group: "Analyse" },
  { to: "/reports", label: "Reports & history", icon: "reports", group: "Records" },
  { to: "/settings", label: "Settings", icon: "settings", group: "Records" },
];
const ADMIN: NavEntry = { to: "/admin", label: "Administration", icon: "admin", group: "Records" };

export function Wordmark({ tone = "dark", compact = false }: { tone?: "dark" | "light"; compact?: boolean }) {
  const leaf = tone === "light" ? "#8fc79c" : "#2e6b3f";
  return (
    <span className="flex items-center gap-2">
      <svg aria-hidden viewBox="0 0 28 28" className="size-7 shrink-0">
        <rect x="2" y="17" width="24" height="3" rx="1.5" fill={tone === "light" ? "#e2a817" : "#8a5a00"} />
        <rect x="2" y="22" width="24" height="3" rx="1.5" fill={tone === "light" ? "#ffffff" : "#4a5d4f"} opacity=".5" />
        <path d="M14 16V7" stroke={leaf} strokeWidth="2.4" strokeLinecap="round" />
        <path d="M14 10c0-4 3-6 7-6 0 4-3 6-7 6Z" fill={leaf} />
        <path d="M14 12c0-3-2.5-5-6-5 0 3 2.5 5 6 5Z" fill="#e2a817" />
      </svg>
      <span className={`font-display text-xl font-extrabold tracking-tight ${compact ? "sr-only" : ""}`} style={{ fontStretch: "85%" }}>AgroMind</span>
    </span>
  );
}

function initials(name?: string) {
  return (name ?? "?").split(/\s+/).filter(Boolean).slice(0, 2).map((w) => w[0]!.toUpperCase()).join("") || "?";
}

function NavItems({ items, collapsed, onNavigate }: { items: NavEntry[]; collapsed?: boolean; onNavigate?: () => void }) {
  const groups = [...new Set(items.map((n) => n.group))];
  return (
    <div className="space-y-6">
      {groups.map((g) => (
        <div key={g}>
          <p className={`nav-eyebrow mb-1.5 px-3 ${collapsed ? "sr-only" : ""}`}>{g}</p>
          {collapsed && <div aria-hidden className="mx-3 mb-2 border-t border-white/10" />}
          <ul className="space-y-0.5">
            {items.filter((n) => n.group === g).map((n) => (
              <li key={n.to}>
                <NavLink
                  to={n.to}
                  end={n.to === "/"}
                  onClick={onNavigate}
                  title={collapsed ? n.label : undefined}
                  className={({ isActive }) => `nav-link ${isActive ? "is-active" : ""} ${collapsed ? "justify-center" : ""}`}
                >
                  <Icon name={n.icon} className="size-[1.15rem] shrink-0" />
                  <span className={collapsed ? "sr-only" : "truncate"}>{n.label}</span>
                </NavLink>
              </li>
            ))}
          </ul>
        </div>
      ))}
    </div>
  );
}

function UserCard({ collapsed }: { collapsed?: boolean }) {
  const { user, logout } = useAuth();
  return (
    <div className={`flex items-center gap-3 rounded-panel bg-white/5 p-2 ${collapsed ? "flex-col" : ""}`}>
      <span aria-hidden className="num flex size-9 shrink-0 items-center justify-center rounded-full bg-maize font-bold text-ink">
        {initials(user?.name)}
      </span>
      <div className={collapsed ? "sr-only" : "min-w-0 flex-1"}>
        <p className="truncate text-[0.95rem] font-bold text-white">{user?.name}</p>
        <p className="truncate text-xs text-white/65">{user?.email}</p>
      </div>
      <button onClick={logout} title="Log out" className="flex size-11 shrink-0 items-center justify-center rounded-ctl text-white/75 transition-colors hover:bg-white/10 hover:text-white">
        <Icon name="logout" />
        <span className="sr-only">Log out</span>
      </button>
    </div>
  );
}

const COLLAPSE_KEY = "agromind.sidebar.collapsed";

export function AppLayout() {
  const { user } = useAuth();
  const [open, setOpen] = useState(false);
  const [collapsed, setCollapsed] = useState(() => {
    try { return localStorage.getItem(COLLAPSE_KEY) === "1"; } catch { return false; }
  });
  const loc = useLocation();
  const items = user?.role === "admin" ? [...NAV, ADMIN] : NAV;
  const current = items.find((n) => (n.to === "/" ? loc.pathname === "/" : loc.pathname.startsWith(n.to)));

  useEffect(() => setOpen(false), [loc.pathname]);
  useEffect(() => {
    try { localStorage.setItem(COLLAPSE_KEY, collapsed ? "1" : "0"); } catch { /* private mode */ }
  }, [collapsed]);
  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && setOpen(false);
    window.addEventListener("keydown", onKey);
    document.body.style.overflow = "hidden";
    return () => { window.removeEventListener("keydown", onKey); document.body.style.overflow = ""; };
  }, [open]);

  return (
    <div className={`min-h-dvh lg:grid ${collapsed ? "lg:grid-cols-[4.5rem_1fr]" : "lg:grid-cols-[16.5rem_1fr]"}`}>
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:top-2 focus:left-2 focus:z-50 focus:bg-panel focus:p-2">Skip to content</a>

      {/* Desktop sidebar */}
      <aside className="sidebar sticky top-0 hidden h-dvh flex-col lg:flex">
        <div className={`flex h-16 shrink-0 items-center border-b border-white/10 ${collapsed ? "justify-center px-2" : "justify-between px-5"}`}>
          <Wordmark tone="light" compact={collapsed} />
          {!collapsed && (
            <button onClick={() => setCollapsed(true)} title="Collapse sidebar" className="flex size-9 items-center justify-center rounded-ctl text-white/60 hover:bg-white/10 hover:text-white">
              <Icon name="collapse" className="size-4" /><span className="sr-only">Collapse sidebar</span>
            </button>
          )}
        </div>
        <nav aria-label="Main" className="scroll-area min-h-0 flex-1 overflow-y-auto px-3 py-5">
          <NavItems items={items} collapsed={collapsed} />
        </nav>
        <div className="shrink-0 space-y-2 border-t border-white/10 p-3">
          {collapsed && (
            <button onClick={() => setCollapsed(false)} title="Expand sidebar" className="flex h-9 w-full items-center justify-center rounded-ctl text-white/60 hover:bg-white/10 hover:text-white">
              <Icon name="expand" className="size-4" /><span className="sr-only">Expand sidebar</span>
            </button>
          )}
          <UserCard collapsed={collapsed} />
        </div>
      </aside>

      {/* Mobile top bar */}
      <header className="sidebar sticky top-0 z-30 flex h-14 items-center justify-between px-4 lg:hidden">
        <Wordmark tone="light" />
        <button onClick={() => setOpen(true)} aria-expanded={open} aria-controls="mobile-nav" className="flex min-h-11 items-center gap-2 rounded-ctl px-3 font-bold text-white hover:bg-white/10">
          <Icon name="menu" /> Menu
        </button>
      </header>

      {open && (
        <div className="fixed inset-0 z-40 lg:hidden" role="dialog" aria-modal="true" aria-label="Main menu">
          <button aria-label="Close menu" className="drawer-scrim absolute inset-0 bg-ink/50" onClick={() => setOpen(false)} />
          <div id="mobile-nav" className="sidebar drawer absolute top-0 left-0 flex h-full w-[min(18rem,85vw)] flex-col shadow-2xl">
            <div className="flex h-14 shrink-0 items-center justify-between border-b border-white/10 px-4">
              <Wordmark tone="light" />
              <button onClick={() => setOpen(false)} className="flex size-11 items-center justify-center rounded-ctl text-white hover:bg-white/10" autoFocus>
                <Icon name="close" /><span className="sr-only">Close menu</span>
              </button>
            </div>
            <nav aria-label="Main" className="scroll-area min-h-0 flex-1 overflow-y-auto px-3 py-5">
              <NavItems items={items} onNavigate={() => setOpen(false)} />
            </nav>
            <div className="shrink-0 border-t border-white/10 p-3"><UserCard /></div>
          </div>
        </div>
      )}

      <div className="min-w-0">
        <div className="sticky top-0 z-20 hidden h-16 items-center border-b border-line bg-ground/85 backdrop-blur lg:flex">
          <nav aria-label="Breadcrumb" className="mx-auto flex w-full max-w-6xl items-center gap-2 px-10 text-sm">
            <span className="text-ink-soft">{current?.group ?? "AgroMind"}</span>
            {current && <><span aria-hidden className="text-ink-soft/50">/</span><span aria-current="page" className="font-bold">{current.label}</span></>}
          </nav>
        </div>
        <main id="main" tabIndex={-1} className="outline-none mx-auto w-full max-w-6xl px-4 py-6 sm:px-6 lg:px-10 lg:py-8">
          <Outlet />
        </main>
      </div>
      <ScrollTopButton />
    </div>
  );
}
