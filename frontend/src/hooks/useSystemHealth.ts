import { useCallback, useEffect, useRef, useState } from 'react';
import { fetchSystemHealth } from '../services/apiClient';
import type { SystemHealthSnapshot } from '../types/health';

export interface UseSystemHealthResult {
  snapshot: SystemHealthSnapshot | null;
  loading: boolean;
  refresh: () => void;
}

export function useSystemHealth(): UseSystemHealthResult {
  const [snapshot, setSnapshot] = useState<SystemHealthSnapshot | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const activeControllerRef = useRef<AbortController | null>(null);

  const runCheck = useCallback(async () => {
    activeControllerRef.current?.abort();
    const controller = new AbortController();
    activeControllerRef.current = controller;

    setLoading(true);
    try {
      const result = await fetchSystemHealth(controller.signal);
      if (!controller.signal.aborted) {
        setSnapshot(result);
      }
    } catch (err) {
      if (!(err instanceof DOMException && err.name === 'AbortError') && !controller.signal.aborted) {
        setSnapshot({
          backendConnected: false,
          application: 'DataPilot AI',
          version: '—',
          status: 'disconnected',
          database: 'unavailable',
          readyHttpStatus: null,
          checkedAt: new Date().toISOString(),
          errorMessage: 'Failed to check system health.',
        });
      }
    } finally {
      if (!controller.signal.aborted) {
        setLoading(false);
      }
    }
  }, []);

  useEffect(() => {
    void runCheck();
    return () => {
      activeControllerRef.current?.abort();
    };
  }, [runCheck]);

  const refresh = useCallback(() => {
    void runCheck();
  }, [runCheck]);

  return { snapshot, loading, refresh };
}
