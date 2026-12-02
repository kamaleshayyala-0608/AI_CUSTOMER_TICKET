import api from './api';

export const customerService = {
  me: () => api.get('/customers/me'),
  get: (id: string) => api.get(`/customers/${id}`),
  update: (id: string, data: any) => api.patch(`/customers/${id}`, data),
};
