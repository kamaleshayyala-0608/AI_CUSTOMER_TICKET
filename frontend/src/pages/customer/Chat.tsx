import { useState, useEffect, useRef, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';import { useAuth } from '@/contexts/AuthContext';
import { aiService } from '@/services/aiService';
import { ticketService } from '@/services/ticketService';
import { notificationService } from '@/services/slaService';
import { Send, Ticket as TicketIcon, HelpCircle, Check, X, Loader2, ThumbsUp, ThumbsDown } from 'lucide-react';
import { Button } from '@/components/Button';
import { toast } from 'sonner';
import { Badge } from '@/components/Badge';

export default function CustomerChat() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [messages, setMessages] = useState<{ id?: string; role: string; content: string; sources: any[]; created_at?: string }[]>([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [feedbackPending, setFeedbackPending] = useState<{ messageId: string } | null>(null);
  const [ticketDraft, setTicketDraft] = useState<{ subject: string; description: string } | null>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    loadConversations();
  }, []);

  function scrollToBottom() {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }

  async function loadConversations() {
    try {
      const res = await aiService.conversations();
      const convs = res.data || [];
      if (convs.length > 0) {
        setConversationId(convs[0].id);
        loadMessages(convs[0].id);
      }
    } catch (e) {
      // ignore
    }
  }

  async function loadMessages(id: string) {
    try {
      const res = await aiService.messages(id);
      setMessages(res.data || []);
    } catch (e) {
      setMessages([]);
    }
  }

  async function startNewConversation() {
    setConversationId(null);
    setMessages([]);
    setFeedbackPending(null);
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!input.trim()) return;
    const userMessage = { id: crypto.randomUUID(), role: 'user' as const, content: input, sources: [] };
    setMessages((prev) => [...prev, userMessage]);
    setInput('');
    setLoading(true);
    scrollToBottom();
    try {
      const res = await aiService.chat({ message: input, conversation_id: conversationId || undefined });
      setConversationId(res.data.conversation_id);
      const aiMessage = {
        id: res.data.message_id,
        role: 'assistant' as const,
        content: res.data.message,
        sources: res.data.sources || [],
        created_at: new Date().toISOString(),
      };
      setMessages((prev) => [...prev, aiMessage]);
      if (res.data.escalation_suggested) {
        toast.warning("I couldn't find enough information to resolve this. Would you like to contact support?");
      }
    } catch (err: any) {
      toast.error(err.response?.data?.detail || 'AI response failed');
      setMessages((prev) => [...prev, { role: 'assistant', content: 'Sorry, something went wrong. Please try again.', sources: [] }]);
    } finally {
      setLoading(false);
      scrollToBottom();
    }
  }

  async function markFeedback(messageId: string, helpful: boolean, resolved?: boolean) {
    try {
      await aiService.feedback({ conversation_id: conversationId || '', message_id: messageId, helpful, resolved });
      setFeedbackPending(null);
      toast.success('Feedback recorded');
    } catch (e) {
      toast.error('Failed to record feedback');
    }
  }

  async function createTicketFromAI() {
    if (!conversationId) return;
    // build draft from last assistant message
    const lastAi = [...messages].reverse().find((m) => m.role === 'assistant');
    setTicketDraft({
      subject: `Support request from AI chat`,
      description: `Customer issue discussed in AI conversation.\n\nLast AI response:\n${lastAi?.content || ''}`,
    });
  }

  async function submitTicket() {
    if (!ticketDraft || !conversationId) return;
    try {
      const res = await aiService.submitTicketFromAI({
        subject: ticketDraft.subject,
        description: ticketDraft.description,
        conversation_id: conversationId,
        ai_summary: ticketDraft.description,
      });
      toast.success(`Ticket ${res.data.ticket_number} created`);
      setTicketDraft(null);
      navigate(`/customer/tickets/${res.data.ticket_id}`);
    } catch (err: any) {
      toast.error(err.response?.data?.detail || 'Failed to create ticket');
    }
  }

  return (
    <div className="max-w-3xl mx-auto h-[calc(100vh-140px)] flex flex-col bg-white rounded-lg border border-gray-200 shadow-sm overflow-hidden">
      <div className="bg-gray-900 text-white px-6 py-4 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="w-2 h-2 rounded-full bg-green-400 animate-pulse" />
          <h1 className="font-semibold">AI Support Assistant</h1>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" size="sm" onClick={startNewConversation}>New Conversation</Button>
        </div>
      </div>
      <div className="flex-1 overflow-y-auto p-4 space-y-4" ref={messagesEndRef}>
        {messages.length === 0 && (
          <div className="text-center text-gray-500 mt-20">
            <HelpCircle size={48} className="mx-auto mb-3 opacity-50" />
            <p>Ask me anything about our products, billing, or account.</p>
          </div>
        )}
        {messages.map((m, i) => (
          <div key={i} className={m.role === 'user' ? 'flex justify-end' : 'flex justify-start'}>
            <div className={`max-w-[85%] p-3 rounded-2xl ${
              m.role === 'user' ? 'bg-primary text-white' : 'bg-gray-100 text-gray-900'
            }`}>
              {m.content}
              {m.role === 'assistant' && m.sources && m.sources.length > 0 && (
                <div className="mt-2 pt-2 border-t border-gray-300/50">
                  <span className="text-xs text-gray-500 block mb-1">Sources:</span>
                  {m.sources.map((s: any, j) => (
                    <span key={j} className="text-xs text-primary underline">{s.title}</span>
                  ))}
                </div>
              )}
              {m.role === 'assistant' && m.id && !feedbackPending && (
                <div className="mt-3 flex gap-2">
                  <Button size="sm" variant="ghost" onClick={() => { setFeedbackPending({ messageId: m.id! }); markFeedback(m.id!, true, true); }}>
                    <ThumbsUp size={14} /> Helpful
                  </Button>
                  <Button size="sm" variant="ghost" onClick={() => { setFeedbackPending({ messageId: m.id! }); markFeedback(m.id!, false); }}>
                    <ThumbsDown size={14} /> Not helpful
                  </Button>
                </div>
              )}
            </div>
          </div>
        ))}
        {loading && (
          <div className="flex justify-start">
            <div className="bg-gray-100 p-3 rounded-2xl animate-pulse"><Loader2 className="w-4 h-4 animate-spin" /></div>
          </div>
        )}
      </div>
      <div className="border-t border-gray-200 p-4">
        <form onSubmit={handleSubmit} className="flex gap-2">
          <input
            className="flex-1 rounded-lg border border-gray-300 px-4 py-2 focus:ring-2 focus:ring-primary outline-none"
            placeholder="Type your message..." value={input} onChange={(e) => setInput(e.target.value)} disabled={loading}
          />
          <Button type="submit" disabled={loading || !input.trim()}>
            {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Send size={18} />}
          </Button>
        </form>
        {ticketDraft && (
          <div className="mt-3 p-3 rounded-lg border border-blue-200 bg-blue-50">
            <p className="text-sm text-blue-800 mb-2">Your issue may require assistance from our support team. Create a ticket?</p>
            <Button onClick={submitTicket} className="mr-2">Create Ticket</Button>
            <Button variant="outline" size="sm" onClick={() => setTicketDraft(null)}>Not now</Button>
          </div>
        )}
      </div>
    </div>
  );
}
