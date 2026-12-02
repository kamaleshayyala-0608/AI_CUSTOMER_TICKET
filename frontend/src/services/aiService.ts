import api from './api';

export const aiService = {
  chat: (data: { message: string; conversation_id?: string }) => api.post('/ai/chat', data),
  conversations: () => api.get('/ai/conversations'),
  messages: (conversation_id: string) => api.get(`/ai/conversations/${conversation_id}/messages`),
  feedback: (data: { conversation_id: string; message_id?: string; helpful: boolean; resolved?: boolean; comment?: string }) =>
    api.post('/ai/feedback', data),
  ticketDraft: (data: any) => api.post('/ai/ticket-draft', data),
  submitTicketFromAI: (data: any) => api.post('/ai/ticket-draft/submit', data),
};
