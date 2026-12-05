import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider, useAuth } from "@/context/AuthContext";
import { FullPageLoader } from "@/components/ui/States";
import { AppShell } from "@/components/layout/AppShell";
import { Login } from "@/pages/Login";
import { Register } from "@/pages/Register";
import { Onboarding } from "@/pages/Onboarding";
import { Dashboard } from "@/pages/Dashboard";
import { Profile } from "@/pages/Profile";
import { NutritionPlan } from "@/pages/NutritionPlan";
import { MealPlan } from "@/pages/MealPlan";
import { Pantry } from "@/pages/Pantry";
import { MedicalReport } from "@/pages/MedicalReport";
import { Tracker } from "@/pages/Tracker";
import { Insights } from "@/pages/Insights";

/** Gate for authenticated areas. */
function RequireAuth({ children }: { children: React.ReactNode }) {
  const { user, loading } = useAuth();
  if (loading) return <FullPageLoader label="Restoring session" />;
  if (!user) return <Navigate to="/login" replace />;
  return <>{children}</>;
}

/** Users who haven't finished onboarding are sent to the assessment first. */
function RequireOnboarded({ children }: { children: React.ReactNode }) {
  const { user } = useAuth();
  if (user && !user.onboarding_complete) return <Navigate to="/onboarding" replace />;
  return <>{children}</>;
}

/** Send already-signed-in users away from auth pages. */
function RedirectIfAuthed({ children }: { children: React.ReactNode }) {
  const { user, loading } = useAuth();
  if (loading) return <FullPageLoader />;
  if (user) return <Navigate to="/" replace />;
  return <>{children}</>;
}

function AppRoutes() {
  return (
    <Routes>
      <Route
        path="/login"
        element={
          <RedirectIfAuthed>
            <Login />
          </RedirectIfAuthed>
        }
      />
      <Route
        path="/register"
        element={
          <RedirectIfAuthed>
            <Register />
          </RedirectIfAuthed>
        }
      />

      {/* Onboarding: authed, but reachable before onboarding is complete
          (and again later for editing). */}
      <Route
        path="/onboarding"
        element={
          <RequireAuth>
            <Onboarding />
          </RequireAuth>
        }
      />

      <Route
        element={
          <RequireAuth>
            <RequireOnboarded>
              <AppShell />
            </RequireOnboarded>
          </RequireAuth>
        }
      >
        <Route path="/" element={<Dashboard />} />
        <Route path="/profile" element={<Profile />} />
        <Route path="/report" element={<MedicalReport />} />
        <Route path="/plan" element={<MealPlan />} />
        <Route path="/targets" element={<NutritionPlan />} />
        <Route path="/pantry" element={<Pantry />} />
        <Route path="/tracker" element={<Tracker />} />
        <Route path="/insights" element={<Insights />} />
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <AppRoutes />
      </BrowserRouter>
    </AuthProvider>
  );
}
