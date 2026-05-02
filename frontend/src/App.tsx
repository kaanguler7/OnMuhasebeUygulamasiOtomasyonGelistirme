import { Navigate, Route, Routes } from "react-router-dom";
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
import { getToken } from "./lib/api";

function ProtectedRoutes() {
  if (!getToken()) {
    return <Navigate to="/login" replace />;
  }

  return (
    <Layout>
      <Routes>
        <Route path="/" element={<DashboardPage />} />
        <Route path="/documents" element={<DocumentsPage />} />
        <Route path="/documents/upload" element={<UploadPage />} />
        <Route path="/documents/:id" element={<DocumentDetailPage />} />
        <Route path="/activity" element={<ActivityPage />} />
        <Route path="/accounting" element={<AccountingDashboardPage />} />
        <Route path="/counterparties" element={<CounterpartiesPage />} />
        <Route path="/counterparties/:id" element={<CounterpartyDetailPage />} />
        <Route path="/users" element={<UsersPage />} />
        <Route path="/settings" element={<SettingsPage />} />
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
