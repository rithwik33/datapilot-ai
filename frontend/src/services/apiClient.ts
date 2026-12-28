import type {
  DatasetDetail,
  DatasetListResponse,
  DatasetPreviewResponse,
  DatasetVersion,
} from '../types/dataset';
import type { HealthResponse, SystemHealthSnapshot } from '../types/health';

const DEFAULT_API_BASE_URL = 'http://127.0.0.1:8001';
const DEFAULT_TIMEOUT_MS = 10000;

export function getApiBaseUrl(): string {
  const configured = import.meta.env.VITE_API_BASE_URL;
  return ((configured && configured.trim()) || DEFAULT_API_BASE_URL).replace(/\/+$/, '');
}

export class ApiClientError extends Error {
  readonly statusCode: number | null;
  readonly code: string | null;
  readonly details: Record<string, unknown> | null;

  constructor(
    message: string,
    statusCode: number | null = null,
    code: string | null = null,
    details: Record<string, unknown> | null = null,
  ) {
    super(message);
    this.name = 'ApiClientError';
    this.statusCode = statusCode;
    this.code = code;
    this.details = details;
  }
}

function parseErrorPayload(raw: unknown, fallbackMessage: string, status: number): ApiClientError {
  if (raw && typeof raw === 'object' && 'error' in raw) {
    const errObj = (raw as { error?: Record<string, unknown> }).error;
    if (errObj && typeof errObj === 'object') {
      return new ApiClientError(
        typeof errObj.message === 'string' ? errObj.message : fallbackMessage,
        status,
        typeof errObj.code === 'string' ? errObj.code : null,
        errObj.details && typeof errObj.details === 'object'
          ? (errObj.details as Record<string, unknown>)
          : null,
      );
    }
  }
  return new ApiClientError(fallbackMessage, status);
}

async function fetchWithTimeout(
  url: string,
  init: RequestInit,
  timeoutMs: number,
  externalSignal?: AbortSignal,
): Promise<Response> {
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), timeoutMs);

  const onExternalAbort = () => controller.abort();
  externalSignal?.addEventListener('abort', onExternalAbort, { once: true });

  try {
    return await fetch(url, {
      ...init,
      headers: { Accept: 'application/json', ...(init.headers ?? {}) },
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

async function requestJson<T>(
  path: string,
  init: RequestInit = {},
  signal?: AbortSignal,
): Promise<T> {
  const res = await fetchWithTimeout(
    `${getApiBaseUrl()}${path}`,
    init,
    DEFAULT_TIMEOUT_MS,
    signal,
  );
  if (!res.ok) {
    let payload: unknown = null;
    try {
      payload = await res.json();
    } catch {
      payload = null;
    }
    throw parseErrorPayload(payload, `Request failed with HTTP ${res.status}.`, res.status);
  }
  if (res.status === 204) {
    return undefined as T;
  }
  return (await res.json()) as T;
}

export async function fetchSystemHealth(
  externalSignal?: AbortSignal,
  timeoutMs: number = 5000,
): Promise<SystemHealthSnapshot> {
  const baseUrl = getApiBaseUrl();
  const checkedAt = new Date().toISOString();

  try {
    const healthRes = await fetchWithTimeout(
      `${baseUrl}/api/v1/health`,
      { method: 'GET' },
      timeoutMs,
      externalSignal,
    );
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
        { method: 'GET' },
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

export function listDatasets(
  params: { search?: string; limit?: number; offset?: number } = {},
  signal?: AbortSignal,
): Promise<DatasetListResponse> {
  const qs = new URLSearchParams();
  if (params.search?.trim()) qs.set('search', params.search.trim());
  qs.set('limit', String(params.limit ?? 20));
  qs.set('offset', String(params.offset ?? 0));
  return requestJson<DatasetListResponse>(`/api/v1/datasets?${qs.toString()}`, {}, signal);
}

export function getDataset(datasetId: string, signal?: AbortSignal): Promise<DatasetDetail> {
  return requestJson<DatasetDetail>(`/api/v1/datasets/${datasetId}`, {}, signal);
}

export function previewDataset(
  datasetId: string,
  params: { limit?: number; offset?: number; versionNumber?: number } = {},
  signal?: AbortSignal,
): Promise<DatasetPreviewResponse> {
  const qs = new URLSearchParams();
  qs.set('limit', String(params.limit ?? 50));
  qs.set('offset', String(params.offset ?? 0));
  if (params.versionNumber !== undefined) qs.set('version_number', String(params.versionNumber));
  return requestJson<DatasetPreviewResponse>(
    `/api/v1/datasets/${datasetId}/preview?${qs.toString()}`,
    {},
    signal,
  );
}

export function listDatasetVersions(
  datasetId: string,
  signal?: AbortSignal,
): Promise<DatasetVersion[]> {
  return requestJson<DatasetVersion[]>(`/api/v1/datasets/${datasetId}/versions`, {}, signal);
}

export function deleteDataset(datasetId: string): Promise<void> {
  return requestJson<void>(`/api/v1/datasets/${datasetId}`, { method: 'DELETE' });
}

export function uploadDataset(
  file: File,
  displayName?: string,
  onProgress?: (percent: number) => void,
): Promise<DatasetDetail> {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    const formData = new FormData();
    formData.append('file', file);
    if (displayName?.trim()) {
      formData.append('name', displayName.trim());
    }

    xhr.open('POST', `${getApiBaseUrl()}/api/v1/datasets`, true);
    xhr.setRequestHeader('Accept', 'application/json');

    xhr.upload.addEventListener('progress', (event) => {
      if (event.lengthComputable && onProgress) {
        onProgress(Math.round((event.loaded / event.total) * 100));
      }
    });

    xhr.addEventListener('load', () => {
      let parsed: unknown = null;
      try {
        parsed = xhr.responseText ? JSON.parse(xhr.responseText) : null;
      } catch {
        parsed = null;
      }
      if (xhr.status >= 200 && xhr.status < 300) {
        resolve(parsed as DatasetDetail);
      } else {
        reject(parseErrorPayload(parsed, `Upload failed with HTTP ${xhr.status}.`, xhr.status));
      }
    });

    xhr.addEventListener('error', () => {
      reject(new ApiClientError('Network error occurred while uploading dataset.', null));
    });

    xhr.addEventListener('abort', () => {
      reject(new ApiClientError('Upload was cancelled.', null));
    });

    xhr.send(formData);
  });
}

export function formatBytes(bytes: number): string {
  if (bytes <= 0) return '0 B';
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}
