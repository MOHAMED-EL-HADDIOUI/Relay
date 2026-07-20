const API_BASE = process.env.NEXT_PUBLIC_API_URL || "";

interface ApiResponse<T> {
  data: T;
  error?: string;
}

async function fetchApi<T>(endpoint: string, options?: RequestInit): Promise<T> {
  const url = `${API_BASE}${endpoint}`;
  const res = await fetch(url, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...options?.headers,
    },
  });

  if (!res.ok) {
    throw new Error(`API error: ${res.status} ${res.statusText}`);
  }

  return res.json();
}

// ── Root / Health ─────────────────────────────────────────────────────────────
export async function getStatus() {
  return fetchApi<{ service: string; version: string; status: string; modules: Record<string, string> }>("/");
}

export async function getHealth() {
  return fetchApi<{ status: string; version: string; services: Record<string, string> }>("/health");
}

// ── Agents ────────────────────────────────────────────────────────────────────
export async function getAgents() {
  return fetchApi<{ agents: any[] }>("/api/v3/agents");
}

export async function getAgentFleet() {
  return fetchApi<{ fleet: any[]; total: number }>("/api/v3/agents/fleet");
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
  return fetchApi<{ policies: any[] }>("/api/v3/governance/policies");
}

export async function getBudgets() {
  return fetchApi<{ budgets: any[] }>("/api/v3/governance/budgets");
}

// ── Secrets ───────────────────────────────────────────────────────────────────
export async function getSecrets() {
  return fetchApi<{ secrets: any[] }>("/api/v3/secrets");
}

// ── Approvals ─────────────────────────────────────────────────────────────────
export async function getApprovals() {
  return fetchApi<{ pending: any[] }>("/api/v3/safety/approvals");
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
export async function getBenchScores() {
  return fetchApi<{ latest_scores: Record<string, number>; trend: string }>("/api/v3/bench/scores");
}

export async function getBenchRuns() {
  return fetchApi<{ runs: any[]; total: number }>("/api/v3/bench/runs");
}

// ── Stress / Reliability ──────────────────────────────────────────────────────
export async function getStressScores() {
  return fetchApi<{ latest_score: Record<string, any>; trend: string }>("/api/v3/stress/scores");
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
