import type { HealthResponse } from '@/types/health';

const DEFAULT_TIMEOUT_MS = 8000;
let inMemoryCsrfToken: string | null = null;

export function setCsrfToken(token: string | null): void {
  inMemoryCsrfToken = token;
}

export function getCsrfToken(): string | null {
  if (typeof document !== 'undefined') {
    const match = document.cookie
      .split('; ')
      .find((row) => row.startsWith('staffora_csrf='));
    if (match) {
      return decodeURIComponent(match.split('=')[1] ?? '');
    }
  }
  return inMemoryCsrfToken;
}

export function getApiBaseUrl(): string {
  const configured = import.meta.env.VITE_API_BASE_URL as string | undefined;
  return (configured && configured.trim().replace(/\/+$/, '')) || 'http://localhost:8000/api/v1';
}

export class ApiClientError extends Error {
  public readonly kind: 'unavailable' | 'timeout' | 'unexpected' | 'http';
  public readonly status?: number;
  public readonly code?: string;

  constructor(
    kind: 'unavailable' | 'timeout' | 'unexpected' | 'http',
    message: string,
    status?: number,
    code?: string
  ) {
    super(message);
    this.kind = kind;
    this.status = status;
    this.code = code;
  }
}

async function requestJson<T>(
  method: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE',
  path: string,
  options: {
    body?: unknown;
    isFormData?: boolean;
    timeoutMs?: number;
    validate?: (payload: unknown) => payload is T;
    skipRefresh?: boolean;
  } = {}
): Promise<T> {
  const controller = new AbortController();
  const timeoutMs = options.timeoutMs ?? DEFAULT_TIMEOUT_MS;
  const timer = window.setTimeout(() => controller.abort(), timeoutMs);
  const url = `${getApiBaseUrl()}${path.startsWith('/') ? path : `/${path}`}`;

  const headers: Record<string, string> = { Accept: 'application/json' };
  if (options.body !== undefined && !options.isFormData) {
    headers['Content-Type'] = 'application/json';
  }
  if (method !== 'GET') {
    const csrf = getCsrfToken();
    if (csrf) {
      headers['X-CSRF-Token'] = csrf;
    }
  }

  try {
    const response = await fetch(url, {
      method,
      headers,
      credentials: 'include',
      body:
        options.body !== undefined
          ? options.isFormData
            ? (options.body as FormData)
            : JSON.stringify(options.body)
          : undefined,
      signal: controller.signal,
    });

    if (
      response.status === 401 &&
      !options.skipRefresh &&
      !path.startsWith('/auth/login') &&
      !path.startsWith('/auth/register') &&
      !path.startsWith('/auth/refresh')
    ) {
      const refreshed = await tryRefreshSession();
      if (refreshed) {
        return requestJson<T>(method, path, { ...options, skipRefresh: true });
      }
    }

    let payload: unknown = null;
    try {
      payload = await response.json();
    } catch {
      if (!response.ok) {
        throw new ApiClientError(
          'http',
          `Request failed with status ${response.status}.`,
          response.status
        );
      }
      throw new ApiClientError('unexpected', 'Backend returned an invalid JSON payload.');
    }

    if (!response.ok) {
      const errObj =
        typeof payload === 'object' && payload !== null && 'error' in payload
          ? (payload as { error?: { code?: string; message?: string } }).error
          : undefined;
      throw new ApiClientError(
        'http',
        errObj?.message || `Request failed with status ${response.status}.`,
        response.status,
        errObj?.code
      );
    }

    if (options.validate && !options.validate(payload)) {
      throw new ApiClientError('unexpected', 'Backend returned an unexpected response shape.');
    }

    return payload as T;
  } catch (err) {
    if (err instanceof ApiClientError) {
      throw err;
    }
    if (err instanceof DOMException && err.name === 'AbortError') {
      throw new ApiClientError('timeout', `Request timed out after ${timeoutMs}ms.`);
    }
    throw new ApiClientError('unavailable', 'Unable to reach the Staffora backend service.');
  } finally {
    window.clearTimeout(timer);
  }
}

async function tryRefreshSession(): Promise<boolean> {
  try {
    const headers: Record<string, string> = { Accept: 'application/json' };
    const csrf = getCsrfToken();
    if (csrf) {
      headers['X-CSRF-Token'] = csrf;
    }
    const res = await fetch(`${getApiBaseUrl()}/auth/refresh`, {
      method: 'POST',
      headers,
      credentials: 'include',
    });
    if (!res.ok) return false;
    const data = (await res.json()) as { csrf_token?: string };
    if (data.csrf_token) {
      setCsrfToken(data.csrf_token);
    }
    return true;
  } catch {
    return false;
  }
}

export function apiGet<T>(
  path: string,
  options: { timeoutMs?: number; validate?: (payload: unknown) => payload is T } = {}
): Promise<T> {
  return requestJson<T>('GET', path, options);
}

export function apiPost<T>(path: string, body?: unknown): Promise<T> {
  return requestJson<T>('POST', path, { body });
}

export function apiPostForm<T>(path: string, formData: FormData): Promise<T> {
  return requestJson<T>('POST', path, { body: formData, isFormData: true, timeoutMs: 20000 });
}

export function apiPut<T>(path: string, body: unknown): Promise<T> {
  return requestJson<T>('PUT', path, { body });
}

export function apiPatch<T>(path: string, body: unknown): Promise<T> {
  return requestJson<T>('PATCH', path, { body });
}

export async function apiDownloadBlob(path: string): Promise<Blob> {
  const url = `${getApiBaseUrl()}${path.startsWith('/') ? path : `/${path}`}`;
  const response = await fetch(url, { method: 'GET', credentials: 'include' });
  if (!response.ok) {
    throw new ApiClientError('http', `Download failed with status ${response.status}.`, response.status);
  }
  return response.blob();
}

function isHealthResponse(payload: unknown): payload is HealthResponse {
  if (typeof payload !== 'object' || payload === null) return false;
  const record = payload as Record<string, unknown>;
  return (
    record.status === 'ok' &&
    typeof record.application === 'string' &&
    typeof record.version === 'string' &&
    typeof record.environment === 'string'
  );
}

export async function fetchBackendHealth(): Promise<HealthResponse> {
  return apiGet<HealthResponse>('/health', { validate: isHealthResponse, timeoutMs: 5000 });
}
