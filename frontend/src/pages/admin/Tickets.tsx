import { useEffect, useState } from 'react';
import { Ticket as TicketIcon, Clock, User, Search } from 'lucide-react';
import { ticketService } from '@/services/ticketService';
import { Badge } from '@/components/Badge';
import { Button } from '@/components/Button';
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

export default function AdminTickets() {
  const [tickets, setTickets] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('');

  useEffect(() => { load(); }, []);
  async function load() {
    setLoading(true);
    try {
      const res = await ticketService.list({ page: 1, page_size: 500, search: search || undefined });
      setTickets(res.data?.items || res.data || []);
    } catch { toast.error('Failed to load tickets'); } finally { setLoading(false); }
  }

  const filtered = tickets.filter((t) => {
    if (statusFilter && t.status?.name !== statusFilter) return false;
    if (search) {
      const q = search.toLowerCase();
      return (t.ticket_number || '').toLowerCase().includes(q) ||
        (t.subject || '').toLowerCase().includes(q) ||
        ((typeof t.customer === 'string' ? t.customer : t.customer?.name || '') || '').toLowerCase().includes(q);
    }
    return true;
  });

  const stats = {
    total: tickets.length,
    open: tickets.filter((t) => !['RESOLVED', 'CLOSED'].includes(t.status?.name || '')).length,
    resolved: tickets.filter((t) => t.status?.name === 'RESOLVED').length,
    escalated: tickets.filter((t) => t.status?.name === 'ESCALATED').length,
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Ticket Overview</h1>
          <p className="text-gray-600">All support tickets across the system</p>
        </div>
        <Button><TicketIcon className="w-4 h-4 mr-2" /> Raise Ticket</Button>
      </div>
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <StatCard title="Total Tickets" value={stats.total} icon={<TicketIcon />} />
        <StatCard title="Open" value={stats.open} icon={<Clock />} variant="blue" />
        <StatCard title="Resolved" value={stats.resolved} icon={<TicketIcon />} variant="green" />
        <StatCard title="Escalated" value={stats.escalated} icon={<Clock />} variant="red" />
      </div>
      <div className="rounded-lg border border-gray-200 bg-white shadow-sm overflow-hidden">
        <div className="px-4 py-3 border-b border-gray-200 flex flex-col md:flex-row gap-4 items-center md:justify-between">
          <div className="relative w-full md:w-72">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
            <input
              className="w-full pl-9 pr-4 py-2 rounded-lg border border-gray-200 bg-gray-50 text-sm focus:border-primary focus:ring-1 focus:ring-primary outline-none"
              placeholder="Search tickets..." value={search} onChange={(e) => setSearch(e.target.value)} />
          </div>
          <div className="flex gap-2 w-full md:w-auto">
            <button onClick={() => setStatusFilter('')} className="px-3 py-2 rounded-md border border-gray-200 bg-white text-gray-600 text-sm hover:bg-gray-50">All</button>
            {['NEW', 'ASSIGNED', 'IN_PROGRESS', 'PENDING', 'RESOLVED', 'CLOSED', 'ESCALATED'].map((s) => (
              <button key={s} onClick={() => setStatusFilter(s)}
                className={`px-3 py-2 rounded-md border text-sm ${
                  statusFilter === s ? 'bg-blue-600 text-white border-blue-600' : 'bg-white text-gray-600 border-gray-200 hover:bg-gray-50'
                }`}>
                {s}
              </button>
            ))}
          </div>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="bg-gray-50">
              <tr>
                <th className="px-4 py-3 font-medium text-gray-600">Ticket #</th>
                <th className="px-4 py-3 font-medium text-gray-600">Subject</th>
                <th className="px-4 py-3 font-medium text-gray-600">Customer</th>
                <th className="px-4 py-3 font-medium text-gray-600">Product</th>
                <th className="px-4 py-3 font-medium text-gray-600">Status</th>
                <th className="px-4 py-3 font-medium text-gray-600">Assigned Agent</th>
                <th className="px-4 py-3 font-medium text-gray-600">Updated</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr><td colSpan={7} className="px-4 py-10 text-center text-gray-500">Loading...</td></tr>
              ) : filtered.length === 0 ? (
                <tr><td colSpan={7} className="px-4 py-10 text-center text-gray-500">No tickets.</td></tr>
              ) : (
                filtered.map((t) => (
                  <tr key={t.id} className="border-b border-gray-100 hover:bg-gray-50">
                    <td className="px-4 py-3 font-mono text-sm">{t.ticket_number}</td>
                    <td className="px-4 py-3">{t.subject}</td>
                    <td className="px-4 py-3">{typeof t.customer === 'string' ? t.customer : t.customer?.name || '-'}</td>
                    <td className="px-4 py-3 text-sm text-gray-500">{t.product_name || t.product_id || '-'}</td>
                    <td className="px-4 py-3"><Badge className={statusColor[t.status?.name || '']}>{t.status?.name}</Badge></td>
                    <td className="px-4 py-3 text-sm text-gray-500">{typeof t.assigned_agent === 'string' ? t.assigned_agent : t.assigned_agent?.name || '-'}</td>
                    <td className="px-4 py-3 text-gray-500">{new Date(t.updated_at || t.created_at).toLocaleDateString()}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

function StatCard({ title, value, icon, variant = 'default' }: { title: string; value: number; icon: React.ReactNode; variant?: string }) {
  const colors: Record<string, { bg: string; border: string; text: string }> = {
    blue: { bg: 'bg-blue-50', border: 'border-blue-100', text: 'text-blue-600' },
    green: { bg: 'bg-green-50', border: 'border-green-100', text: 'text-green-600' },
    red: { bg: 'bg-red-50', border: 'border-red-100', text: 'text-red-600' },
    default: { bg: 'bg-white', border: 'border-gray-200', text: 'text-gray-900' },
  };
  const c = colors[variant] || colors.default;
  return (
    <div className={`rounded-lg p-4 ${c.bg} ${c.border}`}>
      <div className="flex items-center justify-between">
        <div>
          <p className="text-xs text-gray-500 uppercase">{title}</p>
          <p className="text-xl font-bold {c.text}">{value}</p>
        </div>
        <div className="p-2 rounded-md bg-white/50">{icon}</div>
      </div>
    </div>
  );
}
