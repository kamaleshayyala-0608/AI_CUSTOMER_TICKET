import { useParams, useNavigate } from 'react-router-dom';
import { useState, useEffect } from 'react';
import { useAuth } from '@/contexts/AuthContext';
import { ticketService } from '@/services/ticketService';
import { Button } from '@/components/Button';
import { Badge } from '@/components/Badge';
import { Ticket as TicketIcon, Clock, MessageCircle, Paperclip, Upload, Loader2 } from 'lucide-react';
import { toast } from 'sonner';

export default function CustomerTicketDetail() {
  const { id } = useParams<{ id: string }>();
  const { user } = useAuth();
  const [ticket, setTicket] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [comment, setComment] = useState('');
  const [internal, setInternal] = useState(false);
  const [file, setFile] = useState<File | null>(null);

  useEffect(() => {
    if (id) loadTicket();
  }, [id]);

  async function loadTicket() {
    setLoading(true);
    try {
      const res = await ticketService.get(id!);
      setTicket(res.data);
    } catch (e) {
      toast.error('Failed to load ticket');
    } finally {
      setLoading(false);
    }
  }

  async function addComment() {
    if (!comment.trim()) return;
    try {
      await ticketService.addComment(id!, comment, internal);
      setComment('');
      setInternal(false);
      loadTicket();
    } catch (e) {
      toast.error('Failed to add comment');
    }
  }

  async function uploadFile() {
    if (!file) return;
    try {
      await ticketService.uploadAttachment(id!, file);
      setFile(null);
      loadTicket();
      toast.success('File uploaded');
    } catch (e) {
      toast.error('Upload failed');
    }
  }

  const statusColor: Record<string, string> = {
  NEW: 'bg-blue-100 text-blue-800', ASSIGNED: 'bg-indigo-100 text-indigo-800',
  IN_PROGRESS: 'bg-purple-100 text-purple-800', PENDING: 'bg-amber-100 text-amber-800',
  RESOLVED: 'bg-green-100 text-green-800', CLOSED: 'bg-gray-100 text-gray-800',
  REOPENED: 'bg-orange-100 text-orange-800', ESCALATED: 'bg-red-100 text-red-800',
};

function priorityBadge(name?: string) {
  switch (name) {
    case 'CRITICAL': return 'bg-red-100 text-red-800';
    case 'HIGH': return 'bg-orange-100 text-orange-800';
    case 'MEDIUM': return 'bg-amber-100 text-amber-800';
    default: return 'bg-gray-100 text-gray-800';
  }
}

  if (!ticket) return <div className="p-4 text-center"><Loader2 className="w-6 h-6 animate-spin" /></div>;

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Ticket {ticket.ticket_number}</h1>
          <p className="text-gray-600">{ticket.subject}</p>
        </div>
        <div className="flex gap-2">
          <Badge className={statusColor[ticket.status?.name || '']}>{ticket.status?.name}</Badge>
          <Badge className={priorityBadge(ticket.priority?.name)}>{ticket.priority?.name}</Badge>
          <Badge>{ticket.sla_status || 'ON_TRACK'}</Badge>
        </div>
      </div>
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="rounded-lg border border-gray-200 p-4 bg-white">
          <p className="text-xs text-gray-500 uppercase">Customer</p>
          <p className="font-medium">{ticket.customer_id}</p>
        </div>
        <div className="rounded-lg border border-gray-200 p-4 bg-white">
          <p className="text-xs text-gray-500 uppercase">Category</p>
          <p className="font-medium">{ticket.category?.name || '-'}</p>
        </div>
        <div className="rounded-lg border border-gray-200 p-4 bg-white">
          <p className="text-xs text-gray-500 uppercase">Assigned Agent</p>
          <p className="font-medium">{ticket.assigned_agent_id || 'Unassigned'}</p>
        </div>
        <div className="rounded-lg border border-gray-200 p-4 bg-white">
          <p className="text-xs text-gray-500 uppercase">Source</p>
          <p className="font-medium">{ticket.source}</p>
        </div>
      </div>
      <div className="rounded-lg border border-gray-200 p-4 bg-white">
        <p className="text-sm text-gray-900">{ticket.description}</p>
      </div>
      {ticket.ai_summary && (
        <div className="rounded-lg border border-blue-100 p-4 bg-blue-50">
          <p className="text-xs text-blue-600 mb-1 uppercase">AI Summary</p>
          <p className="text-sm text-gray-900">{ticket.ai_summary}</p>
        </div>
      )}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="space-y-3">
          <h2 className="font-semibold text-gray-900">Conversation</h2>
          <div className="space-y-3 max-h-96 overflow-y-auto p-3 rounded-lg border border-gray-200 bg-gray-50">
            {ticket.comments?.map((c: any) => (
              <div key={c.id} className={`p-3 rounded-lg ${c.is_internal ? 'bg-gray-100 border border-gray-200' : 'bg-white border border-gray-300'}`}>
                <p className="text-xs text-gray-500 mb-1">{c.author_type} • {new Date(c.created_at).toLocaleString()}</p>
                <p className="text-sm">{c.content}</p>
                {c.is_internal && <span className="text-[10px] uppercase text-gray-400 mt-1">Internal note</span>}
              </div>
            ))}
          </div>
          <div className="mt-3">
            <label className="block text-sm font-medium text-gray-700 mb-1">Add a comment</label>
            <textarea className="w-full rounded-lg border border-gray-300 px-3 py-2 focus:ring-2 focus:ring-primary outline-none" value={comment} onChange={(e) => setComment(e.target.value)} rows={2} />
            <div className="flex items-center gap-2 mt-2">
              <input type="checkbox" checked={internal} onChange={(e) => setInternal(e.target.checked)} />
              <span className="text-xs text-gray-500">Internal note (agents only)</span>
            </div>
            <Button onClick={addComment} size="sm">Send</Button>
          </div>
        </div>
        <div className="space-y-3">
          <h2 className="font-semibold text-gray-900">Attachments</h2>
          <div className="space-y-2">
            {ticket.attachments?.map((a: any) => (
              <div key={a.id} className="flex items-center justify-between p-2 rounded-lg border border-gray-200 bg-gray-50">
                <span className="text-sm">{a.original_filename}</span>
                <span className="text-xs text-gray-500">{a.mime_type}</span>
              </div>
            ))}
          </div>
          <div className="border-2 border-dashed border-gray-300 rounded-lg p-4 text-center hover:border-primary cursor-pointer">
            <Upload size={20} className="mb-2 text-gray-400" />
            <input type="file" className="hidden" onChange={(e) => setFile(e.target.files?.[0] || null)} />
            <Button size="sm" variant="outline" onClick={() => (document.querySelector('input[type="file"]') as HTMLInputElement)?.click()}>
              Upload file
            </Button>
          </div>
        </div>
      </div>
    </div>
  );
}
