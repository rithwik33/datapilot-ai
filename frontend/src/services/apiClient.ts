import type { HealthResponse, SystemHealthSnapshot } from '../types/health';

const DEFAULT_API_BASE_URL = 'http://127.0.0.1:8001';
const DEFAULT_TIMEOUT_MS = 5000;

export function getApiBaseUrl(): string {
  const configured = import.meta.env.VITE_API_BASE_URL;
  return (configured && configured.trim()) || DEFAULT_API_BASE_URL;
}

export class ApiClientError extends Error {
  readonly statusCode: number | null;

  constructor(message: string, statusCode: number | null = null) {
    super(message);
    this.name = 'ApiClientError';
    this.statusCode = statusCode;
  }
}

async function fetchWithTimeout(
  url: string,
  timeoutMs: number,
  externalSignal?: AbortSignal,
): Promise<Response> {
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), timeoutMs);

  const onExternalAbort = () => controller.abort();
  externalSignal?.addEventListener('abort', onExternalAbort, { once: true });

  try {
    return await fetch(url, {
      method: 'GET',
      headers: { Accept: 'application/json' },
      signal: controller.signal,
    });
  } catch (err) {
    if (err instanceof DOMException && err.name === 'AbortError') {
      if (externalSignal?.aborted) {
        throw err;
      }
      throw new ApiClientError('Request timed out while contacting the backend.', null);
    }
    throw new ApiClientError('Unable to reach the backend server.', null);
  } finally {
    clearTimeout(timeoutId);
    externalSignal?.removeEventListener('abort', onExternalAbort);
  }
}

export async function fetchSystemHealth(
  externalSignal?: AbortSignal,
  timeoutMs: number = DEFAULT_TIMEOUT_MS,
): Promise<SystemHealthSnapshot> {
  const baseUrl = getApiBaseUrl().replace(/\/+$/, '');
  const checkedAt = new Date().toISOString();

  try {
    const healthRes = await fetchWithTimeout(`${baseUrl}/api/v1/health`, timeoutMs, externalSignal);
    if (!healthRes.ok) {
      throw new ApiClientError(
        `Backend returned HTTP ${healthRes.status} from /api/v1/health.`,
        healthRes.status,
      );
    }

    const healthData = (await healthRes.json()) as HealthResponse;

    let readyHttpStatus: number | null = null;
    try {
      const readyRes = await fetchWithTimeout(
        `${baseUrl}/api/v1/health/ready`,
        timeoutMs,
        externalSignal,
      );
      readyHttpStatus = readyRes.status;
    } catch (readyErr) {
      if (readyErr instanceof DOMException && readyErr.name === 'AbortError') {
        throw readyErr;
      }
      readyHttpStatus = null;
    }

    return {
      backendConnected: true,
      application: healthData.application,
      version: healthData.version,
      status: healthData.status,
      database: healthData.database,
      readyHttpStatus,
      checkedAt,
      errorMessage:
        healthData.database === 'unavailable'
          ? 'PostgreSQL database is currently unavailable.'
          : null,
    };
  } catch (err) {
    if (err instanceof DOMException && err.name === 'AbortError') {
      throw err;
    }
    const message =
      err instanceof Error ? err.message : 'Unexpected error checking backend health.';
    return {
      backendConnected: false,
      application: 'DataPilot AI',
      version: '—',
      status: 'disconnected',
      database: 'unavailable',
      readyHttpStatus: null,
      checkedAt,
      errorMessage: message,
    };
  }
}
