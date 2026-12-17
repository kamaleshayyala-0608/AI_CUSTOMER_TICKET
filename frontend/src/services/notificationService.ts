import api from './api';

export const notificationService = {
  list: (params: { skip?: number; limit?: number } = {}) => api.get('/notifications', { params }),
  unreadCount: () => api.get('/notifications/unread-count'),
  markRead: (notificationIds: string[]) =>
    api.post('/notifications/mark-read', { notification_ids: notificationIds }),
  markAllRead: () => api.patch('/notifications/mark-all-read'),
  markOneRead: (notificationId: string) => api.patch(`/notifications/${notificationId}/read`),
};