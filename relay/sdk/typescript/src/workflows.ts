import { RelayClient } from './client';
import {
  Workflow,
  WorkflowRun,
  WorkflowStatus,
  WorkflowValidation,
  WorkflowImport,
  WorkflowStep,
  WorkflowTrigger,
  ListParams,
  PaginatedResponse,
} from './types';

export class WorkflowsClient {
  constructor(private client: RelayClient) {}

  async list(params?: ListParams): Promise<PaginatedResponse<Workflow>> {
    const response = await this.client.get<PaginatedResponse<Workflow>>(
      '/workflows',
      this.client.buildQueryString(params)
    );
    return response.data;
  }

  async get(id: string): Promise<Workflow> {
    const response = await this.client.get<Workflow>(`/workflows/${id}`);
    return response.data;
  }

  async create(data: {
    name: string;
    description?: string;
    steps: WorkflowStep[];
    triggers?: WorkflowTrigger[];
  }): Promise<Workflow> {
    const response = await this.client.post<Workflow>('/workflows', data);
    return response.data;
  }

  async update(
    id: string,
    data: {
      name?: string;
      description?: string;
      steps?: WorkflowStep[];
      triggers?: WorkflowTrigger[];
    }
  ): Promise<Workflow> {
    const response = await this.client.put<Workflow>(`/workflows/${id}`, data);
    return response.data;
  }

  async delete(id: string): Promise<void> {
    await this.client.delete(`/workflows/${id}`);
  }

  async run(
    id: string,
    input?: Record<string, unknown>
  ): Promise<WorkflowRun> {
    const response = await this.client.post<WorkflowRun>(
      `/workflows/${id}/run`,
      { input }
    );
    return response.data;
  }

  async validate(workflow: Partial<Workflow>): Promise<WorkflowValidation> {
    const response = await this.client.post<WorkflowValidation>(
      '/workflows/validate',
      workflow
    );
    return response.data;
  }

  async importWorkflow(
    definition: Record<string, unknown>
  ): Promise<WorkflowImport> {
    const response = await this.client.post<WorkflowImport>(
      '/workflows/import',
      definition
    );
    return response.data;
  }

  async exportWorkflow(id: string): Promise<Record<string, unknown>> {
    const response = await this.client.get<Record<string, unknown>>(
      `/workflows/${id}/export`
    );
    return response.data;
  }

  async getRuns(
    workflowId: string,
    params?: ListParams
  ): Promise<PaginatedResponse<WorkflowRun>> {
    const response = await this.client.get<PaginatedResponse<WorkflowRun>>(
      `/workflows/${workflowId}/runs`,
      this.client.buildQueryString(params)
    );
    return response.data;
  }

  async getRun(workflowId: string, runId: string): Promise<WorkflowRun> {
    const response = await this.client.get<WorkflowRun>(
      `/workflows/${workflowId}/runs/${runId}`
    );
    return response.data;
  }

  async cancelRun(workflowId: string, runId: string): Promise<WorkflowRun> {
    const response = await this.client.post<WorkflowRun>(
      `/workflows/${workflowId}/runs/${runId}/cancel`
    );
    return response.data;
  }

  async activate(id: string): Promise<Workflow> {
    const response = await this.client.post<Workflow>(`/workflows/${id}/activate`);
    return response.data;
  }

  async deactivate(id: string): Promise<Workflow> {
    const response = await this.client.post<Workflow>(`/workflows/${id}/deactivate`);
    return response.data;
  }

  async duplicate(
    id: string,
    data?: { name?: string }
  ): Promise<Workflow> {
    const response = await this.client.post<Workflow>(
      `/workflows/${id}/duplicate`,
      data
    );
    return response.data;
  }

  async getStatus(id: string): Promise<WorkflowStatus> {
    const response = await this.client.get<{ status: WorkflowStatus }>(
      `/workflows/${id}/status`
    );
    return response.data.status;
  }
}
