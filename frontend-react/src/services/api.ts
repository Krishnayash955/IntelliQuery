import axios from 'axios';

const API_BASE_URL = '/api';

export interface QueryResponse {
  type?: 'sql' | 'mongo' | 'csv';
  mode?: string;
  tables?: string[];
  schemas?: string;
  generated_sql?: string;
  generated_query?: string;
  analysis?: string;
  original_input?: string;
  collections?: string[];
  virtual_collections?: Record<string, { schema: Record<string, string>; samples: Record<string, unknown>[] }>;
  figures?: string[];
  result?: unknown;
  error?: string;
  meta?: string;
  data?: unknown;
}

export interface CSVUploadResponse {
  success: boolean;
  preview: Record<string, unknown>[];
  columns: string[];
  rows: number;
  data: Record<string, unknown>[];
  error?: string;
}

export const api = {
  healthCheck: async (): Promise<{ status: string; message: string }> => {
    const response = await axios.get(`${API_BASE_URL}/health/`);
    return response.data;
  },

  uploadCSV: async (file: File): Promise<CSVUploadResponse> => {
    const formData = new FormData();
    formData.append('file', file);
    const response = await axios.post(`${API_BASE_URL}/upload-csv/`, formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  },

  query: async (query: string, csvData?: Record<string, unknown>[]): Promise<QueryResponse> => {
    const response = await axios.post(`${API_BASE_URL}/query/`, {
      query,
      csv_data: csvData,
    });
    return response.data;
  },
};
