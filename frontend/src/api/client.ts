const API_BASE = '/api';

export function getToken(): string | null {
  return localStorage.getItem('retenx_token');
}

export function setToken(token: string): void {
  localStorage.setItem('retenx_token', token);
}

export function clearToken(): void {
  localStorage.removeItem('retenx_token');
  localStorage.removeItem('retenx_user');
}

export async function apiFetch<T = any>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getToken();
  const headers: Record<string, string> = {
    ...(options.headers as Record<string, string> || {}),
  };
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }
  if (!(options.body instanceof FormData) && !headers['Content-Type']) {
    headers['Content-Type'] = 'application/json';
  }

  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  if (res.status === 401) {
    clearToken();
    throw new Error('Session expired. Please sign in again.');
  }
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || 'Request failed');
  }
  return res.json();
}

export async function downloadReport(fmt: 'pdf' | 'xlsx' | 'csv'): Promise<void> {
  const token = getToken();
  const res = await fetch(`${API_BASE}/reports/export/${fmt}`, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });
  if (!res.ok) throw new Error('Failed to download report');
  const blob = await res.blob();
  const url = window.URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download =
    fmt === 'pdf'
      ? 'RETENX_Executive_Intelligence_Report.pdf'
      : fmt === 'xlsx'
      ? 'RETENX_Executive_Analytics_Workbook.xlsx'
      : 'RETENX_Customer_Risk_Report.csv';
  document.body.appendChild(a);
  a.click();
  a.remove();
  window.URL.revokeObjectURL(url);
}
