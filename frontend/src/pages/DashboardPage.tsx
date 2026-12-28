import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  Database,
  RefreshCw,
  Server,
  UploadCloud,
  XCircle,
} from 'lucide-react';
import { StatusBadge } from '../components/StatusBadge';
import { useSystemHealth } from '../hooks/useSystemHealth';
import { getApiBaseUrl } from '../services/apiClient';

function formatTimestamp(iso: string): string {
  try {
    return new Date(iso).toLocaleString();
  } catch {
    return iso;
  }
}

export function DashboardPage() {
  const { snapshot, loading, refresh } = useSystemHealth();

  const backendOk = snapshot?.backendConnected ?? false;
  const dbOk = snapshot?.database === 'connected';

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      {/* Welcome Section */}
      <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900">
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div>
            <h2 className="text-xl font-semibold text-slate-900 dark:text-slate-100">
              Welcome to DataPilot AI
            </h2>
            <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">
              Phase 1 Core Foundation — Monitor backend API and PostgreSQL readiness before
              dataset ingestion and multi-agent workflows are enabled.
            </p>
          </div>
          <button
            type="button"
            onClick={refresh}
            disabled={loading}
            className="inline-flex items-center justify-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white shadow-sm hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-60"
          >
            <RefreshCw className={`h-4 w-4 ${loading ? 'animate-spin' : ''}`} />
            <span>{loading ? 'Checking...' : 'Refresh Status'}</span>
          </button>
        </div>
      </section>

      {/* Error / Disconnected Banner */}
      {!loading && snapshot && (!backendOk || !dbOk) && (
        <div
          role="alert"
          className="flex flex-col justify-between gap-3 rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900 sm:flex-row sm:items-center dark:border-amber-800 dark:bg-amber-950/50 dark:text-amber-200"
        >
          <div className="flex items-start gap-3">
            <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-amber-600 dark:text-amber-400" />
            <div>
              <p className="font-medium">
                {!backendOk ? 'Backend Disconnected' : 'Database Unavailable'}
              </p>
              <p className="text-xs opacity-90">
                {snapshot.errorMessage ??
                  'One or more system dependencies are not ready. Verify the service and retry.'}
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={refresh}
            className="self-start rounded-lg border border-amber-300 bg-white px-3 py-1.5 text-xs font-medium text-amber-900 hover:bg-amber-100 sm:self-auto dark:border-amber-700 dark:bg-amber-900/50 dark:text-amber-100"
          >
            Retry
          </button>
        </div>
      )}

      {/* Status Cards */}
      <section className="grid grid-cols-1 gap-4 md:grid-cols-3">
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium uppercase tracking-wide text-slate-500 dark:text-slate-400">
              Backend Connection
            </span>
            <Server className="h-4 w-4 text-slate-400" />
          </div>
          <div className="mt-3">
            {loading && !snapshot ? (
              <StatusBadge label="Checking..." tone="neutral" />
            ) : backendOk ? (
              <StatusBadge
                label="Connected"
                tone="success"
                icon={<CheckCircle2 className="h-3.5 w-3.5" />}
              />
            ) : (
              <StatusBadge
                label="Disconnected"
                tone="danger"
                icon={<XCircle className="h-3.5 w-3.5" />}
              />
            )}
          </div>
          <p className="mt-2 truncate text-xs text-slate-500 dark:text-slate-400">
            Endpoint: {getApiBaseUrl()}
          </p>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium uppercase tracking-wide text-slate-500 dark:text-slate-400">
              PostgreSQL Status
            </span>
            <Database className="h-4 w-4 text-slate-400" />
          </div>
          <div className="mt-3">
            {loading && !snapshot ? (
              <StatusBadge label="Checking..." tone="neutral" />
            ) : dbOk ? (
              <StatusBadge
                label="Connected"
                tone="success"
                icon={<CheckCircle2 className="h-3.5 w-3.5" />}
              />
            ) : (
              <StatusBadge
                label="Unavailable"
                tone={backendOk ? 'warning' : 'danger'}
                icon={<AlertTriangle className="h-3.5 w-3.5" />}
              />
            )}
          </div>
          <p className="mt-2 text-xs text-slate-500 dark:text-slate-400">
            Readiness HTTP: {snapshot?.readyHttpStatus ?? '—'}
          </p>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium uppercase tracking-wide text-slate-500 dark:text-slate-400">
              Application Version
            </span>
            <Activity className="h-4 w-4 text-slate-400" />
          </div>
          <p className="mt-3 text-2xl font-semibold text-slate-900 dark:text-slate-100">
            {snapshot?.version ?? '—'}
          </p>
          <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
            Last checked: {snapshot ? formatTimestamp(snapshot.checkedAt) : 'Checking...'}
          </p>
        </div>
      </section>

      {/* System Health Panel */}
      <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900">
        <h3 className="text-sm font-semibold text-slate-900 dark:text-slate-100">
          System Health Panel
        </h3>
        <dl className="mt-4 grid grid-cols-1 gap-4 text-sm sm:grid-cols-2 lg:grid-cols-4">
          <div className="rounded-lg border border-slate-100 bg-slate-50 p-3 dark:border-slate-800 dark:bg-slate-800/40">
            <dt className="text-xs text-slate-500 dark:text-slate-400">Application</dt>
            <dd className="mt-1 font-medium">{snapshot?.application ?? 'DataPilot AI'}</dd>
          </div>
          <div className="rounded-lg border border-slate-100 bg-slate-50 p-3 dark:border-slate-800 dark:bg-slate-800/40">
            <dt className="text-xs text-slate-500 dark:text-slate-400">Overall Status</dt>
            <dd className="mt-1 font-medium capitalize">
              {loading && !snapshot ? 'checking' : (snapshot?.status ?? 'unknown')}
            </dd>
          </div>
          <div className="rounded-lg border border-slate-100 bg-slate-50 p-3 dark:border-slate-800 dark:bg-slate-800/40">
            <dt className="text-xs text-slate-500 dark:text-slate-400">Database</dt>
            <dd className="mt-1 font-medium capitalize">
              {loading && !snapshot ? 'checking' : (snapshot?.database ?? 'unknown')}
            </dd>
          </div>
          <div className="rounded-lg border border-slate-100 bg-slate-50 p-3 dark:border-slate-800 dark:bg-slate-800/40">
            <dt className="text-xs text-slate-500 dark:text-slate-400">Readiness Probe</dt>
            <dd className="mt-1 font-medium">
              {snapshot?.readyHttpStatus === 200
                ? 'Ready (200)'
                : snapshot?.readyHttpStatus === 503
                  ? 'Unavailable (503)'
                  : 'Not reachable'}
            </dd>
          </div>
        </dl>
      </section>

      {/* Honest Empty States for Upcoming Modules */}
      <section className="grid grid-cols-1 gap-4 md:grid-cols-2">
        <div className="rounded-xl border border-dashed border-slate-300 bg-white p-6 dark:border-slate-700 dark:bg-slate-900">
          <div className="flex items-center gap-2 text-slate-700 dark:text-slate-200">
            <UploadCloud className="h-5 w-5 text-indigo-600 dark:text-indigo-400" />
            <h3 className="text-sm font-semibold">Datasets & Profiling (Phase 2–3)</h3>
          </div>
          <p className="mt-2 text-xs text-slate-500 dark:text-slate-400">
            Dataset upload, immutable raw storage, and deterministic statistical profiling will be
            enabled in Phases 2 and 3.
          </p>
        </div>

        <div className="rounded-xl border border-dashed border-slate-300 bg-white p-6 dark:border-slate-700 dark:bg-slate-900">
          <div className="flex items-center gap-2 text-slate-700 dark:text-slate-200">
            <Activity className="h-5 w-5 text-indigo-600 dark:text-indigo-400" />
            <h3 className="text-sm font-semibold">AI Workflows & ML Training (Phase 4–10)</h3>
          </div>
          <p className="mt-2 text-xs text-slate-500 dark:text-slate-400">
            LangGraph multi-agent orchestration, human-approved data cleaning, leak-free ML
            training, and SHAP reports are scheduled for upcoming phases.
          </p>
        </div>
      </section>
    </div>
  );
}
