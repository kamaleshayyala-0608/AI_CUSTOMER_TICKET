import { ticketService } from '@/services/ticketService';
import { customerService } from '@/services/customerService';
import { useAuth } from '@/contexts/AuthContext';
import { useEffect, useState } from 'react';
import { Badge } from '@/components/Badge';
import { Button } from '@/components/Button';
import { Ticket as TicketIcon, Clock, Search } from 'lucide-react';
import { toast } from 'sonner';

const statusColor: Record<string, string> = {
  NEW: 'bg-blue-100 text-blue-800',
  ASSIGNED: 'bg-indigo-100 text-indigo-800',
  IN_PROGRESS: 'bg-purple-100 text-purple-800',
  PENDING: 'bg-amber-100 text-amber-800',
  RESOLVED: 'bg-green-100 text-green-800',
  CLOSED: 'bg-gray-100 text-gray-800',
  REOPENED: 'bg-orange-100 text-orange-800',
  ESCALATED: 'bg-red-100 text-red-800',
};

export default function CustomerTickets() {
  const { user } = useAuth();
  const [tickets, setTickets] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [filters, setFilters] = useState({ status: '', priority: '', search: '' });

  useEffect(() => {
    loadTickets();
  }, [filters]);

  async function loadTickets() {
    setLoading(true);
    try {
      const me = await customerService.me();
      const customerId = me.data.id;
      const res = await ticketService.list({ customer_id: customerId, page: 1, page_size: 100, ...filters });
      setTickets(res.data.items || []);
    } catch (e) {
      toast.error('Failed to load tickets');
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">My Tickets</h1>
          <p className="text-gray-600">Track your support requests</p>
        </div>
        <Button href="/customer/tickets/new" className="flex items-center gap-2">
          <TicketIcon size={18} /> New Ticket
        </Button>
      </div>
      <div className="flex flex-wrap gap-2">
        <input className="rounded-lg border border-gray-300 px-3 py-2 text-sm focus:ring-2 focus:ring-primary outline-none" placeholder="Search tickets..." value={filters.search} onChange={(e) => setFilters({ ...filters, search: e.target.value })} />
        <select className="rounded-lg border border-gray-300 px-3 py-2 text-sm focus:ring-2 focus:ring-primary outline-none" value={filters.status} onChange={(e) => setFilters({ ...filters, status: e.target.value })}>
          <option value="">All Status</option>
          <option value="NEW">New</option><option value="ASSIGNED">Assigned</option><option value="IN_PROGRESS">In Progress</option><option value="PENDING">Pending</option><option value="RESOLVED">Resolved</option><option value="CLOSED">Closed</option>
        </select>
      </div>
      <div className="rounded-lg border border-gray-200 bg-white shadow-sm overflow-hidden">
        <table className="w-full text-sm text-left">
          <thead className="bg-gray-50">
            <tr>
              <th className="px-4 py-3 font-medium text-gray-600">Ticket #</th>
              <th className="px-4 py-3 font-medium text-gray-600">Subject</th>
              <th className="px-4 py-3 font-medium text-gray-600">Status</th>
              <th className="px-4 py-3 font-medium text-gray-600">Updated</th>
              <th className="px-4 py-3 font-medium text-gray-600">Action</th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr><td colSpan={5} className="px-4 py-10 text-center text-gray-500">Loading...</td></tr>
            ) : tickets.length === 0 ? (
              <tr><td colSpan={5} className="px-4 py-10 text-center text-gray-500">No tickets found.</td></tr>
            ) : (
              tickets.map((t) => (
                <tr key={t.id} className="border-b border-gray-100 hover:bg-gray-50">
                  <td className="px-4 py-3 font-mono">{t.ticket_number}</td>
                  <td className="px-4 py-3">{t.subject}</td>
                  <td className="px-4 py-3"><Badge className={statusColor[t.status?.name || '']}>{t.status?.name}</Badge></td>
                  <td className="px-4 py-3 text-gray-500">{new Date(t.updated_at || t.created_at).toLocaleDateString()}</td>
                  <td className="px-4 py-3"><Button size="sm" href={`/customer/tickets/${t.id}`}>View</Button></td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
