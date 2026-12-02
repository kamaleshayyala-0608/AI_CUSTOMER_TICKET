import { useEffect, useState } from 'react';
import { Ticket as TicketIcon, Clock, User, AlertCircle, CheckCircle } from 'lucide-react';
import { customerService } from '@/services/customerService';
import { ticketService } from '@/services/ticketService';
import { useAuth } from '@/contexts/AuthContext';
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

export default function CustomerDashboard() {
  const { user } = useAuth();
  const [tickets, setTickets] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadTickets();
  }, []);

  async function loadTickets() {
    setLoading(true);
    try {
      const res = await customerService.me();
      const customerId = res.data.id;
      const list = await ticketService.list({ customer_id: customerId, page: 1, page_size: 50 });
      setTickets(list.data.items || []);
    } catch (e) {
      toast.error('Failed to load tickets');
    } finally {
      setLoading(false);
    }
  }

  const total = tickets.length;
  const open = tickets.filter((t) => !['RESOLVED', 'CLOSED'].includes(t.status?.name || '')).length;
  const resolved = tickets.filter((t) => t.status?.name === 'RESOLVED').length;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Customer Dashboard</h1>
        <p className="text-gray-600">Welcome back, {user?.full_name}</p>
      </div>
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <StatCard title="Total Tickets" value={total} icon={<TicketIcon />} />
        <StatCard title="Open" value={open} icon={<Clock />} variant="blue" />
        <StatCard title="Resolved" value={resolved} icon={<CheckCircle />} variant="green" />
        <StatCard title="Account" value="Active" icon={<User />} variant="gray" />
      </div>
      <div className="rounded-lg border border-gray-200 bg-white shadow-sm">
        <div className="p-4 border-b border-gray-200">
          <h2 className="font-semibold text-gray-900">Recent Tickets</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="bg-gray-50 text-gray-600">
              <tr>
                <th className="px-4 py-3 font-medium">Ticket #</th>
                <th className="px-4 py-3 font-medium">Subject</th>
                <th className="px-4 py-3 font-medium">Status</th>
                <th className="px-4 py-3 font-medium">Updated</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr><td colSpan={4} className="px-4 py-6 text-center text-gray-500">Loading...</td></tr>
              ) : tickets.length === 0 ? (
                <tr><td colSpan={4} className="px-4 py-6 text-center text-gray-500">No tickets yet.</td></tr>
              ) : (
                tickets.map((t) => (
                  <tr key={t.id} className="border-b border-gray-100 hover:bg-gray-50">
                    <td className="px-4 py-3 font-mono text-sm">{t.ticket_number}</td>
                    <td className="px-4 py-3">{t.subject}</td>
                    <td className="px-4 py-3"><Badge className={statusColor[t.status?.name || '']}>{t.status?.name}</Badge></td>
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

function StatCard({ title, value, icon, variant = 'default' }: { title: string; value: any; icon: React.ReactNode; variant?: string }) {
  const bg = variant === 'blue' ? 'bg-blue-50' : variant === 'green' ? 'bg-green-50' : variant === 'gray' ? 'bg-gray-50' : 'bg-white';
  const border = variant === 'blue' ? 'border-blue-100' : variant === 'green' ? 'border-green-100' : variant === 'gray' ? 'border-gray-100' : 'border-gray-200';
  const text = variant === 'blue' ? 'text-blue-600' : variant === 'green' ? 'text-green-600' : variant === 'gray' ? 'text-gray-600' : 'text-gray-900';
  return (
    <div className={`rounded-lg p-4 ${bg} ${border}`}>
      <div className="flex items-center justify-between">
        <div>
          <p className="text-sm text-gray-500">{title}</p>
          <p className="text-xl font-bold {text}">{value}</p>
        </div>
        <div className="p-2 rounded-md bg-white/50">{icon}</div>
      </div>
    </div>
  );
}
