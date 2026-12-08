import { Navigate, Route, Routes } from "react-router-dom";
import { Layout } from "./components/Layout";
import { Spinner } from "./components/ui";
import { useAuth } from "./lib/auth";
import { useWorkspaces } from "./lib/hooks";
import { AuthPage } from "./pages/AuthPage";
import { CategoriesPage } from "./pages/Categories";
import { DocumentView, Documents } from "./pages/Documents";
import { GraphPage } from "./pages/Graph";
import { Landing } from "./pages/Landing";
import { NotFound } from "./pages/NotFound";
import { ForgotPassword, ResetPassword } from "./pages/PasswordReset";
import { Privacy } from "./pages/Privacy";
import { Profile } from "./pages/Profile";
import { Settings } from "./pages/Settings";
import { Timeline } from "./pages/Timeline";
import { Today } from "./pages/Today";

function Home() {
  const { user, loading } = useAuth();
  const { data: workspaces } = useWorkspaces(!!user);
  if (loading) return <div className="p-8"><Spinner /></div>;
  if (!user) return <Landing />;
  if (!workspaces) return <div className="p-8"><Spinner /></div>;
  return <Navigate to={`/w/${workspaces[0]!.id}/today`} replace />;
}

function RequireAuth({ children }: { children: React.ReactNode }) {
  const { user, loading } = useAuth();
  if (loading) return <div className="p-8"><Spinner /></div>;
  if (!user) return <Navigate to="/login" replace />;
  return <>{children}</>;
}

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Home />} />
      <Route path="/login" element={<AuthPage mode="login" />} />
      <Route path="/register" element={<AuthPage mode="register" />} />
      <Route path="/forgot-password" element={<ForgotPassword />} />
      <Route path="/reset-password" element={<ResetPassword />} />
      <Route path="/privacy" element={<Privacy />} />
      <Route path="/w/:wsId" element={<RequireAuth><Layout /></RequireAuth>}>
        <Route index element={<Navigate to="today" replace />} />
        <Route path="today" element={<Today />} />
        <Route path="documents" element={<Documents />} />
        <Route path="documents/:docId" element={<DocumentView />} />
        <Route path="categories" element={<CategoriesPage />} />
        <Route path="timeline" element={<Timeline />} />
        <Route path="graph" element={<GraphPage />} />
        <Route path="profile" element={<Profile />} />
        <Route path="settings" element={<Settings />} />
      </Route>
      <Route path="*" element={<NotFound />} />
    </Routes>
  );
}
