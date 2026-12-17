import api from './api';

export const slaService = {
  listRules: () => api.get('/sla/rules'),
  createRule: (data: any) => api.post('/sla/rules', data),
  updateRule: (id: string, data: any) => api.patch(`/sla/rules/${id}`, data),
  evaluate: () => api.post('/sla/evaluate'),
  atRisk: () => api.get('/sla/at-risk'),
  breached: () => api.get('/sla/breached'),
};

export const notificationService = {
  list: () => api.get('/notifications/'),
  markRead: (ids: string[]) => api.post('/notifications/mark-read', { notification_ids: ids }),
  create: (data: any) => api.post('/notifications/', data),
};

export const reportService = {
  dashboard: () => api.get('/reports/dashboard'),
};

export const adminService = {
  listUsers: () => api.get('/users/'),
  listAgents: () => api.get('/users/agents'),
  listRoles: () => api.get('/users/roles/'),
  createRole: (data: any) => api.post('/users/roles/', data),
  createUser: (data: any) => api.post('/users/', data),
  updateUser: (id: string, data: any) => api.patch(`/users/${id}`, data),
  deleteUser: (id: string) => api.delete(`/users/${id}`),
  auditLogs: (params: any) => api.get('/admin/audit-logs', { params }),
  createAuditLog: (data: any) => api.post('/admin/audit-logs', data),
};
