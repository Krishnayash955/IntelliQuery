import axios, { AxiosInstance, AxiosError, InternalAxiosRequestConfig } from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';

// Types
export interface User {
  id: number;
  username: string;
  email: string;
  first_name: string;
  last_name: string;
}

export interface UserProfile {
  user: User;
  bio: string | null;
  created_at: string;
  updated_at: string;
}

export interface AuthTokens {
  access: string;
  refresh: string;
  user: User;
}

export interface DatabaseConnection {
  id: string;
  name: string;
  db_type: 'postgresql' | 'mysql' | 'mongodb';
  host: string;
  port: number;
  database_name: string;
  username: string;
  is_active: boolean;
  created_at: string;
  last_used_at: string | null;
}

export interface ChatSession {
  id: string;
  title: string;
  db_type: 'sql' | 'mongodb' | 'csv';
  db_connection: DatabaseConnection | null;
  created_at: string;
  updated_at: string;
  message_count: number;
}

export interface ChatMessage {
  id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  generated_code: string | null;
  code_language: string | null;
  result_data: Record<string, unknown> | null;
  created_at: string;
}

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
  virtual_collections?: Record<string, unknown>;
  figures?: string[];
  result?: unknown;
  error?: string;
  execution_time_ms?: number;
  session_id?: string;
  // SQL execution results
  execution_result?: Record<string, unknown>[];
  columns?: string[];
  row_count?: number;
  affected_rows?: number;
  // Optimization info
  optimization?: {
    explanation?: string;
    issues?: string;
    optimized_sql?: string;
    index_suggestions?: string;
  };
  // Database advice/recommendations
  advice?: string;
}

export interface CSVUploadResponse {
  success: boolean;
  preview: Record<string, unknown>[];
  columns: string[];
  rows: number;
  data: Record<string, unknown>[];
  error?: string;
}

export interface LoginHistory {
  id: string;
  ip_address: string;
  user_agent: string;
  login_time: string;
  success: boolean;
}

export interface QueryHistory {
  id: string;
  query_type: string;
  input_text: string;
  generated_query: string | null;
  status: string;
  error_message: string | null;
  execution_time_ms: number | null;
  created_at: string;
}

// Token management
const TOKEN_KEY = 'intelliquery_access_token';
const REFRESH_KEY = 'intelliquery_refresh_token';

export const getAccessToken = (): string | null => localStorage.getItem(TOKEN_KEY);
export const getRefreshToken = (): string | null => localStorage.getItem(REFRESH_KEY);

export const setTokens = (access: string, refresh: string): void => {
  localStorage.setItem(TOKEN_KEY, access);
  localStorage.setItem(REFRESH_KEY, refresh);
};

export const clearTokens = (): void => {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(REFRESH_KEY);
};

// Extend Axios config for retry flag
interface RetryConfig extends InternalAxiosRequestConfig {
  _retry?: boolean;
}

// Create axios instance
const createApiClient = (): AxiosInstance => {
  const client = axios.create({
    baseURL: API_BASE_URL,
    headers: {
      'Content-Type': 'application/json',
    },
  });

  // Request interceptor to add auth token
  client.interceptors.request.use(
    (config) => {
      const token = getAccessToken();
      if (token) {
        config.headers.Authorization = `Bearer ${token}`;
      }
      return config;
    },
    (error) => Promise.reject(error)
  );

  // Response interceptor to handle token refresh
  client.interceptors.response.use(
    (response) => response,
    async (error: AxiosError) => {
      const originalRequest = error.config as RetryConfig;
      
      if (error.response?.status === 401 && originalRequest && !originalRequest._retry) {
        originalRequest._retry = true;
        
        const refreshToken = getRefreshToken();
        if (refreshToken) {
          try {
            const response = await axios.post(`${API_BASE_URL}/auth/token/refresh/`, {
              refresh: refreshToken,
            });
            
            const { access } = response.data;
            setTokens(access, refreshToken);
            
            originalRequest.headers.Authorization = `Bearer ${access}`;
            return client(originalRequest);
          } catch {
            clearTokens();
            window.location.href = '/login';
          }
        }
      }
      
      return Promise.reject(error);
    }
  );

  return client;
};

const apiClient = createApiClient();

// API methods
export const api = {
  // Health check
  healthCheck: async (): Promise<{ status: string; message: string; version: string }> => {
    const response = await apiClient.get('/health/');
    return response.data;
  },

  // Auth endpoints
  auth: {
    register: async (data: {
      username: string;
      email: string;
      password: string;
      password_confirm: string;
      first_name?: string;
      last_name?: string;
    }): Promise<AuthTokens> => {
      const response = await apiClient.post('/auth/register/', data);
      const tokens = response.data;
      setTokens(tokens.access, tokens.refresh);
      return tokens;
    },

    login: async (data: { username: string; password: string }): Promise<AuthTokens> => {
      const response = await apiClient.post('/auth/login/', data);
      const tokens = response.data;
      setTokens(tokens.access, tokens.refresh);
      return tokens;
    },

    logout: async (): Promise<void> => {
      try {
        const refreshToken = getRefreshToken();
        if (refreshToken) {
          await apiClient.post('/auth/logout/', { refresh: refreshToken });
        }
      } finally {
        clearTokens();
      }
    },

    getProfile: async (): Promise<UserProfile> => {
      const response = await apiClient.get('/auth/profile/');
      return response.data;
    },

    updateProfile: async (data: {
      first_name?: string;
      last_name?: string;
      email?: string;
      bio?: string;
    }): Promise<UserProfile> => {
      const response = await apiClient.patch('/auth/profile/', data);
      return response.data;
    },

    changePassword: async (data: {
      old_password: string;
      new_password: string;
    }): Promise<{ message: string }> => {
      const response = await apiClient.post('/auth/change-password/', data);
      return response.data;
    },

    getLoginHistory: async (): Promise<LoginHistory[]> => {
      const response = await apiClient.get('/auth/login-history/');
      return response.data;
    },
  },

  // Database connections
  connections: {
    list: async (): Promise<DatabaseConnection[]> => {
      const response = await apiClient.get('/connections/');
      return response.data;
    },

    create: async (data: {
      name: string;
      db_type: 'postgresql' | 'mysql' | 'mongodb';
      host: string;
      port?: number;
      database_name: string;
      username?: string;
      password?: string;
    }): Promise<DatabaseConnection> => {
      const response = await apiClient.post('/connections/', data);
      return response.data;
    },

    get: async (id: string): Promise<DatabaseConnection> => {
      const response = await apiClient.get(`/connections/${id}/`);
      return response.data;
    },

    update: async (id: string, data: Partial<DatabaseConnection>): Promise<DatabaseConnection> => {
      const response = await apiClient.patch(`/connections/${id}/`, data);
      return response.data;
    },

    delete: async (id: string): Promise<void> => {
      await apiClient.delete(`/connections/${id}/`);
    },

    test: async (data: {
      db_type: 'postgresql' | 'mysql' | 'mongodb';
      host: string;
      port?: number;
      database_name: string;
      username?: string;
      password?: string;
    }): Promise<{ success: boolean; message: string; collections?: string[] }> => {
      const response = await apiClient.post('/connections/test/', data);
      return response.data;
    },
  },

  // Chat sessions
  chat: {
    listSessions: async (): Promise<ChatSession[]> => {
      const response = await apiClient.get('/chat/sessions/');
      return response.data;
    },

    createSession: async (data: {
      title?: string;
      db_type: 'sql' | 'mongodb' | 'csv';
      db_connection?: string;
    }): Promise<ChatSession> => {
      const response = await apiClient.post('/chat/sessions/', data);
      return response.data;
    },

    getSession: async (id: string): Promise<ChatSession> => {
      const response = await apiClient.get(`/chat/sessions/${id}/`);
      return response.data;
    },

    updateSession: async (id: string, data: { title?: string }): Promise<ChatSession> => {
      const response = await apiClient.patch(`/chat/sessions/${id}/`, data);
      return response.data;
    },

    deleteSession: async (id: string): Promise<void> => {
      await apiClient.delete(`/chat/sessions/${id}/`);
    },

    getMessages: async (sessionId: string): Promise<ChatMessage[]> => {
      const response = await apiClient.get(`/chat/sessions/${sessionId}/messages/`);
      return response.data;
    },

    clearMessages: async (sessionId: string): Promise<void> => {
      await apiClient.delete(`/chat/sessions/${sessionId}/clear/`);
    },
  },

  // Query endpoints
  query: {
    sql: async (data: {
      query: string;
      session_id?: string;
      connection_id?: string;
    }): Promise<QueryResponse> => {
      const response = await apiClient.post('/query/sql/', data);
      return response.data;
    },

    mongo: async (data: {
      query: string;
      session_id?: string;
      connection_id?: string;
      csv_data?: Record<string, unknown>[];
    }): Promise<QueryResponse> => {
      const response = await apiClient.post('/query/mongo/', data);
      return response.data;
    },

    uploadCSV: async (file: File): Promise<CSVUploadResponse> => {
      const formData = new FormData();
      formData.append('file', file);
      const response = await apiClient.post('/query/csv/upload/', formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      });
      return response.data;
    },

    analyzeCSV: async (data: {
      query: string;
      csv_data: Record<string, unknown>[];
      session_id?: string;
    }): Promise<QueryResponse> => {
      const response = await apiClient.post('/query/csv/analyze/', data);
      return response.data;
    },

    getHistory: async (params?: {
      type?: string;
      status?: string;
      limit?: number;
    }): Promise<QueryHistory[]> => {
      const response = await apiClient.get('/query/history/', { params });
      return response.data;
    },
  },
};

// Auth context helpers
export const isAuthenticated = (): boolean => {
  return !!getAccessToken();
};

export default api;
