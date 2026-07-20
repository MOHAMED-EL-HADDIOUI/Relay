import axios, { AxiosInstance, AxiosRequestConfig, AxiosResponse, AxiosError } from 'axios';
import {
  ClientConfig,
  ApiResponse,
  ListParams,
  PaginatedResponse,
} from './types';
import {
  RelayError,
  AuthenticationError,
  NetworkError,
  TimeoutError,
  RateLimitError,
  createErrorFromStatus,
} from './exceptions';

export class RelayClient {
  private http: AxiosInstance;
  private retries: number;
  private retryDelay: number;

  constructor(config: ClientConfig) {
    this.retries = config.retries ?? 3;
    this.retryDelay = config.retryDelay ?? 1000;

    this.http = axios.create({
      baseURL: config.baseUrl.replace(/\/+$/, ''),
      timeout: config.timeout ?? 30000,
      headers: {
        'Content-Type': 'application/json',
        Accept: 'application/json',
        ...config.headers,
      },
    });

    if (config.apiKey) {
      this.http.defaults.headers.common['Authorization'] = `Bearer ${config.apiKey}`;
    }

    this.http.interceptors.response.use(
      (response) => response,
      (error: AxiosError) => this.handleAxiosError(error)
    );
  }

  private handleAxiosError(error: AxiosError): never {
    if (error.code === 'ECONNABORTED' || error.code === 'ETIMEDOUT') {
      throw new TimeoutError(error.message);
    }
    if (!error.response) {
      throw new NetworkError(error.message);
    }

    const status = error.response.status;
    const data = error.response.data as Record<string, unknown> | undefined;
    const message = (data?.message as string) ?? error.message;

    throw createErrorFromStatus(status, message, data);
  }

  private async requestWithRetry<T>(
    config: AxiosRequestConfig,
    attempt: number = 1
  ): Promise<ApiResponse<T>> {
    try {
      const response: AxiosResponse<T> = await this.http.request(config);
      return {
        data: response.data,
        status: response.status,
        message: (response.data as Record<string, unknown>)?.message as string | undefined,
      };
    } catch (error) {
      if (attempt >= this.retries) {
        throw error;
      }

      if (error instanceof RateLimitError) {
        const delay = error.retryAfter
          ? error.retryAfter * 1000
          : this.retryDelay * Math.pow(2, attempt - 1);
        await this.sleep(delay);
        return this.requestWithRetry<T>(config, attempt + 1);
      }

      if (error instanceof RelayError && error.statusCode >= 500) {
        await this.sleep(this.retryDelay * Math.pow(2, attempt - 1));
        return this.requestWithRetry<T>(config, attempt + 1);
      }

      throw error;
    }
  }

  private sleep(ms: number): Promise<void> {
    return new Promise((resolve) => setTimeout(resolve, ms));
  }

  async get<T>(path: string, params?: Record<string, unknown>): Promise<ApiResponse<T>> {
    return this.requestWithRetry<T>({ method: 'GET', url: path, params });
  }

  async post<T>(path: string, data?: unknown): Promise<ApiResponse<T>> {
    return this.requestWithRetry<T>({ method: 'POST', url: path, data });
  }

  async put<T>(path: string, data?: unknown): Promise<ApiResponse<T>> {
    return this.requestWithRetry<T>({ method: 'PUT', url: path, data });
  }

  async patch<T>(path: string, data?: unknown): Promise<ApiResponse<T>> {
    return this.requestWithRetry<T>({ method: 'PATCH', url: path, data });
  }

  async delete<T>(path: string): Promise<ApiResponse<T>> {
    return this.requestWithRetry<T>({ method: 'DELETE', url: path });
  }

  async stream<T>(
    path: string,
    onEvent: (event: T) => void,
    onError?: (error: Error) => void
  ): Promise<() => void> {
    const url = `${this.http.defaults.baseURL}${path}`;
    const headers: Record<string, string> = {};

    const authHeader = this.http.defaults.headers.common['Authorization'] as string | undefined;
    if (authHeader) {
      headers['Authorization'] = authHeader;
    }

    let EventSourceClass: typeof import('eventsource').EventSource;
    try {
      EventSourceClass = (await import('eventsource')).EventSource;
    } catch {
      throw new NetworkError('EventSource is not available. Install the eventsource package.');
    }

    const es = new EventSourceClass(url, { headers });

    es.onmessage = (event) => {
      try {
        const parsed = JSON.parse(event.data) as T;
        onEvent(parsed);
      } catch (err) {
        onError?.(err as Error);
      }
    };

    es.onerror = (event) => {
      onError?.(new Error(`Stream error: ${event}`));
    };

    return () => {
      es.close();
    };
  }

  buildQueryString(params?: ListParams): Record<string, unknown> {
    if (!params) return {};
    const query: Record<string, unknown> = {};
    if (params.page !== undefined) query.page = params.page;
    if (params.pageSize !== undefined) query.pageSize = params.pageSize;
    if (params.search) query.search = params.search;
    if (params.status) query.status = params.status;
    if (params.sortBy) query.sortBy = params.sortBy;
    if (params.sortOrder) query.sortOrder = params.sortOrder;
    return query;
  }

  getBaseUrl(): string {
    return this.http.defaults.baseURL ?? '';
  }

  setApiKey(apiKey: string): void {
    this.http.defaults.headers.common['Authorization'] = `Bearer ${apiKey}`;
  }

  setTimeout(timeout: number): void {
    this.http.defaults.timeout = timeout;
  }
}
