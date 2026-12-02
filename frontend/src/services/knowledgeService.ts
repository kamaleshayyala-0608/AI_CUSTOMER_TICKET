import api from './api';

export const knowledgeService = {
  list: (params: any) => api.get('/knowledge/documents', { params }),
  get: (id: string) => api.get(`/knowledge/documents/${id}`),
  create: (data: any) => api.post('/knowledge/documents', data),
  update: (id: string, data: any) => api.patch(`/knowledge/documents/${id}`, data),
  approve: (id: string) => api.post(`/knowledge/documents/${id}/approve`),
  reject: (id: string) => api.post(`/knowledge/documents/${id}/reject`),
  chunks: (id: string) => api.get(`/knowledge/documents/${id}/chunks`),
  search: (data: { query: string; limit?: number }) => api.post('/knowledge/search', data),
};
