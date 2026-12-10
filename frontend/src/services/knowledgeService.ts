import api from './api';

export const knowledgeService = {
  list: (params: any) => api.get('/knowledge/documents', { params }),
  get: (id: string) => api.get(`/knowledge/documents/${id}`),
  create: (data: any) => api.post('/knowledge/documents', data),
  upload: (data: FormData) => api.post('/knowledge/documents/upload', data, {
    headers: { 'Content-Type': 'multipart/form-data' },
  }),
  update: (id: string, data: any) => api.patch(`/knowledge/documents/${id}`, data),
  replace: (id: string, file: File) => {
    const form = new FormData();
    form.append('file', file);
    return api.post(`/knowledge/documents/${id}/replace`, form, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },
  remove: (id: string) => api.delete(`/knowledge/documents/${id}`),
  download: (id: string) => {
    return api.get(`/knowledge/documents/${id}/download`, {
      responseType: 'blob',
    }).then((res) => {
      const url = window.URL.createObjectURL(new Blob([res.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', res.headers['content-disposition']?.includes('filename=')
        ? res.headers['content-disposition'].split('filename=')[1].replace(/"/g, '')
        : 'document');
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
    });
  },
  approve: (id: string) => api.post(`/knowledge/documents/${id}/approve`),
  reject: (id: string) => api.post(`/knowledge/documents/${id}/reject`),
  chunks: (id: string) => api.get(`/knowledge/documents/${id}/chunks`),
  search: (data: { query: string; limit?: number }) => api.post('/knowledge/search', data),
};
