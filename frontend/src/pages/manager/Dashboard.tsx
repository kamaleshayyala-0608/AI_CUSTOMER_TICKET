import { useEffect, useState } from 'react';
import { Ticket as TicketIcon, Users, BarChart3, Bell, AlertCircle } from 'lucide-react';
import { ticketService } from '@/services/ticketService';
import { reportService } from '@/services/slaService';
import { Badge } from '@/components/Badge';

export default function ManagerDashboard() {
  const [metrics, setMetrics] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => { load(); }, []);
  async function load() {
    setLoading(true);
    try { setMetrics((await reportService.dashboard()).data); }
    catch { } finally { setLoading(false); }
  }

  const m = metrics?.ticket_metrics || { total_tickets: 0, open_tickets: 0, pending_tickets: 0, resolved_tickets: 0, escalated_tickets: 0, closed_tickets: 0 };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Manager Dashboard</h1>
        <p className="text-gray-600">Operational overview</p>
      </div>
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <StatCard title="Total Tickets" value={m.total_tickets} icon={<TicketIcon />} />
        <StatCard title="Open" value={m.open_tickets} icon={<TicketIcon />} variant="blue" />
        <StatCard title="Pending" value={m.pending_tickets} icon={<AlertCircle />} variant="amber" />
        <StatCard title="Resolved" value={m.resolved_tickets} icon={<BarChart3 />} variant="green" />
      </div>
      <div className="rounded-lg border border-gray-200 p-6 bg-white shadow-sm">
        <h2 className="font-semibold text-gray-900 mb-4">Agent Performance</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="bg-gray-50">
              <tr>
                <th className="px-4 py-3 font-medium text-gray-600">Agent</th>
                <th className="px-4 py-3 font-medium text-gray-600">Assigned</th>
                <th className="px-4 py-3 font-medium text-gray-600">Resolved</th>
              </tr>
            </thead>
            <tbody>
              {(metrics?.agent_metrics || []).map((a: any) => (
                <tr key={a.agent_id} className="border-b border-gray-100">
                  <td className="px-4 py-3">{a.agent_name}</td>
                  <td className="px-4 py-3">{a.assigned_tickets}</td>
                  <td className="px-4 py-3">{a.resolved_tickets}</td>
                </tr>
              ))}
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
    amber: { bg: 'bg-amber-50', border: 'border-amber-100', text: 'text-amber-600' },
    green: { bg: 'bg-green-50', border: 'border-green-100', text: 'text-green-600' },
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
