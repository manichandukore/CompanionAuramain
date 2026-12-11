import axios, { AxiosInstance, AxiosResponse } from 'axios';

const rawBaseUrl = (import.meta.env.VITE_API_BASE_URL || '').trim();
const BASE_URL = rawBaseUrl;
export const USE_MOCK_API = import.meta.env.VITE_USE_MOCK_API === 'true';

// Keep auth token strictly in JS memory (never in localStorage/sessionStorage)
let inMemoryAuthToken: string | null = null;

export function getAuthToken(): string | null {
  return inMemoryAuthToken;
}

export function setAuthToken(token: string | null): void {
  inMemoryAuthToken = token;
}

export function clearAuthToken(): void {
  inMemoryAuthToken = null;
}

export function hasAuthToken(): boolean {
  return Boolean(inMemoryAuthToken);
}

// Axios instance for same-origin Express API (/api/v1/*)
export const apiClient: AxiosInstance = axios.create({
  baseURL: BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 30000,
});

apiClient.interceptors.request.use(
  (config) => {
    const token = getAuthToken();
    if (token && config.headers) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

apiClient.interceptors.response.use(
  (response: AxiosResponse) => response,
  (error) => {
    if (error.response?.status === 401 && !error.config?.url?.includes('/auth/login')) {
      clearAuthToken();
      if (typeof window !== 'undefined') {
        window.dispatchEvent(new CustomEvent('senior-sathi:unauthorized'));
      }
    }
    return Promise.reject(error);
  }
);

// Helper for optional mock mode async delays
export const mockDelay = <T>(data: T, delayMs = 250): Promise<T> => {
  return new Promise((resolve) => setTimeout(() => resolve(data), delayMs));
};
