export interface Agent {
  id: string;
  name: string;
  description?: string;
  model?: string;
  status: AgentStatus;
  config?: AgentConfig;
  createdAt: string;
  updatedAt: string;
}

export type AgentStatus = 'active' | 'inactive' | 'error' | 'provisioning';

export interface AgentConfig {
  model?: string;
  temperature?: number;
  maxTokens?: number;
  systemPrompt?: string;
  tools?: ToolConfig[];
  metadata?: Record<string, unknown>;
}

export interface ToolConfig {
  name: string;
  type: string;
  description?: string;
  parameters?: Record<string, unknown>;
}

export interface AgentFleet {
  agents: Agent[];
  total: number;
  page?: number;
  pageSize?: number;
}

export interface Workflow {
  id: string;
  name: string;
  description?: string;
  steps: WorkflowStep[];
  status: WorkflowStatus;
  triggers?: WorkflowTrigger[];
  createdAt: string;
  updatedAt: string;
}

export type WorkflowStatus = 'active' | 'inactive' | 'draft' | 'running' | 'error';

export interface WorkflowStep {
  id: string;
  name: string;
  type: string;
  config?: Record<string, unknown>;
  dependsOn?: string[];
}

export interface WorkflowTrigger {
  type: string;
  config?: Record<string, unknown>;
}

export interface WorkflowRun {
  id: string;
  workflowId: string;
  status: WorkflowRunStatus;
  input?: Record<string, unknown>;
  output?: Record<string, unknown>;
  error?: string;
  startedAt: string;
  completedAt?: string;
}

export type WorkflowRunStatus = 'pending' | 'running' | 'completed' | 'failed' | 'cancelled';

export interface WorkflowValidation {
  valid: boolean;
  errors?: ValidationError[];
  warnings?: ValidationError[];
}

export interface ValidationError {
  path: string;
  message: string;
  code?: string;
}

export interface WorkflowImport {
  workflow: Workflow;
  conflicts?: string[];
}

export interface ListParams {
  page?: number;
  pageSize?: number;
  search?: string;
  status?: string;
  sortBy?: string;
  sortOrder?: 'asc' | 'desc';
}

export interface PaginatedResponse<T> {
  data: T[];
  total: number;
  page: number;
  pageSize: number;
  totalPages: number;
}

export interface ApiResponse<T> {
  data: T;
  status: number;
  message?: string;
}

export interface StreamEvent {
  event: string;
  data: unknown;
  id?: string;
  timestamp: string;
}

export interface ClientConfig {
  baseUrl: string;
  apiKey?: string;
  timeout?: number;
  retries?: number;
  retryDelay?: number;
  headers?: Record<string, string>;
}
