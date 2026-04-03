import type {
  ActivityLog,
  Counterparty,
  CounterpartyDetail,
  DashboardSummary,
  DocumentDetail,
  DocumentListItem,
  MailSettings,
  MailSettingsPayload,
} from "./types";
import {
  mockCounterparties,
  mockCounterpartyDetail,
  mockDashboard,
  mockDocumentDetail,
  mockDocuments,
} from "./mockData";

const API_URL = import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000/api";
const ACCESS_STORAGE_KEY = "onmuhasebe_access_token";
const REFRESH_STORAGE_KEY = "onmuhasebe_refresh_token";

class AuthError extends Error {}


function normalizeClientError(error: unknown): Error {
  if (error instanceof Error) {
    if (error.message === "Failed to fetch") {
      return new Error("Sunucuya baglanilamadi. Backend uygulamasinin calistigini kontrol edin.");
    }
    return error;
  }
  return new Error("Beklenmeyen bir istemci hatasi olustu.");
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
      | { detail?: string; message?: string }
      | null;
    if (payload?.detail) {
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
        throw new AuthError(message || "Oturum suresi doldu. Lutfen tekrar giris yapin.");
      }
      throw new Error(message);
    }
    return (await response.json()) as T;
  } catch (error) {
    if (fallback !== undefined && !(error instanceof AuthError)) {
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

export function logout(): void {
  setToken(null);
}

export function getDashboardSummary(): Promise<DashboardSummary> {
  return request("/dashboard/summary", undefined, mockDashboard);
}

export function getDocuments(): Promise<DocumentListItem[]> {
  return request("/documents", undefined, mockDocuments);
}

export function getDocument(id: string): Promise<DocumentDetail> {
  return request(`/documents/${id}`, undefined, mockDocumentDetail);
}

export function getActivityLogs(documentId?: string): Promise<ActivityLog[]> {
  const query = documentId ? `?document_id=${documentId}` : "";
  return request(`/activity/logs${query}`, undefined, []);
}

export function getCounterparties(): Promise<Counterparty[]> {
  return request("/counterparties", undefined, mockCounterparties);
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
      throw new AuthError(message || "Oturum suresi doldu. Lutfen tekrar giris yapin.");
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
