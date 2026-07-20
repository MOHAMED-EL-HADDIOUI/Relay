const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1';

export interface Task {
  task_id: string;
  task: string;
  status: string;
  result?: string;
  error?: string;
  created_at: string;
  updated_at: string;
}

export interface TraceEvent {
  event_id: string;
  task_id: string;
  step: number;
  event: string;
  tool?: string;
  duration_ms?: number;
  success: boolean;
  timestamp: string;
}

export interface Approval {
  task_id: string;
  step_id: number;
  action: string;
  tool: string;
  risk_level: string;
  created_at: string;
}

export interface Memory {
  content: string;
  score: number;
  metadata: Record<string, unknown>;
}

export const api = {
  async getTasks(): Promise<Task[]> {
    const res = await fetch(`${API_BASE}/tasks`);
    return res.json();
  },

  async getTask(id: string): Promise<Task> {
    const res = await fetch(`${API_BASE}/tasks/${id}`);
    return res.json();
  },

  async createTask(task: string): Promise<{ task_id: string; status: string }> {
    const res = await fetch(`${API_BASE}/tasks`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ task }),
    });
    return res.json();
  },

  async cancelTask(id: string): Promise<void> {
    await fetch(`${API_BASE}/tasks/${id}/cancel`, { method: 'POST' });
  },

  async getTrace(id: string): Promise<{ traces: TraceEvent[]; transitions: unknown[] }> {
    const res = await fetch(`${API_BASE}/tasks/${id}/trace`);
    return res.json();
  },

  async getApprovals(): Promise<Approval[]> {
    const res = await fetch(`${API_BASE}/approvals`);
    return res.json();
  },

  async submitApproval(taskId: string, decision: string, reason?: string): Promise<void> {
    await fetch(`${API_BASE}/tasks/${taskId}/approval`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ decision, reason }),
    });
  },

  async searchMemory(query: string, k?: number): Promise<Memory[]> {
    const res = await fetch(`${API_BASE}/memory/search`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ query, k: k || 5 }),
    });
    return res.json();
  },

  async getMetrics(): Promise<Record<string, unknown>> {
    const res = await fetch(`${API_BASE}/metrics`);
    return res.json();
  },

  async healthCheck(): Promise<{ status: string }> {
    const res = await fetch(`${API_BASE}/health`);
    return res.json();
  },
};
