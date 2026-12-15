import { useParams } from 'react-router-dom';
import { useState, useEffect } from 'react';
import { ticketService } from '@/services/ticketService';
import { adminService } from '@/services/slaService';
import { Badge } from '@/components/Badge';
import { Button } from '@/components/Button';
import { MessageCircle, Ticket as TicketIcon, Clock, User as UserIcon } from 'lucide-react';
import { toast } from 'sonner';

export default function ManagerTicketDetail() {
  const { id } = useParams<{ id: string }>();
  const [ticket, setTicket] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [comment, setComment] = useState('');
  const [internal, setInternal] = useState(true);
  const [lookups, setLookups] = useState<any>(null);
  const [agents, setAgents] = useState<any[]>([]);
  const [agentsLoading, setAgentsLoading] = useState(false);
  const [selectedAgent, setSelectedAgent] = useState('');
  const [assigning, setAssigning] = useState(false);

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

  async function loadAgents() {
    setAgentsLoading(true);
    try { setAgents((await adminService.listAgents()).data || []); }
    catch { toast.error('Failed to load agents'); }
    finally { setAgentsLoading(false); }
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

  async function handleAssign() {
    if (!selectedAgent) { toast.error('Select an agent'); return; }
    setAssigning(true);
    try {
      await ticketService.assign(id!, selectedAgent);
      toast.success('Ticket assigned');
      setSelectedAgent('');
      load();
    } catch (err: any) {
      toast.error(err.response?.data?.detail || 'Assignment failed');
    } finally { setAssigning(false); }
  }

  const statusIdByName = lookups?.statuses?.reduce((acc: any, s: any) => { acc[s.name] = s.id; return acc; }, {}) || {};

  const statusColor: Record<string, string> = {
    NEW: 'bg-blue-100 text-blue-800', ASSIGNED: 'bg-indigo-100 text-indigo-800',
    IN_PROGRESS: 'bg-purple-100 text-purple-800', PENDING: 'bg-amber-100 text-amber-800',
    RESOLVED: 'bg-green-100 text-green-800', CLOSED: 'bg-gray-100 text-gray-800',
    REOPENED: 'bg-orange-100 text-orange-800', ESCALATED: 'bg-red-100 text-red-800',
  };

  if (!ticket) return <div className="p-4 text-center">Loading...</div>;

  const assignedAgentName = ticket.assigned_agent?.name || ticket.assigned_agent?.email || (ticket.assigned_agent_id ? 'Agent' : null);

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

      {/* Ticket Assignment */}
      <div className="rounded-lg border border-gray-200 p-4 bg-white space-y-4">
        <h2 className="font-semibold text-gray-900 flex items-center gap-2"><UserIcon size={16} /> Ticket Assignment</h2>
        <div className="flex flex-col md:flex-row md:items-center gap-4">
          <div className="flex-1">
            <p className="text-xs text-gray-500 uppercase mb-1">Current Assignment</p>
            <p className="font-medium">
              {assignedAgentName ? assignedAgentName : 'Unassigned'}
            </p>
          </div>
          <div className="flex-1">
            <p className="text-xs text-gray-500 uppercase mb-1">Select Support Agent</p>
            <select
              className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:ring-2 focus:ring-primary outline-none"
              value={selectedAgent}
              onChange={(e) => setSelectedAgent(e.target.value)}
              onFocus={() => { if (agents.length === 0) loadAgents(); }}
              disabled={assigning}
            >
              <option value="">Select an Agent</option>
              {agentsLoading ? (
                <option disabled>Loading...</option>
              ) : agents.length === 0 ? (
                <option disabled>No active agents available</option>
              ) : (
                agents.map((a: any) => (
                  <option key={a.id} value={a.id}>{a.name || a.email} – {a.email}</option>
                ))
              )}
            </select>
          </div>
          <div className="flex items-end">
            <Button size="sm" onClick={handleAssign} disabled={!selectedAgent || assigning}>
              {assigning ? 'Assigning...' : (ticket.assigned_agent_id ? 'Reassign Ticket' : 'Assign Ticket')}
            </Button>
          </div>
        </div>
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
              <label className="flex items-center gap-1 text-sm"><input type="checkbox" checked={internal} onChange={(e) => setInternal(e.target.checked)} /> Internal</label>
              <Button size="sm" onClick={addComment}>Send</Button>
            </div>
          </div>
        </div>
        <div className="space-y-3">
          <h2 className="font-semibold text-gray-900">Attachments</h2>
          <div className="space-y-2">
            {ticket.attachments?.map((a: any) => (
              <div key={a.id} className="text-sm text-gray-700">{a.original_filename}</div>
            ))}
            {(!ticket.attachments || ticket.attachments.length === 0) && (
              <p className="text-sm text-gray-500">No attachments.</p>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
