import { useEffect, useState } from 'react';
import { Ticket as TicketIcon, Search, Filter, AlertTriangle, Clock } from 'lucide-react';
import { ticketService } from '@/services/ticketService';
import { Badge } from '@/components/Badge';
import { Button } from '@/components/Button';
import { toast } from 'sonner';

const statusColor: Record<string, string> = {
  NEW: 'bg-blue-100 text-blue-800', ASSIGNED: 'bg-indigo-100 text-indigo-800',
  IN_PROGRESS: 'bg-purple-100 text-purple-800', WAITING_FOR_CUSTOMER: 'bg-amber-100 text-amber-800',
  RESOLVED: 'bg-green-100 text-green-800', CLOSED: 'bg-gray-100 text-gray-800',
  REOPENED: 'bg-orange-100 text-orange-800', ESCALATED: 'bg-red-100 text-red-800',
};

const slaColor: Record<string, string> = {
  ON_TRACK: 'bg-green-100 text-green-800',
  APPROACHING_DEADLINE: 'bg-orange-100 text-orange-800',
  BREACHED: 'bg-red-100 text-red-800',
};

export default function AgentTickets() {
  const [tickets, setTickets] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [filters, setFilters] = useState({ status: '', search: '' });

  useEffect(() => { load(); }, [filters]);

  async function load() {
    setLoading(true);
    try {
      const res = await ticketService.list({ page: 1, page_size: 100, ...filters });
      setTickets(res.data.items || []);
    } catch (e) { toast.error('Failed to load'); }
    finally { setLoading(false); }
  }

  function getSlaDisplay(ticket: any) {
    const slaStatus = ticket.sla_status || 'ON_TRACK';
    const deadline = ticket.sla_record?.resolution_deadline;
    
    if (slaStatus === 'BREACHED') {
      return (
        <Badge className={slaColor.BREACHED}>
          <AlertTriangle className="w-3 h-3 mr-1" /> BREACHED
        </Badge>
      );
    }
    
    if (deadline) {
      const deadlineDate = new Date(deadline);
      const now = new Date();
      const diffHours = (deadlineDate.getTime() - now.getTime()) / (1000 * 60 * 60);
      
      if (diffHours <= 4) {
        return (
          <Badge className={slaColor.APPROACHING_DEADLINE}>
            <Clock className="w-3 h-3 mr-1" /> {diffHours.toFixed(1)}h
          </Badge>
        );
      }
    }
    
    return <Badge className={slaColor.ON_TRACK}>ON_TRACK</Badge>;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div><h1 className="text-2xl font-bold text-gray-900">My Assigned Tickets</h1></div>
        <div className="flex gap-2">
          <input className="rounded-lg border border-gray-300 px-3 py-2 text-sm focus:ring-2 focus:ring-primary outline-none" placeholder="Search..." value={filters.search} onChange={(e) => setFilters({ ...filters, search: e.target.value })} />
          <select className="rounded-lg border border-gray-300 px-3 py-2 text-sm focus:ring-2 focus:ring-primary outline-none" value={filters.status} onChange={(e) => setFilters({ ...filters, status: e.target.value })}>
            <option value="">All</option>
            <option value="NEW">New</option>
            <option value="ASSIGNED">Assigned</option>
            <option value="IN_PROGRESS">In Progress</option>
            <option value="WAITING_FOR_CUSTOMER">Waiting for Customer</option>
            <option value="RESOLVED">Resolved</option>
            <option value="REOPENED">Reopened</option>
          </select>
        </div>
      </div>
      <div className="rounded-lg border border-gray-200 bg-white shadow-sm overflow-hidden">
        <table className="w-full text-sm text-left">
          <thead className="bg-gray-50">
            <tr>
              <th className="px-4 py-3 font-medium text-gray-600">Ticket #</th>
              <th className="px-4 py-3 font-medium text-gray-600">Subject</th>
              <th className="px-4 py-3 font-medium text-gray-600">Customer</th>
              <th className="px-4 py-3 font-medium text-gray-600">Status</th>
              <th className="px-4 py-3 font-medium text-gray-600">Priority</th>
              <th className="px-4 py-3 font-medium text-gray-600">SLA Deadline</th>
              <th className="px-4 py-3 font-medium text-gray-600">Action</th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr><td colSpan={7} className="px-4 py-10 text-center text-gray-500">Loading...</td></tr>
            ) : tickets.length === 0 ? (
              <tr><td colSpan={7} className="px-4 py-10 text-center text-gray-500">No assigned tickets.</td></tr>
            ) : (
              tickets.map((t) => (
                <tr key={t.id} className="border-b border-gray-100 hover:bg-gray-50">
                  <td className="px-4 py-3 font-mono">{t.ticket_number}</td>
                  <td className="px-4 py-3">{t.subject}</td>
                  <td className="px-4 py-3">{t.customer_id}</td>
                  <td className="px-4 py-3"><Badge className={statusColor[t.status?.name || '']}>{t.status?.name}</Badge></td>
                  <td className="px-4 py-3">{t.priority?.name || '-'}</td>
                  <td className="px-4 py-3">{getSlaDisplay(t)}</td>
                  <td className="px-4 py-3"><Button size="sm" href={`/agent/tickets/${t.id}`}>Open</Button></td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
