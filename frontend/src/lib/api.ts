import type {
  AccountPlanSummary,
  AccountPlanSummaryFilters,
  ActivityLog,
  ChartAccount,
  CompanyUserCreatePayload,
  CompanyUserRecord,
  CompanyUserUpdatePayload,
  Counterparty,
  CounterpartyFilters,
  CounterpartyDetail,
  CurrentUser,
  DashboardSummary,
  DocumentDetail,
  DocumentJobStatus,
  DocumentListFilters,
  DocumentListItem,
  IntegrationSettings,
  IntegrationSettingsPayload,
  MailSettings,
  MailSettingsPayload,
  SystemSettings,
  SystemSettingsPayload,
} from "./types";
import {
  mockCounterparties,
  mockCounterpartyDetail,
  mockAccountPlanSummary,
  mockDashboard,
  mockDocumentDetail,
  mockDocuments,
} from "./mockData";

const API_URL = import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000/api";
const ENABLE_API_FALLBACKS =
  import.meta.env.DEV && import.meta.env.VITE_ENABLE_API_FALLBACKS === "true";
const ACCESS_STORAGE_KEY = "onmuhasebe_access_token";
const REFRESH_STORAGE_KEY = "onmuhasebe_refresh_token";

class AuthError extends Error {}

function normalizeClientError(error: unknown): Error {
  if (error instanceof Error) {
    if (error.message === "Failed to fetch") {
      return new Error("Sunucuya bağlanılamadı. Backend uygulamasının çalıştığını kontrol edin.");
    }
    return error;
  }
  return new Error("Beklenmeyen bir istemci hatası oluştu.");
}

export function getToken(): string | null {
  return localStorage.getItem(ACCESS_STORAGE_KEY);
}

export function setToken(token: string | null): void {
  if (token) {
    localStorage.setItem(ACCESS_STORAGE_KEY, token);
    return;
  }
  localStorage.removeItem(ACCESS_STORAGE_KEY);
  localStorage.removeItem(REFRESH_STORAGE_KEY);
}

function getRefreshToken(): string | null {
  return localStorage.getItem(REFRESH_STORAGE_KEY);
}

function setSession(accessToken: string, refreshToken: string): void {
  localStorage.setItem(ACCESS_STORAGE_KEY, accessToken);
  localStorage.setItem(REFRESH_STORAGE_KEY, refreshToken);
}

function redirectToLogin(): void {
  if (typeof window !== "undefined" && window.location.pathname !== "/login") {
    window.location.assign("/login");
  }
}

let refreshRequest: Promise<string | null> | null = null;

async function refreshAccessToken(): Promise<string | null> {
  const refreshToken = getRefreshToken();
  if (!refreshToken) {
    setToken(null);
    return null;
  }
  if (refreshRequest) {
    return refreshRequest;
  }

  refreshRequest = (async () => {
    let response: Response;
    try {
      response = await fetch(`${API_URL}/auth/refresh`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ refresh_token: refreshToken }),
      });
    } catch (error) {
      throw normalizeClientError(error);
    }
    if (!response.ok) {
      setToken(null);
      return null;
    }
    const payload = (await response.json()) as { access_token: string; refresh_token: string };
    setSession(payload.access_token, payload.refresh_token);
    return payload.access_token;
  })();

  try {
    return await refreshRequest;
  } finally {
    refreshRequest = null;
  }
}

function buildHeaders(init?: RequestInit, accessToken?: string | null): HeadersInit {
  return {
    ...(init?.body instanceof FormData ? {} : { "Content-Type": "application/json" }),
    ...(accessToken ? { Authorization: `Bearer ${accessToken}` } : {}),
    ...(init?.headers ?? {}),
  };
}

function buildQueryString(params: Record<string, string | undefined>): string {
  const query = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    const normalized = value?.trim();
    if (normalized) {
      query.set(key, normalized);
    }
  });
  const rendered = query.toString();
  return rendered ? `?${rendered}` : "";
}

async function fetchWithAuth(path: string, init?: RequestInit, allowRefresh = true): Promise<Response> {
  let response: Response;
  try {
    response = await fetch(`${API_URL}${path}`, {
      ...init,
      headers: buildHeaders(init, getToken()),
    });
  } catch (error) {
    throw normalizeClientError(error);
  }

  if (response.status !== 401 || !allowRefresh) {
    return response;
  }

  const nextAccessToken = await refreshAccessToken();
  if (!nextAccessToken) {
    return response;
  }

  try {
    return await fetch(`${API_URL}${path}`, {
      ...init,
      headers: buildHeaders(init, nextAccessToken),
    });
  } catch (error) {
    throw normalizeClientError(error);
  }
}

async function getErrorMessage(response: Response): Promise<string> {
  const contentType = response.headers.get("content-type") ?? "";
  if (contentType.includes("application/json")) {
    const payload = (await response.json().catch(() => null)) as
      | { detail?: string | Array<{ loc?: Array<string | number>; msg?: string }>; message?: string }
      | null;
    if (Array.isArray(payload?.detail)) {
      return payload.detail
        .map((item) => {
          const field = item.loc?.filter((part) => part !== "body").join(".");
          return field ? `${field}: ${item.msg}` : item.msg;
        })
        .filter(Boolean)
        .join(" | ");
    }
    if (typeof payload?.detail === "string") {
      return payload.detail;
    }
    if (payload?.message) {
      return payload.message;
    }
  }

  const message = (await response.text()).trim();
  return message || "İşlem tamamlanamadı.";
}

async function request<T>(path: string, init?: RequestInit, fallback?: T): Promise<T> {
  try {
    const response = await fetchWithAuth(path, init);
    if (!response.ok) {
      const message = await getErrorMessage(response);
      if (response.status === 401) {
        setToken(null);
        redirectToLogin();
        throw new AuthError(message || "Oturum süresi doldu. Lütfen tekrar giriş yapın.");
      }
      throw new Error(message);
    }
    return (await response.json()) as T;
  } catch (error) {
    if (ENABLE_API_FALLBACKS && fallback !== undefined && !(error instanceof AuthError)) {
      return fallback;
    }
    throw normalizeClientError(error);
  }
}

export async function login(email: string, password: string): Promise<void> {
  const response = await request<{ access_token: string; refresh_token: string }>("/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
  setSession(response.access_token, response.refresh_token);
}

export function getCurrentUser(): Promise<CurrentUser> {
  return request("/auth/me");
}

export function logout(): void {
  setToken(null);
}

export function getDashboardSummary(): Promise<DashboardSummary> {
  return request("/dashboard/summary", undefined, mockDashboard);
}

export function getDocuments(filters?: DocumentListFilters): Promise<DocumentListItem[]> {
  return request(
    `/documents${buildQueryString({
      search: filters?.search,
      document_status: filters?.document_status,
      document_type: filters?.document_type,
      account_code: filters?.account_code,
      limit: filters?.limit ? String(filters.limit) : undefined,
    })}`,
    undefined,
    mockDocuments,
  );
}

export function getChartAccounts(search?: string): Promise<ChartAccount[]> {
  return request(
    `/accounting/accounts${buildQueryString({
      search,
      limit: "30",
    })}`,
    undefined,
    [],
  );
}

export function getAccountPlanSummary(filters?: AccountPlanSummaryFilters): Promise<AccountPlanSummary> {
  return request(
    `/accounting/account-plan-summary${buildQueryString({
      start_date: filters?.start_date,
      end_date: filters?.end_date,
      date_basis: filters?.date_basis,
    })}`,
    undefined,
    mockAccountPlanSummary,
  );
}

export function getDocument(id: string): Promise<DocumentDetail> {
  return request(`/documents/${id}`, undefined, mockDocumentDetail);
}

export function getActivityLogs(documentId?: string): Promise<ActivityLog[]> {
  const query = documentId ? `?document_id=${documentId}` : "";
  return request(`/activity/logs${query}`, undefined, []);
}

export function getCounterparties(filters?: CounterpartyFilters): Promise<Counterparty[]> {
  return request(
    `/counterparties${buildQueryString({
      search: filters?.search,
      counterparty_type: filters?.counterparty_type,
      account_code: filters?.account_code,
      limit: filters?.limit ? String(filters.limit) : undefined,
    })}`,
    undefined,
    mockCounterparties,
  );
}

export function getCounterparty(id: string): Promise<CounterpartyDetail> {
  return request(`/counterparties/${id}`, undefined, mockCounterpartyDetail);
}

export async function uploadDocument(
  file: File,
  autoProcess = false,
): Promise<{ document_id: number; job?: { status: string; error?: string } }> {
  const formData = new FormData();
  formData.append("file", file);
  const response = await fetchWithAuth(`/documents/upload?auto_process=${autoProcess ? "true" : "false"}`, {
    method: "POST",
    body: formData,
  });
  if (!response.ok) {
    const message = await getErrorMessage(response);
    if (response.status === 401) {
      setToken(null);
      redirectToLogin();
      throw new AuthError(message || "Oturum süresi doldu. Lütfen tekrar giriş yapın.");
    }
    throw new Error(message);
  }
  return (await response.json()) as { document_id: number };
}

export async function reviewDocument(id: number, payload: Record<string, unknown>): Promise<void> {
  await request(`/documents/${id}/review`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export async function reprocessDocument(id: number): Promise<{ message: string }> {
  return request(`/documents/${id}/reprocess`, {
    method: "POST",
  });
}

export async function scanDocument(
  id: number,
): Promise<{ document_id: number; job?: { status: string; error?: string } }> {
  return request(`/documents/${id}/scan`, {
    method: "POST",
  });
}

export function getJobStatus(id: number): Promise<DocumentJobStatus> {
  return request(`/jobs/${id}`);
}

export async function getDocumentFileBlob(
  documentId: number,
  fileId: number,
  disposition: "inline" | "attachment" = "inline",
): Promise<Blob> {
  const response = await fetchWithAuth(
    `/documents/${documentId}/files/${fileId}${buildQueryString({ disposition })}`,
  );
  if (!response.ok) {
    const message = await getErrorMessage(response);
    if (response.status === 401) {
      setToken(null);
      redirectToLogin();
      throw new AuthError(message || "Oturum süresi doldu. Lütfen tekrar giriş yapın.");
    }
    throw new Error(message);
  }
  return response.blob();
}

export async function getDocumentPreviewBlob(documentId: number): Promise<Blob> {
  const response = await fetchWithAuth(`/documents/${documentId}/preview`);
  if (!response.ok) {
    const message = await getErrorMessage(response);
    if (response.status === 401) {
      setToken(null);
      redirectToLogin();
      throw new AuthError(message || "Oturum süresi doldu. Lütfen tekrar giriş yapın.");
    }
    throw new Error(message);
  }
  return response.blob();
}

export async function downloadDocumentFile(
  documentId: number,
  fileId: number,
  filename: string,
): Promise<void> {
  const blob = await getDocumentFileBlob(documentId, fileId, "attachment");
  const blobUrl = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = blobUrl;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(blobUrl);
}

export async function sendTestEmail(): Promise<void> {
  await request("/settings/test-email", { method: "POST" });
}

export function getMailSettings(): Promise<MailSettings> {
  return request("/settings/mail-config");
}

export async function updateMailSettings(payload: MailSettingsPayload): Promise<MailSettings> {
  return request("/settings/mail-config", {
    method: "PUT",
    body: JSON.stringify(payload),
  });
}

export async function sendTestEmailTo(recipientEmail: string): Promise<{ message: string }> {
  return request("/settings/test-email", {
    method: "POST",
    body: JSON.stringify({ recipient_email: recipientEmail }),
  });
}

export function getSystemSettings(): Promise<SystemSettings> {
  return request("/settings/system-config");
}

export async function updateSystemSettings(payload: SystemSettingsPayload): Promise<SystemSettings> {
  return request("/settings/system-config", {
    method: "PUT",
    body: JSON.stringify(payload),
  });
}

export function getIntegrationSettings(): Promise<IntegrationSettings> {
  return request("/settings/integration-config");
}

export async function updateIntegrationSettings(
  payload: IntegrationSettingsPayload,
): Promise<IntegrationSettings> {
  return request("/settings/integration-config", {
    method: "PUT",
    body: JSON.stringify(payload),
  });
}

export function getCompanyUsers(): Promise<CompanyUserRecord[]> {
  return request("/users");
}

export async function createCompanyUser(payload: CompanyUserCreatePayload): Promise<CompanyUserRecord> {
  return request("/users", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function updateCompanyUser(
  userId: number,
  payload: CompanyUserUpdatePayload,
): Promise<CompanyUserRecord> {
  return request(`/users/${userId}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export async function exportDocumentToAccounting(
  documentId: number,
): Promise<DocumentDetail["exports"][number]> {
  return request(`/documents/${documentId}/export`, {
    method: "POST",
  });
}
