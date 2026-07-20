import { RelayClient } from './client';
import { AgentsClient } from './agents';
import { WorkflowsClient } from './workflows';
import { ClientConfig } from './types';

export class Relay {
  public readonly agents: AgentsClient;
  public readonly workflows: WorkflowsClient;
  private client: RelayClient;

  constructor(config: ClientConfig) {
    this.client = new RelayClient(config);
    this.agents = new AgentsClient(this.client);
    this.workflows = new WorkflowsClient(this.client);
  }

  get clientRef(): RelayClient {
    return this.client;
  }
}

export { RelayClient } from './client';
export { AgentsClient } from './agents';
export { WorkflowsClient } from './workflows';
export {
  RelayError,
  AuthenticationError,
  ForbiddenError,
  NotFoundError,
  ValidationError,
  RateLimitError,
  ConflictError,
  TimeoutError,
  NetworkError,
  isRelayError,
  createErrorFromStatus,
} from './exceptions';
export type {
  Agent,
  AgentStatus,
  AgentConfig,
  AgentFleet,
  ToolConfig,
  Workflow,
  WorkflowStatus,
  WorkflowStep,
  WorkflowTrigger,
  WorkflowRun,
  WorkflowRunStatus,
  WorkflowValidation,
  WorkflowImport,
  ValidationError as ValidationErrorType,
  ListParams,
  PaginatedResponse,
  ApiResponse,
  StreamEvent,
  ClientConfig,
} from './types';
