export interface ColumnMetadata {
  name: string;
  dtype: string;
}

export interface DatasetVersion {
  id: string;
  dataset_id: string;
  version_number: number;
  file_checksum: string;
  row_count: number;
  column_count: number;
  version_type: string;
  created_at: string;
}

export interface DatasetSummary {
  id: string;
  name: string;
  original_filename: string;
  file_format: 'csv' | 'xlsx';
  file_size_bytes: number;
  sha256_checksum: string;
  row_count: number;
  column_count: number;
  worksheet_name: string | null;
  status: string;
  current_version: number;
  created_at: string;
  updated_at: string;
}

export interface DatasetDetail extends DatasetSummary {
  columns: ColumnMetadata[];
  versions: DatasetVersion[];
}

export interface DatasetListResponse {
  items: DatasetSummary[];
  total: number;
  total_storage_bytes: number;
  limit: number;
  offset: number;
}

export interface DatasetPreviewResponse {
  dataset_id: string;
  version_number: number;
  worksheet_name: string | null;
  columns: ColumnMetadata[];
  rows: Array<Array<string | number | boolean | null>>;
  total_rows: number;
  limit: number;
  offset: number;
}
