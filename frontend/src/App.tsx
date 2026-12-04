import { lazy, Suspense, type ReactNode } from "react";
import { BrowserRouter, Navigate, Route, Routes, useLocation } from "react-router-dom";
import { Loading } from "./components/common/ui";
import { AppLayout } from "./components/layout/AppLayout";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { ForgotPasswordPage, LoginPage, RegisterPage, ResetPasswordPage } from "./pages/Auth/AuthPages";
import Dashboard from "./pages/Dashboard/Dashboard";
import Landing from "./pages/Landing/Landing";
import { can } from "./utils/permissions";

const FarmsList = lazy(() => import("./pages/Farms/FarmsList"));
const FarmForm = lazy(() => import("./pages/Farms/FarmForm"));
const FarmDetail = lazy(() => import("./pages/Farms/FarmDetail"));
const Disease = lazy(() => import("./pages/Disease/Disease"));
const Planting = lazy(() => import("./pages/Planting/Planting"));
const Yield = lazy(() => import("./pages/Yield/Yield"));
const Irrigation = lazy(() => import("./pages/Irrigation/Irrigation"));
const SoilWeather = lazy(() => import("./pages/SoilWeather/SoilWeather"));
const Intelligence = lazy(() => import("./pages/Intelligence/Intelligence"));
const Reports = lazy(() => import("./pages/Reports/Reports"));
const Settings = lazy(() => import("./pages/Settings/Settings"));
const Admin = lazy(() => import("./pages/Admin/Admin"));

function RequireAuth({ children, permission }: { children: ReactNode; permission?: string }) {
  const { user, ready } = useAuth();
  const loc = useLocation();
  if (!ready) return <div className="p-8"><Loading /></div>;
  if (!user) {
    // Visitors who aren't signed in see the public landing page at the site root.
    if (loc.pathname === "/") return <Landing />;
    return <Navigate to="/login" replace state={{ from: loc.pathname }} />;
  }
  if (permission && !can(user.role, permission)) return <Navigate to="/" replace />;
  return <>{children}</>;
}

function NotFound() {
  return <div><h1>Page not found</h1><p className="mt-2 text-ink-soft">That page doesn't exist. Use the menu to find your way.</p></div>;
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Suspense fallback={<div className="p-8"><Loading /></div>}>
          <Routes>
            <Route path="/welcome" element={<Landing />} />
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />
            <Route path="/forgot-password" element={<ForgotPasswordPage />} />
            <Route path="/reset-password" element={<ResetPasswordPage />} />
            <Route element={<RequireAuth><AppLayout /></RequireAuth>}>
              <Route index element={<Dashboard />} />
              <Route path="farms" element={<FarmsList />} />
              <Route path="farms/new" element={<FarmForm />} />
              <Route path="farms/:farmId" element={<FarmDetail />} />
              <Route path="farms/:farmId/edit" element={<FarmForm />} />
              <Route path="disease" element={<Disease />} />
              <Route path="planting" element={<Planting />} />
              <Route path="yield" element={<Yield />} />
              <Route path="irrigation" element={<Irrigation />} />
              <Route path="soil-weather" element={<SoilWeather />} />
              <Route path="intelligence" element={<Intelligence />} />
              <Route path="reports" element={<Reports />} />
              <Route path="settings" element={<Settings />} />
              <Route path="admin" element={<RequireAuth permission="admin.view"><Admin /></RequireAuth>} />
              <Route path="*" element={<NotFound />} />
            </Route>
          </Routes>
        </Suspense>
      </BrowserRouter>
    </AuthProvider>
  );
}
