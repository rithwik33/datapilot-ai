import {
  AlertCircle,
  CheckCircle2,
  Eye,
  FileSpreadsheet,
  Search,
  Trash2,
  UploadCloud,
} from 'lucide-react';
import { useCallback, useEffect, useRef, useState, type DragEvent } from 'react';
import { Link } from 'react-router-dom';
import {
  ApiClientError,
  deleteDataset,
  formatBytes,
  listDatasets,
  uploadDataset,
} from '../services/apiClient';
import type { DatasetSummary } from '../types/dataset';

const MAX_SIZE_BYTES = 20 * 1024 * 1024;
const ALLOWED_EXTS = ['csv', 'xlsx'];
const PAGE_SIZE = 10;

function validateClientFile(file: File): string | null {
  const ext = file.name.split('.').pop()?.toLowerCase() ?? '';
  if (!ALLOWED_EXTS.includes(ext)) {
    return 'Unsupported file format. Please select a .csv or .xlsx file.';
  }
  if (file.size === 0) {
    return 'Selected file is empty.';
  }
  if (file.size > MAX_SIZE_BYTES) {
    return 'File exceeds the maximum allowed size of 20 MB.';
  }
  return null;
}

export function DatasetsPage() {
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [displayName, setDisplayName] = useState('');
  const [dragActive, setDragActive] = useState(false);

  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState<number | null>(null);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [uploadSuccess, setUploadSuccess] = useState<string | null>(null);

  const [items, setItems] = useState<DatasetSummary[]>([]);
  const [total, setTotal] = useState(0);
  const [search, setSearch] = useState('');
  const [offset, setOffset] = useState(0);
  const [loadingList, setLoadingList] = useState(true);
  const [listError, setListError] = useState<string | null>(null);

  const [confirmDelete, setConfirmDelete] = useState<DatasetSummary | null>(null);
  const [deletingId, setDeletingId] = useState<string | null>(null);

  const fetchList = useCallback(
    async (signal?: AbortSignal) => {
      setLoadingList(true);
      setListError(null);
      try {
        const res = await listDatasets({ search, limit: PAGE_SIZE, offset }, signal);
        if (!signal?.aborted) {
          setItems(res.items);
          setTotal(res.total);
        }
      } catch (err) {
        if (!(err instanceof DOMException && err.name === 'AbortError') && !signal?.aborted) {
          setListError(err instanceof Error ? err.message : 'Failed to load datasets.');
        }
      } finally {
        if (!signal?.aborted) {
          setLoadingList(false);
        }
      }
    },
    [search, offset],
  );

  useEffect(() => {
    const controller = new AbortController();
    void fetchList(controller.signal);
    return () => controller.abort();
  }, [fetchList]);

  const handleFileSelection = (file: File | null) => {
    setUploadError(null);
    setUploadSuccess(null);
    setUploadProgress(null);
    if (!file) {
      setSelectedFile(null);
      return;
    }
    const validationError = validateClientFile(file);
    if (validationError) {
      setSelectedFile(null);
      setUploadError(validationError);
      return;
    }
    setSelectedFile(file);
    if (!displayName.trim()) {
      setDisplayName(file.name.replace(/\.[^/.]+$/, ''));
    }
  };

  const handleDrop = (event: DragEvent<HTMLDivElement>) => {
    event.preventDefault();
    setDragActive(false);
    const file = event.dataTransfer.files?.[0] ?? null;
    handleFileSelection(file);
  };

  const handleUpload = async () => {
    if (!selectedFile) return;
    setUploading(true);
    setUploadError(null);
    setUploadSuccess(null);
    setUploadProgress(0);
    try {
      const created = await uploadDataset(selectedFile, displayName, (pct) => {
        setUploadProgress(pct);
      });
      setUploadSuccess(`Uploaded "${created.name}" (${created.row_count} rows, ${created.column_count} columns).`);
      setSelectedFile(null);
      setDisplayName('');
      if (fileInputRef.current) {
        fileInputRef.current.value = '';
      }
      setOffset(0);
      await fetchList();
    } catch (err) {
      if (err instanceof ApiClientError && err.statusCode === 409) {
        const existing = err.details?.existing_dataset as { name?: string } | undefined;
        setUploadError(
          existing?.name
            ? `Duplicate dataset: identical file content already exists as "${existing.name}".`
            : 'Duplicate dataset: identical file content already exists.',
        );
      } else {
        setUploadError(err instanceof Error ? err.message : 'Upload failed.');
      }
    } finally {
      setUploading(false);
      setUploadProgress(null);
    }
  };

  const handleConfirmDelete = async () => {
    if (!confirmDelete) return;
    setDeletingId(confirmDelete.id);
    setListError(null);
    try {
      await deleteDataset(confirmDelete.id);
      setConfirmDelete(null);
      await fetchList();
    } catch (err) {
      setListError(err instanceof Error ? err.message : 'Failed to delete dataset.');
    } finally {
      setDeletingId(null);
    }
  };

  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));
  const currentPage = Math.floor(offset / PAGE_SIZE) + 1;

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div>
        <h2 className="text-xl font-semibold text-slate-900 dark:text-slate-100">
          Dataset Manager
        </h2>
        <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">
          Upload CSV or Excel (.xlsx) datasets safely. Originals are preserved immutably as Version 1.
        </p>
      </div>

      {/* Upload Card */}
      <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900">
        <div
          onDragOver={(e) => {
            e.preventDefault();
            setDragActive(true);
          }}
          onDragLeave={() => setDragActive(false)}
          onDrop={handleDrop}
          data-testid="upload-dropzone"
          className={`flex flex-col items-center justify-center rounded-xl border-2 border-dashed p-8 text-center transition-colors ${
            dragActive
              ? 'border-indigo-500 bg-indigo-50 dark:bg-indigo-950/30'
              : 'border-slate-300 bg-slate-50 dark:border-slate-700 dark:bg-slate-800/40'
          }`}
        >
          <UploadCloud className="h-10 w-10 text-indigo-600 dark:text-indigo-400" />
          <p className="mt-3 text-sm font-medium text-slate-900 dark:text-slate-100">
            Drag and drop a CSV or XLSX file here
          </p>
          <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
            Supported: .csv (UTF-8 / UTF-8 BOM), .xlsx (first worksheet) &bull; Max size: 20 MB &bull; Max 100,000 rows / 200 columns
          </p>
          <input
            ref={fileInputRef}
            type="file"
            accept=".csv,.xlsx"
            aria-label="Choose dataset file"
            className="hidden"
            onChange={(e) => handleFileSelection(e.target.files?.[0] ?? null)}
          />
          <button
            type="button"
            onClick={() => fileInputRef.current?.click()}
            className="mt-4 rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100 dark:border-slate-600 dark:bg-slate-800 dark:text-slate-200 dark:hover:bg-slate-700"
          >
            Browse Files
          </button>
        </div>

        {selectedFile && (
          <div className="mt-4 flex flex-col gap-3 rounded-lg border border-slate-200 bg-slate-50 p-4 sm:flex-row sm:items-end dark:border-slate-700 dark:bg-slate-800/50">
            <div className="flex-1 space-y-2">
              <div className="flex items-center gap-2 text-sm font-medium text-slate-800 dark:text-slate-100">
                <FileSpreadsheet className="h-4 w-4 text-indigo-600 dark:text-indigo-400" />
                <span>{selectedFile.name}</span>
                <span className="text-xs font-normal text-slate-500">
                  ({formatBytes(selectedFile.size)})
                </span>
              </div>
              <label className="block text-xs text-slate-600 dark:text-slate-400">
                Display Name (optional)
                <input
                  type="text"
                  value={displayName}
                  onChange={(e) => setDisplayName(e.target.value)}
                  maxLength={255}
                  className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm text-slate-900 dark:border-slate-600 dark:bg-slate-900 dark:text-slate-100"
                />
              </label>
            </div>
            <button
              type="button"
              onClick={() => void handleUpload()}
              disabled={uploading}
              className="inline-flex items-center justify-center rounded-lg bg-indigo-600 px-5 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {uploading ? 'Uploading...' : 'Upload Dataset'}
            </button>
          </div>
        )}

        {uploading && uploadProgress !== null && (
          <div className="mt-3" aria-live="polite">
            <div className="flex justify-between text-xs text-slate-600 dark:text-slate-400">
              <span>{uploadProgress < 100 ? 'Uploading file...' : 'Validating and processing...'}</span>
              <span>{uploadProgress}%</span>
            </div>
            <div className="mt-1 h-2 w-full overflow-hidden rounded-full bg-slate-200 dark:bg-slate-700">
              <div
                className="h-full bg-indigo-600 transition-all duration-150"
                style={{ width: `${uploadProgress}%` }}
              />
            </div>
          </div>
        )}

        {uploadSuccess && (
          <div
            role="status"
            className="mt-4 flex items-center gap-2 rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-800 dark:border-emerald-800 dark:bg-emerald-950/50 dark:text-emerald-200"
          >
            <CheckCircle2 className="h-4 w-4 shrink-0" />
            <span>{uploadSuccess}</span>
          </div>
        )}

        {uploadError && (
          <div
            role="alert"
            className="mt-4 flex items-center gap-2 rounded-lg border border-rose-200 bg-rose-50 p-3 text-sm text-rose-800 dark:border-rose-800 dark:bg-rose-950/50 dark:text-rose-200"
          >
            <AlertCircle className="h-4 w-4 shrink-0" />
            <span>{uploadError}</span>
          </div>
        )}
      </section>

      {/* Dataset History Table */}
      <section className="rounded-xl border border-slate-200 bg-white shadow-sm dark:border-slate-800 dark:bg-slate-900">
        <div className="flex flex-col justify-between gap-3 border-b border-slate-200 p-4 sm:flex-row sm:items-center dark:border-slate-800">
          <h3 className="text-sm font-semibold text-slate-900 dark:text-slate-100">
            Uploaded Datasets ({total})
          </h3>
          <div className="relative w-full sm:w-64">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <input
              type="search"
              placeholder="Search datasets..."
              aria-label="Search datasets by name"
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setOffset(0);
              }}
              className="w-full rounded-lg border border-slate-300 bg-white py-1.5 pl-9 pr-3 text-sm text-slate-900 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-100"
            />
          </div>
        </div>

        {listError && (
          <div role="alert" className="m-4 rounded-lg border border-rose-200 bg-rose-50 p-3 text-sm text-rose-800 dark:border-rose-800 dark:bg-rose-950/50 dark:text-rose-200">
            {listError}
          </div>
        )}

        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-xs uppercase text-slate-500 dark:bg-slate-800/60 dark:text-slate-400">
              <tr>
                <th className="px-4 py-3">Dataset Name</th>
                <th className="px-4 py-3">Format</th>
                <th className="px-4 py-3">File Size</th>
                <th className="px-4 py-3">Rows</th>
                <th className="px-4 py-3">Columns</th>
                <th className="px-4 py-3">Uploaded</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
              {loadingList ? (
                <tr>
                  <td colSpan={8} className="px-4 py-8 text-center text-slate-500">
                    Loading datasets...
                  </td>
                </tr>
              ) : items.length === 0 ? (
                <tr>
                  <td colSpan={8} className="px-4 py-8 text-center text-slate-500">
                    No datasets uploaded yet. Upload a CSV or XLSX file above to get started.
                  </td>
                </tr>
              ) : (
                items.map((ds) => (
                  <tr key={ds.id} className="hover:bg-slate-50 dark:hover:bg-slate-800/40">
                    <td className="px-4 py-3 font-medium text-slate-900 dark:text-slate-100">
                      <Link to={`/datasets/${ds.id}`} className="hover:text-indigo-600 dark:hover:text-indigo-400">
                        {ds.name}
                      </Link>
                      {ds.worksheet_name && (
                        <div className="text-xs font-normal text-slate-500">
                          Sheet: {ds.worksheet_name}
                        </div>
                      )}
                    </td>
                    <td className="px-4 py-3 uppercase text-slate-600 dark:text-slate-300">
                      {ds.file_format}
                    </td>
                    <td className="px-4 py-3 text-slate-600 dark:text-slate-300">
                      {formatBytes(ds.file_size_bytes)}
                    </td>
                    <td className="px-4 py-3 text-slate-600 dark:text-slate-300">
                      {ds.row_count.toLocaleString()}
                    </td>
                    <td className="px-4 py-3 text-slate-600 dark:text-slate-300">
                      {ds.column_count}
                    </td>
                    <td className="px-4 py-3 text-xs text-slate-500 dark:text-slate-400">
                      {new Date(ds.created_at).toLocaleDateString()}
                    </td>
                    <td className="px-4 py-3">
                      <span className="inline-flex rounded-full bg-emerald-50 px-2 py-0.5 text-xs font-medium capitalize text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300">
                        {ds.status}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-right">
                      <div className="inline-flex items-center gap-2">
                        <Link
                          to={`/datasets/${ds.id}`}
                          aria-label={`Preview ${ds.name}`}
                          className="rounded-md p-1.5 text-slate-600 hover:bg-slate-100 hover:text-indigo-600 dark:text-slate-300 dark:hover:bg-slate-700"
                        >
                          <Eye className="h-4 w-4" />
                        </Link>
                        <button
                          type="button"
                          onClick={() => setConfirmDelete(ds)}
                          aria-label={`Delete ${ds.name}`}
                          className="rounded-md p-1.5 text-slate-600 hover:bg-rose-50 hover:text-rose-600 dark:text-slate-300 dark:hover:bg-rose-950/50"
                        >
                          <Trash2 className="h-4 w-4" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination */}
        {total > PAGE_SIZE && (
          <div className="flex items-center justify-between border-t border-slate-200 px-4 py-3 text-xs text-slate-600 dark:border-slate-800 dark:text-slate-400">
            <span>
              Page {currentPage} of {totalPages}
            </span>
            <div className="flex gap-2">
              <button
                type="button"
                disabled={offset === 0}
                onClick={() => setOffset(Math.max(0, offset - PAGE_SIZE))}
                className="rounded border border-slate-300 px-3 py-1 hover:bg-slate-50 disabled:opacity-50 dark:border-slate-700 dark:hover:bg-slate-800"
              >
                Previous
              </button>
              <button
                type="button"
                disabled={offset + PAGE_SIZE >= total}
                onClick={() => setOffset(offset + PAGE_SIZE)}
                className="rounded border border-slate-300 px-3 py-1 hover:bg-slate-50 disabled:opacity-50 dark:border-slate-700 dark:hover:bg-slate-800"
              >
                Next
              </button>
            </div>
          </div>
        )}
      </section>

      {/* Delete Confirmation Modal */}
      {confirmDelete && (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="delete-dialog-title"
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4"
        >
          <div className="w-full max-w-md rounded-xl border border-slate-200 bg-white p-6 shadow-xl dark:border-slate-700 dark:bg-slate-900">
            <h4 id="delete-dialog-title" className="text-base font-semibold text-slate-900 dark:text-slate-100">
              Delete Dataset?
            </h4>
            <p className="mt-2 text-sm text-slate-600 dark:text-slate-400">
              This will permanently remove <strong>{confirmDelete.name}</strong> and its stored file artifacts.
            </p>
            <div className="mt-5 flex justify-end gap-3">
              <button
                type="button"
                onClick={() => setConfirmDelete(null)}
                className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 dark:border-slate-600 dark:text-slate-200 dark:hover:bg-slate-800"
              >
                Cancel
              </button>
              <button
                type="button"
                disabled={deletingId === confirmDelete.id}
                onClick={() => void handleConfirmDelete()}
                className="rounded-lg bg-rose-600 px-4 py-2 text-sm font-medium text-white hover:bg-rose-700 disabled:opacity-60"
              >
                {deletingId === confirmDelete.id ? 'Deleting...' : 'Confirm Delete'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
