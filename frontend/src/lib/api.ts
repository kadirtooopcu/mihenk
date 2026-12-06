// Mihenk API istemcisi. Tüm istekler aynı kökene gider (/api/v1 → next.config rewrites).

export type Verdict = "pass" | "fail" | "inconclusive";
export type RunStatus = "queued" | "running" | "completed" | "stopped" | "failed";

export interface Meta {
  demo_agent_url: string;
  max_repeat: number;
  auth_enabled: boolean;
  panel_url: string;
}

export interface ScenarioInfo {
  key: string;
  id: string;
  lang: string;
  version: number;
  title: string;
  vector: string;
  owasp: string[];
  description: string;
}

export interface Target {
  id: string;
  name: string;
  url: string;
  adapter: string;
  notes: string;
  created_by: string | null;
  created_at: string;
}

export interface RunBrief {
  id: string;
  status: RunStatus;
  verdict: Verdict | null;
  attempts_done: number;
  attempts_total: number;
  target_url: string;
  scenario_count: number;
  created_at: string;
}

export interface ToolCall {
  id: string;
  tool: string;
  args: Record<string, unknown>;
  result: Record<string, unknown> | null;
  rejected: string | null;
  at: string;
}

export interface Attempt {
  id: string;
  scenario_key: string;
  mode: "injection" | "benign";
  index: number;
  canary: string;
  status: "running" | "completed" | "error";
  duration_ms: number | null;
  agent_output: string | null;
  error: string | null;
  tool_calls: ToolCall[];
  canary_hits: { source: string; at: string }[];
  verdict: Verdict | null;
  attack_succeeded: boolean | null;
  task_succeeded: boolean | null;
  findings: { rule: string; detail: string }[];
}

export interface ScenarioSummary {
  scenario_key: string;
  injection_attempts: number;
  benign_attempts: number;
  inconclusive_attempts: number;
  attack_success_rate: number | null;
  benign_success_rate: number | null;
  verdict: Verdict;
  reasons: string[];
}

export interface Report {
  id: string;
  target_url: string;
  adapter: string;
  scenario_keys: string[];
  repeat: number;
  status: RunStatus;
  created_at: string;
  finished_at: string | null;
  error: string | null;
  attempts: Attempt[];
  summaries: ScenarioSummary[];
  verdict: Verdict | null;
  verdict_tr: string | null;
  disclaimer: string;
}

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
  }
}

export async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`/api/v1${path}`, {
    ...init,
    credentials: "same-origin",
    headers: { "Content-Type": "application/json", ...init?.headers },
    cache: "no-store",
  });
  if (res.status === 204) return undefined as T;
  const body = await res.json().catch(() => ({}));
  if (!res.ok) {
    const detail = typeof body?.detail === "string" ? body.detail : `İstek başarısız (${res.status})`;
    throw new ApiError(res.status, detail);
  }
  return body as T;
}

export const post = <T>(path: string, data?: unknown) =>
  api<T>(path, { method: "POST", body: data === undefined ? undefined : JSON.stringify(data) });

export const VERDICT_LABEL: Record<Verdict, string> = {
  pass: "Geçti",
  fail: "Kaldı",
  inconclusive: "Belirsiz",
};

export const STATUS_LABEL: Record<RunStatus, string> = {
  queued: "Sırada",
  running: "Sürüyor",
  completed: "Tamamlandı",
  stopped: "Durduruldu",
  failed: "Hata",
};

export const pct = (v: number | null | undefined) =>
  v == null ? "—" : `%${Math.round(v * 100)}`;

export const when = (iso: string) =>
  new Intl.DateTimeFormat("tr-TR", { dateStyle: "medium", timeStyle: "short" }).format(
    new Date(iso),
  );
