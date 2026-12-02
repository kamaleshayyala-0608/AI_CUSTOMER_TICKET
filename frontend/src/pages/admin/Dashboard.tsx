import { useEffect, useState } from 'react';
import { Ticket as TicketIcon, Users, Shield, FileText, Bell, ShieldAlert } from 'lucide-react';
import { reportService } from '@/services/slaService';
import { Badge } from '@/components/Badge';

export default function AdminDashboard() {
  const [metrics, setMetrics] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  useEffect(() => { load(); }, []);
  async function load() {
    setLoading(true);
    try { setMetrics((await reportService.dashboard()).data); }
    catch { } finally { setLoading(false); }
  }
  const m = metrics?.ticket_metrics || { total_tickets: 0, open_tickets: 0, pending_tickets: 0, resolved_tickets: 0, escalated_tickets: 0, closed_tickets: 0 };
  const s = metrics?.sla_metrics || { total_sla_records: 0, on_track: 0, at_risk: 0, breached: 0, completed: 0 };
  const a = metrics?.ai_metrics || { total_conversations: 0, human_escalations: 0, customer_confirmed_resolutions: 0, negative_feedback: 0 };
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Admin Dashboard</h1>
        <p className="text-gray-600">System configuration &amp; oversight</p>
      </div>
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <StatCard title="Total Tickets" value={m.total_tickets} icon={<TicketIcon />} />
        <StatCard title="SLA Breached" value={s.breached} icon={<ShieldAlert />} variant="red" />
        <StatCard title="AI Escalations" value={a.human_escalations} icon={<FileText />} variant="indigo" />
        <StatCard title="Users" value={metrics?.agent_metrics?.length || 0} icon={<Users />} />
      </div>
    </div>
  );
}
function StatCard({ title, value, icon, variant = 'default' }: { title: string; value: number; icon: React.ReactNode; variant?: string }) {
  const colors: Record<string, { bg: string; border: string; text: string }> = {
    red: { bg: 'bg-red-50', border: 'border-red-100', text: 'text-red-600' },
    indigo: { bg: 'bg-indigo-50', border: 'border-indigo-100', text: 'text-indigo-600' },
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
