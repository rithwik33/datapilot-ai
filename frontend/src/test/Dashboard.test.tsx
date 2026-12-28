import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { App } from '../App';
import { NAV_ITEMS } from '../components/Sidebar';

function mockApiFetch(
  healthSequence: Array<{ ok: boolean; status: number; json?: unknown } | Error>,
) {
  let healthIdx = 0;
  return vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
    const url = String(input);
    if (url.includes('/api/v1/datasets')) {
      return {
        ok: true,
        status: 200,
        json: async () => ({
          items: [],
          total: 0,
          total_storage_bytes: 0,
          limit: 5,
          offset: 0,
        }),
      } as Response;
    }
    const next = healthSequence[Math.min(healthIdx, healthSequence.length - 1)];
    healthIdx += 1;
    if (next instanceof Error) {
      throw next;
    }
    return {
      ok: next.ok,
      status: next.status,
      json: async () => next.json,
    } as Response;
  });
}

describe('DataPilot AI Dashboard', () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('renders loading state and all 10 sidebar navigation items', () => {
    vi.spyOn(globalThis, 'fetch').mockImplementation(
      () => new Promise(() => undefined),
    );
    render(<App />);

    expect(screen.getAllByText('Checking...').length).toBeGreaterThanOrEqual(1);
    for (const item of NAV_ITEMS) {
      expect(screen.getByText(item.label)).toBeInTheDocument();
    }
  });

  it('displays connected backend and PostgreSQL status on healthy response', async () => {
    mockApiFetch([
      {
        ok: true,
        status: 200,
        json: {
          application: 'DataPilot AI',
          version: '0.1.0',
          status: 'healthy',
          database: 'connected',
        },
      },
      {
        ok: true,
        status: 200,
        json: { status: 'ready', database: 'connected' },
      },
    ]);

    render(<App />);

    await waitFor(() => {
      expect(screen.getByText('0.1.0')).toBeInTheDocument();
    });
    expect(screen.getAllByText('Connected')).toHaveLength(2);
    expect(screen.getByText('Ready (200)')).toBeInTheDocument();
  });

  it('displays degraded database unavailable state when backend reports DB down', async () => {
    mockApiFetch([
      {
        ok: true,
        status: 200,
        json: {
          application: 'DataPilot AI',
          version: '0.1.0',
          status: 'degraded',
          database: 'unavailable',
        },
      },
      {
        ok: false,
        status: 503,
        json: { status: 'unavailable', database: 'unavailable' },
      },
    ]);

    render(<App />);

    await waitFor(() => {
      expect(screen.getByRole('alert')).toBeInTheDocument();
    });
    expect(screen.getByText('Database Unavailable')).toBeInTheDocument();
    expect(screen.getByText('Unavailable (503)')).toBeInTheDocument();
  });

  it('displays disconnected error state when backend is unreachable and supports refresh', async () => {
    mockApiFetch([
      new TypeError('Failed to fetch'),
      {
        ok: true,
        status: 200,
        json: {
          application: 'DataPilot AI',
          version: '0.1.0',
          status: 'healthy',
          database: 'connected',
        },
      },
      {
        ok: true,
        status: 200,
        json: { status: 'ready', database: 'connected' },
      },
    ]);

    const user = userEvent.setup();
    render(<App />);

    await waitFor(() => {
      expect(screen.getByText('Backend Disconnected')).toBeInTheDocument();
    });

    await user.click(screen.getByRole('button', { name: /refresh status/i }));

    await waitFor(() => {
      expect(screen.getByText('Ready (200)')).toBeInTheDocument();
    });
  });
});
