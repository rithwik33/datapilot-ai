import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { App } from '../App';
import { NAV_ITEMS } from '../components/Sidebar';

function mockFetchSequence(
  responses: Array<{ ok: boolean; status: number; json?: unknown } | Error>,
) {
  let index = 0;
  return vi.spyOn(globalThis, 'fetch').mockImplementation(async () => {
    const next = responses[Math.min(index, responses.length - 1)];
    index += 1;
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

describe('DataPilot AI Phase 1 Dashboard', () => {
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
    mockFetchSequence([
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
    mockFetchSequence([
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
    const fetchMock = mockFetchSequence([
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
    expect(fetchMock).toHaveBeenCalledTimes(3);
  });
});
