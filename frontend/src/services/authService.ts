import api from './api';

export const authService = {
  login: (email: string, password: string) =>
    api.post('/api/auth/login', new URLSearchParams({ username: email, password }).toString(), {
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    }),
  register: (data: { email: string; password: string; full_name?: string; role_id?: string }) =>
    api.post('/api/auth/register', data),
  me: () => api.get('/api/auth/me'),
};
