import { ArrowLeft, Lock } from 'lucide-react';
import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { formatBytes, getDataset, previewDataset } from '../services/apiClient';
import type { DatasetDetail, DatasetPreviewResponse } from '../types/dataset';

export function DatasetPreviewPage() {
  const { datasetId } = useParams<{ datasetId: string }>();
  const [detail, setDetail] = useState<DatasetDetail | null>(null);
  const [preview, setPreview] = useState<DatasetPreviewResponse | null>(null);
  const [pageSize, setPageSize] = useState(25);
  const [offset, setOffset] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!datasetId) return;
    const controller = new AbortController();
    setLoading(true);
    setError(null);
    Promise.all([
      getDataset(datasetId, controller.signal),
      previewDataset(datasetId, { limit: pageSize, offset }, controller.signal),
    ])
      .then(([d, p]) => {
        if (!controller.signal.aborted) {
          setDetail(d);
          setPreview(p);
        }
      })
      .catch((err) => {
        if (!(err instanceof DOMException && err.name === 'AbortError') && !controller.signal.aborted) {
          setError(err instanceof Error ? err.message : 'Failed to load dataset preview.');
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      });
    return () => controller.abort();
  }, [datasetId, pageSize, offset]);

  const totalRows = preview?.total_rows ?? detail?.row_count ?? 0;
  const totalPages = Math.max(1, Math.ceil(totalRows / pageSize));
  const currentPage = Math.floor(offset / pageSize) + 1;

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <Link
            to="/datasets"
            className="inline-flex items-center gap-1.5 text-xs font-medium text-indigo-600 hover:underline dark:text-indigo-400"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            <span>Back to Datasets</span>
          </Link>
          <h2 className="mt-2 text-xl font-semibold text-slate-900 dark:text-slate-100">
            {detail?.name ?? 'Dataset Preview'}
          </h2>
        </div>

        <button
          type="button"
          disabled
          className="inline-flex cursor-not-allowed items-center gap-2 rounded-lg border border-slate-300 bg-slate-100 px-4 py-2 text-sm font-medium text-slate-500 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-400"
        >
          <Lock className="h-4 w-4" />
          <span>Analyze Dataset — Coming in Phase 3</span>
        </button>
      </div>

      {error && (
        <div role="alert" className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800 dark:border-rose-800 dark:bg-rose-950/50 dark:text-rose-200">
          {error}
        </div>
      )}

      {/* Metadata Cards */}
      {detail && (
        <section className="grid grid-cols-2 gap-3 sm:grid-cols-4 lg:grid-cols-6">
          <div className="rounded-lg border border-slate-200 bg-white p-3 dark:border-slate-800 dark:bg-slate-900">
            <p className="text-xs text-slate-500">Format</p>
            <p className="mt-1 font-semibold uppercase">{detail.file_format}</p>
          </div>
          <div className="rounded-lg border border-slate-200 bg-white p-3 dark:border-slate-800 dark:bg-slate-900">
            <p className="text-xs text-slate-500">File Size</p>
            <p className="mt-1 font-semibold">{formatBytes(detail.file_size_bytes)}</p>
          </div>
          <div className="rounded-lg border border-slate-200 bg-white p-3 dark:border-slate-800 dark:bg-slate-900">
            <p className="text-xs text-slate-500">Rows</p>
            <p className="mt-1 font-semibold">{detail.row_count.toLocaleString()}</p>
          </div>
          <div className="rounded-lg border border-slate-200 bg-white p-3 dark:border-slate-800 dark:bg-slate-900">
            <p className="text-xs text-slate-500">Columns</p>
            <p className="mt-1 font-semibold">{detail.column_count}</p>
          </div>
          <div className="rounded-lg border border-slate-200 bg-white p-3 dark:border-slate-800 dark:bg-slate-900">
            <p className="text-xs text-slate-500">Version</p>
            <p className="mt-1 font-semibold">v{detail.current_version} (raw)</p>
          </div>
          <div className="rounded-lg border border-slate-200 bg-white p-3 dark:border-slate-800 dark:bg-slate-900">
            <p className="text-xs text-slate-500">Uploaded</p>
            <p className="mt-1 text-xs font-semibold">
              {new Date(detail.created_at).toLocaleString()}
            </p>
          </div>
        </section>
      )}

      {detail?.worksheet_name && (
        <p className="text-xs text-slate-600 dark:text-slate-400">
          Excel Worksheet: <span className="font-semibold">{detail.worksheet_name}</span> (first worksheet selected automatically in Phase 2)
        </p>
      )}

      {/* Interactive Table */}
      <section className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm dark:border-slate-800 dark:bg-slate-900">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 px-4 py-3 text-xs text-slate-600 dark:border-slate-800 dark:text-slate-400">
          <span>
            Showing rows {totalRows === 0 ? 0 : offset + 1}–{Math.min(offset + pageSize, totalRows)} of{' '}
            {totalRows.toLocaleString()}
          </span>
          <label className="inline-flex items-center gap-2">
            Rows per page
            <select
              value={pageSize}
              onChange={(e) => {
                setPageSize(Number(e.target.value));
                setOffset(0);
              }}
              className="rounded border border-slate-300 bg-white px-2 py-1 text-xs text-slate-900 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-100"
            >
              <option value={10}>10</option>
              <option value={25}>25</option>
              <option value={50}>50</option>
              <option value={100}>100</option>
            </select>
          </label>
        </div>

        <div className="max-h-[520px] overflow-auto">
          {loading ? (
            <div className="p-8 text-center text-sm text-slate-500">Loading preview rows...</div>
          ) : preview && preview.columns.length > 0 ? (
            <table className="min-w-full border-collapse text-left text-xs">
              <thead className="sticky top-0 z-10 bg-slate-100 dark:bg-slate-800">
                <tr>
                  <th className="border-b border-r border-slate-200 px-3 py-2 font-medium text-slate-500 dark:border-slate-700">
                    #
                  </th>
                  {preview.columns.map((col) => (
                    <th
                      key={col.name}
                      className="border-b border-slate-200 px-3 py-2 font-semibold text-slate-800 whitespace-nowrap dark:border-slate-700 dark:text-slate-100"
                    >
                      <div>{col.name}</div>
                      <div className="text-[10px] font-normal text-slate-500">{col.dtype}</div>
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
                {preview.rows.map((row, rowIdx) => (
                  <tr key={offset + rowIdx} className="hover:bg-slate-50 dark:hover:bg-slate-800/40">
                    <td className="border-r border-slate-200 px-3 py-2 text-slate-400 dark:border-slate-800">
                      {offset + rowIdx + 1}
                    </td>
                    {row.map((cell, cellIdx) => {
                      const isMissing = cell === null || cell === undefined;
                      const text = isMissing ? '' : String(cell);
                      return (
                        <td
                          key={cellIdx}
                          title={isMissing ? 'Missing value' : text}
                          className="max-w-[240px] truncate px-3 py-2 text-slate-700 dark:text-slate-200"
                        >
                          {isMissing ? (
                            <span className="italic text-slate-400">null</span>
                          ) : (
                            text
                          )}
                        </td>
                      );
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          ) : (
            <div className="p-8 text-center text-sm text-slate-500">No rows available.</div>
          )}
        </div>

        {totalRows > pageSize && (
          <div className="flex items-center justify-between border-t border-slate-200 px-4 py-3 text-xs text-slate-600 dark:border-slate-800 dark:text-slate-400">
            <span>
              Page {currentPage} of {totalPages}
            </span>
            <div className="flex gap-2">
              <button
                type="button"
                disabled={offset === 0}
                onClick={() => setOffset(Math.max(0, offset - pageSize))}
                className="rounded border border-slate-300 px-3 py-1 hover:bg-slate-50 disabled:opacity-50 dark:border-slate-700 dark:hover:bg-slate-800"
              >
                Previous
              </button>
              <button
                type="button"
                disabled={offset + pageSize >= totalRows}
                onClick={() => setOffset(offset + pageSize)}
                className="rounded border border-slate-300 px-3 py-1 hover:bg-slate-50 disabled:opacity-50 dark:border-slate-700 dark:hover:bg-slate-800"
              >
                Next
              </button>
            </div>
          </div>
        )}
      </section>
    </div>
  );
}
