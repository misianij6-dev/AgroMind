import { useEffect, useState } from "react";
import { NavLink, Outlet, useLocation } from "react-router-dom";
import { useAuth } from "../../context/AuthContext";

const NAV: { to: string; label: string; group?: string }[] = [
  { to: "/", label: "Dashboard" },
  { to: "/farms", label: "My farms" },
  { to: "/intelligence", label: "Intelligence Centre", group: "Analyse" },
  { to: "/planting", label: "Planting advisor", group: "Analyse" },
  { to: "/soil-weather", label: "Soil & weather", group: "Analyse" },
  { to: "/irrigation", label: "Irrigation advisor", group: "Analyse" },
  { to: "/yield", label: "Yield predictor", group: "Analyse" },
  { to: "/disease", label: "Crop disease", group: "Analyse" },
  { to: "/reports", label: "Reports & history", group: "Records" },
  { to: "/settings", label: "Settings", group: "Records" },
];

export function Wordmark() {
  return (
    <span className="flex items-center gap-2">
      <svg aria-hidden viewBox="0 0 28 28" className="size-7">
        <rect x="2" y="17" width="24" height="3" rx="1.5" fill="#8a5a00" />
        <rect x="2" y="22" width="24" height="3" rx="1.5" fill="#4a5d4f" opacity=".5" />
        <path d="M14 16V7" stroke="#2e6b3f" strokeWidth="2.4" strokeLinecap="round" />
        <path d="M14 10c0-4 3-6 7-6 0 4-3 6-7 6Z" fill="#2e6b3f" />
        <path d="M14 12c0-3-2.5-5-6-5 0 3 2.5 5 6 5Z" fill="#e2a817" />
      </svg>
      <span className="font-display text-xl font-extrabold tracking-tight" style={{ fontStretch: "85%" }}>AgroMind</span>
    </span>
  );
}

function NavItems({ onNavigate, isAdmin }: { onNavigate?: () => void; isAdmin: boolean }) {
  const items = isAdmin ? [...NAV, { to: "/admin", label: "Administration", group: "Records" }] : NAV;
  let lastGroup: string | undefined;
  return (
    <ul className="space-y-0.5">
      {items.map((n) => {
        const header = n.group && n.group !== lastGroup ? n.group : null;
        lastGroup = n.group;
        return (
          <li key={n.to}>
            {header && <p className="mt-5 mb-1 px-3 text-sm text-ink-soft">{header}</p>}
            <NavLink
              to={n.to}
              end={n.to === "/"}
              onClick={onNavigate}
              className={({ isActive }) =>
                `flex min-h-11 items-center rounded-ctl px-3 font-bold transition-colors ${isActive ? "bg-leaf text-white" : "text-ink hover:bg-leaf-pale"}`}
            >
              {n.label}
            </NavLink>
          </li>
        );
      })}
    </ul>
  );
}

export function AppLayout() {
  const { user, logout } = useAuth();
  const [open, setOpen] = useState(false);
  const loc = useLocation();
  useEffect(() => setOpen(false), [loc.pathname]);
  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && setOpen(false);
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open]);

  const footer = (
    <div className="border-t border-line pt-3">
      <p className="truncate px-3 font-bold">{user?.name}</p>
      <p className="truncate px-3 text-sm text-ink-soft">{user?.email}</p>
      <button onClick={logout} className="mt-2 min-h-11 w-full rounded-ctl px-3 text-left font-bold text-leaf-deep hover:bg-leaf-pale">Log out</button>
    </div>
  );

  return (
    <div className="min-h-dvh lg:grid lg:grid-cols-[16rem_1fr]">
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:top-2 focus:left-2 focus:z-50 focus:bg-panel focus:p-2">Skip to content</a>

      <aside className="sticky top-0 hidden h-dvh flex-col justify-between overflow-y-auto border-r border-line bg-panel px-3 py-5 lg:flex">
        <nav aria-label="Main">
          <div className="mb-4 px-3"><Wordmark /></div>
          <NavItems isAdmin={user?.role === "admin"} />
        </nav>
        {footer}
      </aside>

      <header className="sticky top-0 z-30 flex items-center justify-between border-b border-line bg-panel px-4 py-2 lg:hidden">
        <Wordmark />
        <button onClick={() => setOpen(true)} aria-expanded={open} aria-controls="mobile-nav" className="min-h-11 rounded-ctl border border-line px-4 font-bold">Menu</button>
      </header>

      {open && (
        <div className="fixed inset-0 z-40 lg:hidden" role="dialog" aria-modal="true" aria-label="Main menu">
          <button aria-label="Close menu" className="absolute inset-0 bg-ink/40" onClick={() => setOpen(false)} />
          <nav id="mobile-nav" aria-label="Main" className="absolute top-0 right-0 flex h-full w-[min(20rem,85vw)] flex-col justify-between overflow-y-auto bg-panel px-3 py-4 shadow-xl">
            <div>
              <div className="mb-3 flex items-center justify-between px-3">
                <Wordmark />
                <button onClick={() => setOpen(false)} className="min-h-11 rounded-ctl px-3 font-bold" autoFocus>Close</button>
              </div>
              <NavItems isAdmin={user?.role === "admin"} onNavigate={() => setOpen(false)} />
            </div>
            {footer}
          </nav>
        </div>
      )}

      <main id="main" className="mx-auto w-full max-w-6xl px-4 py-6 sm:px-6 lg:px-10 lg:py-10">
        <Outlet />
      </main>
    </div>
  );
}
