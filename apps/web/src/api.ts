export type Target = {
  id: number;
  url: string;
  name: string;
  is_active: boolean;
  last_status: string | null;
  last_latency_ms: number | null;
  last_status_code: number | null;
  updated_at: string | null;
};

export type Check = {
  id: number;
  target_id: number;
  ok: boolean;
  status_code: number | null;
  latency_ms: number | null;
  error: string | null;
  checked_at: string;
};

export type Summary = {
  total_targets: number;
  up: number;
  down: number;
  unknown: number;
  p50_latency_ms: number | null;
  p95_latency_ms: number | null;
  checks_last_hour: number;
};

const API_BASE = import.meta.env.VITE_API_BASE ?? "";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
    ...init,
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    const detail = body.detail;
    const message =
      typeof detail === "string"
        ? detail
        : Array.isArray(detail)
          ? detail.map((d: { msg?: string }) => d.msg ?? JSON.stringify(d)).join(", ")
          : `Request failed (${res.status})`;
    throw new Error(message);
  }
  return res.json() as Promise<T>;
}

export const api = {
  summary: () => request<Summary>("/api/summary"),
  targets: () => request<Target[]>("/api/targets"),
  checks: (id: number, limit = 60) =>
    request<Check[]>(`/api/targets/${id}/checks?limit=${limit}`),
  suggest: (url: string, name: string) =>
    request<Target>("/api/targets", {
      method: "POST",
      body: JSON.stringify({ url, name }),
    }),
};
