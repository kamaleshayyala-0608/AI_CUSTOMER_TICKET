import { useParams } from 'react-router-dom';
import { useState, useEffect } from 'react';
import { ticketService } from '@/services/ticketService';
import { Badge } from '@/components/Badge';
import { Button } from '@/components/Button';
import { MessageCircle, Ticket as TicketIcon, Clock } from 'lucide-react';
import { toast } from 'sonner';

export default function AgentTicketDetail() {
  const { id } = useParams<{ id: string }>();
  const [ticket, setTicket] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [comment, setComment] = useState('');
  const [internal, setInternal] = useState(true);
  const [lookups, setLookups] = useState<any>(null);

  useEffect(() => { if (id) load(); }, [id]);
  async function load() {
    setLoading(true);
    try {
      setTicket((await ticketService.get(id!)).data);
      const res = await ticketService.lookups();
      setLookups(res.data);
    } catch { toast.error('Failed to load'); }
    finally { setLoading(false); }
  }
  async function addComment() {
    if (!comment.trim()) return;
    try { await ticketService.addComment(id!, comment, internal); setComment(''); load(); }
    catch { toast.error('Failed'); }
  }
  async function changeStatus(statusId: string) {
    try { await ticketService.changeStatus(id!, statusId); load(); toast.success('Status updated'); }
    catch { toast.error('Failed'); }
  }

  const statusIdByName = lookups?.statuses?.reduce((acc: any, s: any) => { acc[s.name] = s.id; return acc; }, {}) || {};

  const statusColor: Record<string, string> = {
    NEW: 'bg-blue-100 text-blue-800', ASSIGNED: 'bg-indigo-100 text-indigo-800',
    IN_PROGRESS: 'bg-purple-100 text-purple-800', PENDING: 'bg-amber-100 text-amber-800',
    RESOLVED: 'bg-green-100 text-green-800', CLOSED: 'bg-gray-100 text-gray-800',
    REOPENED: 'bg-orange-100 text-orange-800', ESCALATED: 'bg-red-100 text-red-800',
  };

  if (!ticket) return <div className="p-4 text-center">Loading...</div>;

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Ticket {ticket.ticket_number}</h1>
          <p className="text-gray-600">{ticket.subject}</p>
        </div>
        <div className="flex gap-2">
          <Badge className={statusColor[ticket.status?.name || '']}>{ticket.status?.name}</Badge>
          {ticket.status?.name === 'RESOLVED' ? (
            <Button size="sm" onClick={() => changeStatus(statusIdByName['REOPENED'] || '')}>Reopen</Button>
          ) : (
            <Button size="sm" onClick={() => changeStatus(statusIdByName['RESOLVED'] || '')}>Resolve</Button>
          )}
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
          <p className="text-xs text-gray-500 uppercase">Priority</p>
          <p className="font-medium">{ticket.priority?.name || '-'}</p>
        </div>
        <div className="rounded-lg border border-gray-200 p-4 bg-white">
          <p className="text-xs text-gray-500 uppercase">SLA</p>
          <p className="font-medium">{ticket.sla_status || 'ON_TRACK'}</p>
        </div>
      </div>
      <div className="rounded-lg border border-gray-200 p-4 bg-white">
        <p className="text-sm text-gray-900">{ticket.description}</p>
      </div>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="space-y-3">
          <h2 className="font-semibold text-gray-900 flex items-center gap-2"><MessageCircle size={16} /> Conversation</h2>
          <div className="space-y-3 max-h-96 overflow-y-auto p-3 rounded-lg border border-gray-200 bg-gray-50">
            {ticket.comments?.map((c: any) => (
              <div key={c.id} className={`p-3 rounded-lg ${c.is_internal ? 'bg-gray-100 border border-gray-200' : 'bg-white border border-gray-300'}`}>
                <p className="text-xs text-gray-500 mb-1">{c.author_type}</p>
                <p className="text-sm">{c.content}</p>
                {c.is_internal && <span className="text-[10px] uppercase text-gray-400 mt-1">Internal</span>}
              </div>
            ))}
          </div>
          <div className="mt-3">
            <label className="block text-sm font-medium text-gray-700 mb-1">Add comment</label>
            <textarea className="w-full rounded-lg border border-gray-300 px-3 py-2 focus:ring-2 focus:ring-primary outline-none" value={comment} onChange={(e) => setComment(e.target.value)} rows={2} />
            <div className="flex items-center gap-2 mt-2">
              <input type="checkbox" checked={internal} onChange={(e) => setInternal(e.target.checked)} />
              <span className="text-xs text-gray-500">Internal note</span>
            </div>
            <Button onClick={addComment} size="sm">Send</Button>
          </div>
        </div>
        <div className="space-y-3">
          <h2 className="font-semibold text-gray-900">Change Status</h2>
          {['NEW', 'ASSIGNED', 'IN_PROGRESS', 'PENDING', 'RESOLVED', 'CLOSED'].map((s) => (
            <Button key={s} size="sm" variant="outline" className="w-full" onClick={() => changeStatus(statusIdByName[s] || '')}>{s}</Button>
          ))}
        </div>
      </div>
    </div>
  );
}
