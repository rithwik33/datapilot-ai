import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { DatasetsPage } from '../pages/DatasetsPage';

describe('DatasetsPage', () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('renders empty state and upload dropzone', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue({
      ok: true,
      status: 200,
      json: async () => ({ items: [], total: 0, total_storage_bytes: 0, limit: 10, offset: 0 }),
    } as Response);

    render(
      <MemoryRouter>
        <DatasetsPage />
      </MemoryRouter>,
    );

    expect(screen.getByTestId('upload-dropzone')).toBeInTheDocument();
    await waitFor(() => {
      expect(screen.getByText(/no datasets uploaded yet/i)).toBeInTheDocument();
    });
  });

  it('rejects unsupported file types client-side', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue({
      ok: true,
      status: 200,
      json: async () => ({ items: [], total: 0, total_storage_bytes: 0, limit: 10, offset: 0 }),
    } as Response);

    const user = userEvent.setup({ applyAccept: false });
    render(
      <MemoryRouter>
        <DatasetsPage />
      </MemoryRouter>,
    );

    const file = new File(['hello'], 'notes.txt', { type: 'text/plain' });
    const input = screen.getByLabelText('Choose dataset file') as HTMLInputElement;
    await user.upload(input, file);

    expect(await screen.findByRole('alert')).toHaveTextContent(/unsupported file format/i);
  });

  it('renders dataset table and delete confirmation modal', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockImplementation(async (_url, init) => {
      if (init?.method === 'DELETE') {
        return { ok: true, status: 204 } as Response;
      }
      return {
        ok: true,
        status: 200,
        json: async () => ({
          items: [
            {
              id: '11111111-1111-1111-1111-111111111111',
              name: 'Customer Churn',
              original_filename: 'customer_churn.csv',
              file_format: 'csv',
              file_size_bytes: 2048,
              sha256_checksum: 'abc',
              row_count: 200,
              column_count: 10,
              worksheet_name: null,
              status: 'active',
              current_version: 1,
              created_at: '2026-12-28T10:00:00Z',
              updated_at: '2026-12-28T10:00:00Z',
            },
          ],
          total: 1,
          total_storage_bytes: 2048,
          limit: 10,
          offset: 0,
        }),
      } as Response;
    });

    const user = userEvent.setup();
    render(
      <MemoryRouter>
        <DatasetsPage />
      </MemoryRouter>,
    );

    expect(await screen.findByText('Customer Churn')).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: /delete customer churn/i }));
    expect(screen.getByRole('dialog')).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: /confirm delete/i }));

    await waitFor(() => {
      expect(fetchMock).toHaveBeenCalledWith(
        expect.stringContaining('/api/v1/datasets/11111111-1111-1111-1111-111111111111'),
        expect.objectContaining({ method: 'DELETE' }),
      );
    });
  });
});
