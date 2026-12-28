import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { DatasetPreviewPage } from '../pages/DatasetPreviewPage';

describe('DatasetPreviewPage', () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('renders metadata, missing values, long cell tooltip, and disabled Phase 3 button', async () => {
    const longText = 'x'.repeat(120);
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes('/preview')) {
        return {
          ok: true,
          status: 200,
          json: async () => ({
            dataset_id: '22222222-2222-2222-2222-222222222222',
            version_number: 1,
            worksheet_name: 'Students',
            columns: [
              { name: 'student_id', dtype: 'string' },
              { name: 'note', dtype: 'string' },
              { name: 'score', dtype: 'float' },
            ],
            rows: [['00101', longText, null]],
            total_rows: 1,
            limit: 25,
            offset: 0,
          }),
        } as Response;
      }
      return {
        ok: true,
        status: 200,
        json: async () => ({
          id: '22222222-2222-2222-2222-222222222222',
          name: 'Student Performance',
          original_filename: 'student_performance.xlsx',
          file_format: 'xlsx',
          file_size_bytes: 10240,
          sha256_checksum: 'deadbeef',
          row_count: 1,
          column_count: 3,
          worksheet_name: 'Students',
          status: 'active',
          current_version: 1,
          created_at: '2026-12-28T10:00:00Z',
          updated_at: '2026-12-28T10:00:00Z',
          columns: [
            { name: 'student_id', dtype: 'string' },
            { name: 'note', dtype: 'string' },
            { name: 'score', dtype: 'float' },
          ],
          versions: [],
        }),
      } as Response;
    });

    render(
      <MemoryRouter initialEntries={['/datasets/22222222-2222-2222-2222-222222222222']}>
        <Routes>
          <Route path="/datasets/:datasetId" element={<DatasetPreviewPage />} />
        </Routes>
      </MemoryRouter>,
    );

    expect(await screen.findByText('Student Performance')).toBeInTheDocument();
    expect(screen.getByText('Students')).toBeInTheDocument();
    expect(screen.getByText('00101')).toBeInTheDocument();
    expect(screen.getByText('null')).toBeInTheDocument();
    expect(screen.getByTitle(longText)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /analyze dataset — coming in phase 3/i })).toBeDisabled();
  });

  it('refetches preview when page size changes', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes('/preview')) {
        return {
          ok: true,
          status: 200,
          json: async () => ({
            dataset_id: '22222222-2222-2222-2222-222222222222',
            version_number: 1,
            worksheet_name: null,
            columns: [{ name: 'a', dtype: 'integer' }],
            rows: [['1']],
            total_rows: 100,
            limit: 50,
            offset: 0,
          }),
        } as Response;
      }
      return {
        ok: true,
        status: 200,
        json: async () => ({
          id: '22222222-2222-2222-2222-222222222222',
          name: 'Large CSV',
          original_filename: 'large.csv',
          file_format: 'csv',
          file_size_bytes: 5000,
          sha256_checksum: 'cafebabe',
          row_count: 100,
          column_count: 1,
          worksheet_name: null,
          status: 'active',
          current_version: 1,
          created_at: '2026-12-28T10:00:00Z',
          updated_at: '2026-12-28T10:00:00Z',
          columns: [{ name: 'a', dtype: 'integer' }],
          versions: [],
        }),
      } as Response;
    });

    const user = userEvent.setup();
    render(
      <MemoryRouter initialEntries={['/datasets/22222222-2222-2222-2222-222222222222']}>
        <Routes>
          <Route path="/datasets/:datasetId" element={<DatasetPreviewPage />} />
        </Routes>
      </MemoryRouter>,
    );

    const select = await screen.findByLabelText(/rows per page/i);
    await user.selectOptions(select, '50');

    await waitFor(() => {
      expect(fetchMock).toHaveBeenCalledWith(
        expect.stringContaining('limit=50&offset=0'),
        expect.anything(),
      );
    });
  });
});
