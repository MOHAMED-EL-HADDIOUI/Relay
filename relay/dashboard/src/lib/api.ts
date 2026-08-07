const API_BASE = process.env.NEXT_PUBLIC_API_URL || "";
const API_TOKEN = process.env.NEXT_PUBLIC_API_TOKEN || "";

async function fetchApi<T>(endpoint: string, options?: RequestInit): Promise<T> {
  const url = `${API_BASE}${endpoint}`;
  const res = await fetch(url, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(API_TOKEN ? { Authorization: `Bearer ${API_TOKEN}` } : {}),
      ...options?.headers,
    },
  });

  if (!res.ok) {
    throw new Error(`API error: ${res.status} ${res.statusText}`);
  }

  return res.json();
}

// ── Root / Health ─────────────────────────────────────────────────────────────
export interface SystemStatus {
  status: string;
  version: string;
  modules: Record<string, boolean>;
}

export async function getStatus() {
  return fetchApi<SystemStatus>("/api/v3/health");
}

export async function getHealth() {
  return fetchApi<{ status: string; version: string; services: Record<string, string> }>("/health");
}

// ── Agents ────────────────────────────────────────────────────────────────────
export async function getAgents() {
  return fetchApi<any[]>("/api/v3/agents");
}

export interface FleetOverview {
  total: number;
  by_type: Record<string, number>;
  by_status: Record<string, number>;
  supervisor_agents: number;
}

export async function getFleetOverview() {
  return fetchApi<FleetOverview>("/api/v3/agents/fleet");
}

// ── Workflows ─────────────────────────────────────────────────────────────────
export async function getWorkflows() {
  return fetchApi<{ workflows: any[]; total: number }>("/api/v3/workflows/list");
}

export async function getWorkflowRuns() {
  return fetchApi<{ runs: any[]; total: number }>("/api/v3/workflows/runs");
}

export async function runWorkflow(name: string, inputs?: Record<string, any>) {
  return fetchApi<any>("/api/v3/workflows/run", {
    method: "POST",
    body: JSON.stringify({ name, inputs: inputs || {} }),
  });
}

// ── Governance ────────────────────────────────────────────────────────────────
export async function getPolicies() {
  return fetchApi<{ global: any[]; policies: Record<string, any> }>("/api/v3/policies");
}

export async function getBudgets() {
  return fetchApi<{ daily_usage: Record<string, any>; monthly_usage: Record<string, any> }>("/api/v3/budgets");
}

// ── Secrets ───────────────────────────────────────────────────────────────────
export async function getSecrets() {
  return fetchApi<string[]>("/api/v3/secrets");
}

// ── Approvals ─────────────────────────────────────────────────────────────────
export async function getApprovals() {
  return fetchApi<any[]>("/api/v1/approvals");
}

// ── Metrics ───────────────────────────────────────────────────────────────────
export async function getMetricsSummary() {
  return fetchApi<{ uptime_seconds: number; version: string }>("/metrics/summary");
}

export async function getPrometheusMetrics() {
  const res = await fetch(`${API_BASE}/metrics`);
  return res.text();
}

// ── Control Plane ─────────────────────────────────────────────────────────────
export async function getOrganizations() {
  return fetchApi<{ organizations: any[]; total: number }>("/api/cloud/v1/control-plane/organizations");
}

export async function getDeployments(orgId?: string) {
  const params = orgId ? `?org_id=${orgId}` : "";
  return fetchApi<{ deployments: any[]; total: number }>(`/api/cloud/v1/control-plane/deployments${params}`);
}

export async function getUsage(orgId?: string) {
  const params = orgId ? `?org_id=${orgId}` : "";
  return fetchApi<{ usage: any }>(`/api/cloud/v1/control-plane/usage${params}`);
}

export async function getAuditLog(params?: { limit?: number; offset?: number; org_id?: string }) {
  const query = new URLSearchParams();
  if (params?.limit) query.set("limit", String(params.limit));
  if (params?.offset) query.set("offset", String(params.offset));
  if (params?.org_id) query.set("org_id", params.org_id);
  return fetchApi<{ entries: any[]; total: number }>(`/api/cloud/v1/control-plane/audit?${query.toString()}`);
}

export async function getFleet() {
  return fetchApi<{ agents: any[]; total: number; online: number }>("/api/cloud/v1/control-plane/fleet");
}

export async function getTeams() {
  return fetchApi<{ teams: any[]; total: number }>("/api/cloud/v1/control-plane/teams");
}

export async function getUsers() {
  return fetchApi<{ users: any[]; total: number }>("/api/cloud/v1/control-plane/users");
}

// ── Bench ─────────────────────────────────────────────────────────────────────
export interface BenchScores {
  latest_scores?: {
    run_id: string;
    overall_accuracy: number;
    avg_score: number;
    per_category: Record<string, number>;
  } | null;
  runs: number;
}

export async function getBenchScores() {
  return fetchApi<BenchScores>("/api/v3/bench/scores");
}

export async function getBenchRuns() {
  return fetchApi<{ runs: any[]; total: number }>("/api/v3/bench/runs");
}

// ── Stress / Reliability ──────────────────────────────────────────────────────
export interface StressScores {
  latest_score?: {
    overall_score: number;
    grade: string;
    breakdown: Record<string, number>;
  } | null;
  run_id?: string;
  runs: number;
}

export async function getStressScores() {
  return fetchApi<StressScores>("/api/v3/stress/scores");
}

export async function getStressRuns() {
  return fetchApi<{ runs: any[]; total: number }>("/api/v3/stress/runs");
}

// ── Plugins ───────────────────────────────────────────────────────────────────
export async function getPlugins() {
  return fetchApi<{ plugins: any[]; count: number }>("/api/v4/plugins");
}

// ── SSO ───────────────────────────────────────────────────────────────────────
export async function getSSOProviders() {
  return fetchApi<{ providers: Record<string, string[]> }>("/api/v3/auth/sso/providers");
}

export async function getSSOSessions() {
  return fetchApi<{ sessions: any[]; total: number }>("/api/v3/auth/sso/sessions");
}