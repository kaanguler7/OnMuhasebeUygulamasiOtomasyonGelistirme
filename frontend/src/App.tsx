import { Navigate, Route, Routes } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { Layout } from "./components/Layout";
import { ActivityPage } from "./pages/ActivityPage";
import { AccountingDashboardPage } from "./pages/AccountingDashboardPage";
import { CounterpartiesPage } from "./pages/CounterpartiesPage";
import { CounterpartyDetailPage } from "./pages/CounterpartyDetailPage";
import { DashboardPage } from "./pages/DashboardPage";
import { DocumentDetailPage } from "./pages/DocumentDetailPage";
import { DocumentsPage } from "./pages/DocumentsPage";
import { LoginPage } from "./pages/LoginPage";
import { SettingsPage } from "./pages/SettingsPage";
import { UploadPage } from "./pages/UploadPage";
import { UsersPage } from "./pages/UsersPage";
import { getCurrentUser, getToken } from "./lib/api";
import type { CurrentUser } from "./lib/types";

function AdminOnlyRoute({ currentUser, children }: { currentUser: CurrentUser; children: JSX.Element }) {
  if (currentUser.role_code !== "admin") {
    return <Navigate to="/" replace />;
  }

  return children;
}

function ProtectedRoutes() {
  const hasToken = Boolean(getToken());
  const { data: currentUser, isLoading, error } = useQuery({
    queryKey: ["current-user"],
    queryFn: getCurrentUser,
    enabled: hasToken,
  });

  if (!hasToken) {
    return <Navigate to="/login" replace />;
  }

  if (isLoading) {
    return <p>Yükleniyor...</p>;
  }

  if (error || !currentUser) {
    return <Navigate to="/login" replace />;
  }

  return (
    <Layout currentUser={currentUser}>
      <Routes>
        <Route path="/" element={<DashboardPage />} />
        <Route path="/documents" element={<DocumentsPage />} />
        <Route path="/documents/upload" element={<UploadPage />} />
        <Route path="/documents/:id" element={<DocumentDetailPage />} />
        <Route
          path="/activity"
          element={
            <AdminOnlyRoute currentUser={currentUser}>
              <ActivityPage />
            </AdminOnlyRoute>
          }
        />
        <Route path="/accounting" element={<AccountingDashboardPage />} />
        <Route path="/counterparties" element={<CounterpartiesPage />} />
        <Route path="/counterparties/:id" element={<CounterpartyDetailPage />} />
        <Route
          path="/users"
          element={
            <AdminOnlyRoute currentUser={currentUser}>
              <UsersPage />
            </AdminOnlyRoute>
          }
        />
        <Route
          path="/settings"
          element={
            <AdminOnlyRoute currentUser={currentUser}>
              <SettingsPage />
            </AdminOnlyRoute>
          }
        />
      </Routes>
    </Layout>
  );
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/*" element={<ProtectedRoutes />} />
    </Routes>
  );
}
