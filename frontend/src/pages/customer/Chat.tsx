import { useState, useEffect, useRef, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useAuth } from '@/contexts/AuthContext';
import { aiService } from '@/services/aiService';
import { ticketService } from '@/services/ticketService';
import { Send, Ticket as TicketIcon, HelpCircle, Check, X, Loader2, ThumbsUp, ThumbsDown, Flag, RefreshCw } from 'lucide-react';
import { Button } from '@/components/Button';
import { toast } from 'sonner';
import { Badge } from '@/components/Badge';

type Message = {
  id?: string;
  role: string;
  content: string;
  sources: any[];
  created_at?: string;
};

export default function CustomerChat() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [feedbackPending, setFeedbackPending] = useState<{ messageId: string } | null>(null);
  const [resolutionPending, setResolutionPending] = useState<{ messageId: string } | null>(null);
  const [showRaiseTicket, setShowRaiseTicket] = useState(false);
  const [ticketDraft, setTicketDraft] = useState<{
    subject: string;
    description: string;
    ai_summary?: string;
    suggested_category?: string;
    suggested_priority?: string;
    product_name?: string;
    product_id?: string;
    escalation_reason?: string;
    conversation_id: string;
  } | null>(null);
  const [submittingTicket, setSubmittingTicket] = useState(false);
  const [ticketCreated, setTicketCreated] = useState<{ ticketNumber: string; ticketId: string } | null>(null);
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
    setResolutionPending(null);
    setShowRaiseTicket(false);
    setTicketDraft(null);
    setTicketCreated(null);
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!input.trim()) return;
    const userMessage: Message = { id: crypto.randomUUID(), role: 'user', content: input, sources: [] };
    setMessages((prev) => [...prev, userMessage]);
    setInput('');
    setLoading(true);
    setShowRaiseTicket(false);
    setTicketDraft(null);
    setTicketCreated(null);
    scrollToBottom();
    try {
      const res = await aiService.chat({ message: input, conversation_id: conversationId || undefined });
      setConversationId(res.data.conversation_id);
      const aiMessage: Message = {
        id: res.data.message_id,
        role: 'assistant',
        content: res.data.message,
        sources: res.data.sources || [],
        created_at: new Date().toISOString(),
      };
      setMessages((prev) => [...prev, aiMessage]);

      // Pre-fill ticket draft data (kept hidden until customer indicates issue is unresolved).
      if (res.data.escalation_suggested && res.data.classification) {
        const cls = res.data.classification;
        const product = res.data.identified_product || {};
        setTicketDraft({
          subject: cls.summary || `Support request from AI chat`,
          description: `Customer issue discussed in AI conversation.\n\nCustomer message: ${input}\n\nAI response: ${aiMessage.content}\n\n${cls.troubleshooting_steps && cls.troubleshooting_steps.length > 0 ? 'Troubleshooting attempted (per knowledge base):\n- ' + cls.troubleshooting_steps.join('\n- ') : ''}`,
          ai_summary: cls.summary,
          suggested_category: cls.category,
          suggested_priority: cls.priority,
          product_name: product.product_name,
          product_id: product.product_id,
          escalation_reason: res.data.escalation_reason,
          conversation_id: res.data.conversation_id,
        });
      }

      // Show resolution feedback prompt when AI provided troubleshooting steps.
      if (res.data.has_relevant_knowledge && !res.data.escalation_suggested) {
        setResolutionPending({ messageId: res.data.message_id });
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
      if (resolved === true) {
        setFeedbackPending(null);
        setResolutionPending(null);
        toast.success('Thank you! Glad the issue is resolved.');
      } else if (resolved === false) {
        // Customer says issue not resolved: offer human support / ticket.
        setResolutionPending(null);
        setShowRaiseTicket(true);
        toast.info("I'm sorry that didn't resolve your issue. I can connect you with our support team.");
      } else {
        setFeedbackPending(null);
        toast.success('Feedback recorded');
      }
    } catch (e) {
      toast.error('Failed to record feedback');
    }
  }

  async function requestHumanSupport() {
    setShowRaiseTicket(true);
    toast.info("I understand. Let's get you connected with our support team.");
  }

  async function submitTicket() {
    if (!ticketDraft || !conversationId) return;
    setSubmittingTicket(true);
    try {
      const res = await aiService.submitTicketFromAI({
        subject: ticketDraft.subject,
        description: ticketDraft.description,
        conversation_id: ticketDraft.conversation_id,
        ai_summary: ticketDraft.ai_summary,
        suggested_category: ticketDraft.suggested_category,
        suggested_priority: ticketDraft.suggested_priority,
        product_name: ticketDraft.product_name,
        product_id: ticketDraft.product_id,
        escalation_reason: ticketDraft.escalation_reason,
      });
      setTicketCreated({ ticketNumber: res.data.ticket_number, ticketId: res.data.ticket_id });
      setTicketDraft(null);
      setShowRaiseTicket(false);
      setResolutionPending(null);
      if (res.data.idempotent) {
        toast.info(`Ticket ${res.data.ticket_number} already exists for this conversation.`);
      } else {
        toast.success(`Ticket ${res.data.ticket_number} created and assigned.`);
      }
    } catch (err: any) {
      toast.error(err.response?.data?.detail || 'Failed to create ticket');
    } finally {
      setSubmittingTicket(false);
    }
  }

  function goToTicket() {
    if (ticketCreated) {
      navigate(`/customer/tickets/${ticketCreated.ticketId}`);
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
        {messages.length === 0 && !ticketCreated && (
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
              {m.role === 'assistant' && m.id && !feedbackPending && !resolutionPending && (
                <div className="mt-3 flex flex-wrap gap-2">
                  <Button size="sm" variant="ghost" onClick={() => { setFeedbackPending({ messageId: m.id! }); markFeedback(m.id!, true, true); }}>
                    <ThumbsUp size={14} /> Helpful
                  </Button>
                  <Button size="sm" variant="ghost" onClick={() => { setFeedbackPending({ messageId: m.id! }); markFeedback(m.id!, false); }}>
                    <ThumbsDown size={14} /> Not helpful
                  </Button>
                  <Button size="sm" variant="ghost" onClick={() => { setResolutionPending({ messageId: m.id! }); }}>
                    <Check size={14} /> Resolved my issue
                  </Button>
                  <Button size="sm" variant="ghost" onClick={() => { setResolutionPending({ messageId: m.id! }); markFeedback(m.id!, true, false); }}>
                    <X size={14} /> Not resolved
                  </Button>
                </div>
              )}
              {m.role === 'assistant' && resolutionPending && resolutionPending.messageId === m.id && (
                <div className="mt-3 p-3 rounded-lg border border-blue-200 bg-blue-50">
                  <p className="text-sm text-blue-800">
                    Did this resolve your issue? Use the buttons above to let me know. If not, I can connect you with our support team.
                  </p>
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
      {ticketCreated && (
        <div className="p-4 bg-green-50 border border-green-200 rounded-lg">
          <h3 className="text-sm font-semibold text-green-800 mb-1">Support ticket created</h3>
          <p className="text-sm text-green-700 mb-2">Ticket <span className="font-mono font-bold">{ticketCreated.ticketNumber}</span> has been created and linked to this conversation.</p>
          <div className="flex gap-2">
            <Button onClick={goToTicket} size="sm">View Ticket</Button>
            <Button variant="outline" size="sm" onClick={startNewConversation}>New Conversation</Button>
          </div>
        </div>
      )}
      {!ticketCreated && showRaiseTicket && ticketDraft && (
        <div className="p-4 border border-amber-200 bg-amber-50 rounded-lg">
          <h3 className="text-sm font-semibold text-amber-800 mb-2">Raise a support ticket</h3>
          <p className="text-xs text-amber-700 mb-3">Your issue hasn't been resolved through AI troubleshooting. Review the ticket details before submitting.</p>
          <div className="space-y-2 text-xs mb-3">
            <p><span className="font-medium">Subject:</span> {ticketDraft.subject}</p>
            <p><span className="font-medium">Suggested category:</span> {ticketDraft.suggested_category || 'General'}</p>
            <p><span className="font-medium">Suggested priority:</span> {ticketDraft.suggested_priority || 'Medium'}</p>
            {ticketDraft.escalation_reason && <p><span className="font-medium">Reason:</span> {ticketDraft.escalation_reason}</p>}
          </div>
          <div className="flex gap-2">
            <Button onClick={submitTicket} disabled={submittingTicket} size="sm">
              {submittingTicket ? <Loader2 className="w-4 h-4 animate-spin" /> : 'Create Ticket'}
            </Button>
            <Button variant="outline" size="sm" onClick={() => setShowRaiseTicket(false)}>Not now</Button>
          </div>
        </div>
      )}
      {!ticketCreated && showRaiseTicket && !ticketDraft && (
        <div className="p-4 border border-amber-200 bg-amber-50 rounded-lg">
          <h3 className="text-sm font-semibold text-amber-800 mb-2">Connect with support</h3>
          <p className="text-sm text-amber-700 mb-2">I understand your issue is still unresolved. Would you like to raise a support ticket? Our support team will review your issue and assist you.</p>
          <div className="flex gap-2">
            <Button onClick={requestHumanSupport} size="sm">Raise Ticket</Button>
            <Button variant="outline" size="sm" onClick={() => setShowRaiseTicket(false)}>Not now</Button>
          </div>
        </div>
      )}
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
      </div>
    </div>
  );
}
