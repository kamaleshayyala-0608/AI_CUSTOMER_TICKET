import { useEffect, useState } from 'react';
import { Ticket as TicketIcon, Clock, AlertCircle } from 'lucide-react';
import { ticketService } from '@/services/ticketService';
import { slaService } from '@/services/slaService';
import { reportService } from '@/services/slaService';
import { Badge } from '@/components/Badge';
import { Button } from '@/components/Button';

const statusColor: Record<string, string> = {
  NEW: 'bg-blue-100 text-blue-800', ASSIGNED: 'bg-indigo-100 text-indigo-800',
  IN_PROGRESS: 'bg-purple-100 text-purple-800', PENDING: 'bg-amber-100 text-amber-800',
  RESOLVED: 'bg-green-100 text-green-800', CLOSED: 'bg-gray-100 text-gray-800',
  REOPENED: 'bg-orange-100 text-orange-800', ESCALATED: 'bg-red-100 text-red-800',
};

export default function AgentDashboard() {
  const [stats, setStats] = useState<any>({ assigned: 0, new: 0, inProgress: 0, resolved: 0, atRisk: 0 });
  const [tickets, setTickets] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    load();
  }, []);

  async function load() {
    setLoading(true);
    try {
      const [tRes, sRes] = await Promise.all([ticketService.list({ page: 1, page_size: 50 }), slaService.atRisk()]);
      const ts = tRes.data.items || [];
      const assigned = ts.filter((t: any) => t.assigned_agent_id).length;
      const newT = ts.filter((t: any) => t.status?.name === 'NEW').length;
      const inProg = ts.filter((t: any) => t.status?.name === 'IN_PROGRESS').length;
      const resolved = ts.filter((t: any) => t.status?.name === 'RESOLVED').length;
      setStats({ assigned, new: newT, inProgress: inProg, resolved, atRisk: (sRes.data || []).length });
      setTickets(ts);
    } catch (e) {
      // ignore
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Agent Dashboard</h1>
        <p className="text-gray-600">Manage your assigned tickets</p>
      </div>
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <StatCard title="Assigned" value={stats.assigned} icon={<TicketIcon />} variant="blue" />
        <StatCard title="New" value={stats.new} icon={<Clock />} variant="indigo" />
        <StatCard title="In Progress" value={stats.inProgress} icon={<TicketIcon />} variant="purple" />
        <StatCard title="SLA At Risk" value={stats.atRisk} icon={<AlertCircle />} variant="red" />
      </div>
      <div className="rounded-lg border border-gray-200 bg-white shadow-sm">
        <div className="p-4 border-b border-gray-200">
          <h2 className="font-semibold text-gray-900">Recent Tickets</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="bg-gray-50">
              <tr>
                <th className="px-4 py-3 font-medium text-gray-600">Ticket #</th>
                <th className="px-4 py-3 font-medium text-gray-600">Subject</th>
                <th className="px-4 py-3 font-medium text-gray-600">Status</th>
                <th className="px-4 py-3 font-medium text-gray-600">Priority</th>
                <th className="px-4 py-3 font-medium text-gray-600">SLA</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr><td colSpan={5} className="px-4 py-10 text-center text-gray-500">Loading...</td></tr>
              ) : tickets.length === 0 ? (
                <tr><td colSpan={5} className="px-4 py-10 text-center text-gray-500">No tickets.</td></tr>
              ) : (
                tickets.map((t) => (
                  <tr key={t.id} className="border-b border-gray-100">
                    <td className="px-4 py-3 font-mono">{t.ticket_number}</td>
                    <td className="px-4 py-3">{t.subject}</td>
                    <td className="px-4 py-3"><Badge className={statusColor[t.status?.name || '']}>{t.status?.name}</Badge></td>
                    <td className="px-4 py-3">{t.priority?.name || '-'}</td>
                    <td className="px-4 py-3"><Badge className={t.sla_status === 'AT_RISK' ? 'bg-red-100 text-red-800' : 'bg-green-100 text-green-800'}>{t.sla_status}</Badge></td>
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
    indigo: { bg: 'bg-indigo-50', border: 'border-indigo-100', text: 'text-indigo-600' },
    purple: { bg: 'bg-purple-50', border: 'border-purple-100', text: 'text-purple-600' },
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
