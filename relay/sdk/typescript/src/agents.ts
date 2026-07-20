import { RelayClient } from './client';
import {
  Agent,
  AgentFleet,
  AgentStatus,
  AgentConfig,
  ListParams,
  PaginatedResponse,
} from './types';
import { NotFoundError } from './exceptions';

export class AgentsClient {
  constructor(private client: RelayClient) {}

  async list(params?: ListParams): Promise<PaginatedResponse<Agent>> {
    const response = await this.client.get<PaginatedResponse<Agent>>(
      '/agents',
      this.client.buildQueryString(params)
    );
    return response.data;
  }

  async get(id: string): Promise<Agent> {
    const response = await this.client.get<Agent>(`/agents/${id}`);
    return response.data;
  }

  async create(data: {
    name: string;
    description?: string;
    config?: AgentConfig;
  }): Promise<Agent> {
    const response = await this.client.post<Agent>('/agents', data);
    return response.data;
  }

  async update(
    id: string,
    data: {
      name?: string;
      description?: string;
      config?: AgentConfig;
    }
  ): Promise<Agent> {
    const response = await this.client.put<Agent>(`/agents/${id}`, data);
    return response.data;
  }

  async delete(id: string): Promise<void> {
    await this.client.delete(`/agents/${id}`);
  }

  async fleet(params?: ListParams): Promise<AgentFleet> {
    const response = await this.client.get<AgentFleet>(
      '/agents/fleet',
      this.client.buildQueryString(params)
    );
    return response.data;
  }

  async status(id: string): Promise<AgentStatus> {
    const response = await this.client.get<{ status: AgentStatus }>(
      `/agents/${id}/status`
    );
    return response.data.status;
  }

  async activate(id: string): Promise<Agent> {
    const response = await this.client.post<Agent>(`/agents/${id}/activate`);
    return response.data;
  }

  async deactivate(id: string): Promise<Agent> {
    const response = await this.client.post<Agent>(`/agents/${id}/deactivate`);
    return response.data;
  }

  async updateConfig(id: string, config: AgentConfig): Promise<Agent> {
    const response = await this.client.patch<Agent>(`/agents/${id}/config`, config);
    return response.data;
  }

  async bulkDelete(ids: string[]): Promise<void> {
    await this.client.post('/agents/bulk-delete', { ids });
  }

  async bulkUpdate(
    ids: string[],
    data: { status?: AgentStatus; config?: AgentConfig }
  ): Promise<Agent[]> {
    const response = await this.client.post<{ agents: Agent[] }>(
      '/agents/bulk-update',
      { ids, ...data }
    );
    return response.data.agents;
  }
}
