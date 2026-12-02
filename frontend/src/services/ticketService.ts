import api from './api';

export const ticketService = {
  lookups: () => api.get('/tickets/meta/lookups'),
  list: (params: any) => api.get('/tickets', { params }),
  create: (data: any) => api.post('/tickets', data),
  get: (id: string) => api.get(`/tickets/${id}`),
  update: (id: string, data: any) => api.patch(`/tickets/${id}`, data),
  assign: (id: string, agent_id: string) => api.post(`/tickets/${id}/assign`, { agent_id }),
  changeStatus: (id: string, status_id: string, reason?: string) =>
    api.post(`/tickets/${id}/status`, { status_id, reason }),
  addComment: (id: string, content: string, is_internal = false) =>
    api.post(`/tickets/${id}/comments`, { content, is_internal }),
  listComments: (id: string) => api.get(`/tickets/${id}/comments`),
  uploadAttachment: (id: string, file: File) => {
    const form = new FormData();
    form.append('file', file);
    return api.post(`/tickets/${id}/attachments`, form, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },
};
