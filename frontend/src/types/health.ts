export type HealthStatus = 'healthy' | 'degraded';
export type DatabaseStatus = 'connected' | 'unavailable';

export interface HealthResponse {
  application: string;
  version: string;
  status: HealthStatus;
  database: DatabaseStatus;
}

export interface ReadinessResponse {
  status: 'ready' | 'unavailable';
  database: DatabaseStatus;
}

export interface SystemHealthSnapshot {
  backendConnected: boolean;
  application: string;
  version: string;
  status: HealthStatus | 'disconnected';
  database: DatabaseStatus;
  readyHttpStatus: number | null;
  checkedAt: string;
  errorMessage: string | null;
}
