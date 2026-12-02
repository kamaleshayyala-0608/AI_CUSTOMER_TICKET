import axios, { AxiosError } from 'axios';

const API_BASE = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

const api = axios.create({
  baseURL: `${API_BASE}/api`,
  headers: { 'Content-Type': 'application/json' },
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('css_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (res) => res,
  (error: AxiosError) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('css_token');
      localStorage.removeItem('css_user');
      if (window.location.pathname !== '/login') {
        window.location.href = '/login';
      }
    }
    return Promise.reject(error);
  },
);

export default api;

export function getToken(): string | null {
  return localStorage.getItem('css_token');
}

export function setToken(token: string, user: any) {
  localStorage.setItem('css_token', token);
  localStorage.setItem('css_user', JSON.stringify(user));
}

export function clearAuth() {
  localStorage.removeItem('css_token');
  localStorage.removeItem('css_user');
}

export function getUser(): any {
  const raw = localStorage.getItem('css_user');
  return raw ? JSON.parse(raw) : null;
}
