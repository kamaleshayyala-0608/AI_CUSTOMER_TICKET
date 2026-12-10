import { useEffect, useState } from 'react';
import { FileText, MessageCircle, ThumbsUp, ThumbsDown, Users } from 'lucide-react';
import { reportService } from '@/services/slaService';
import { Badge } from '@/components/Badge';
import { Button } from '@/components/Button';

export default function AdminAiUsage() {
  const [metrics, setMetrics] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => { load(); }, []);
  async function load() {
    setLoading(true);
    try {
      setMetrics((await reportService.dashboard()).data);
    } catch { setMetrics(null); } finally { setLoading(false); }
  }

  const a = metrics?.ai_metrics || {
    total_conversations: 0, total_messages: 0, ai_responses: 0,
    human_escalations: 0, customer_confirmed_resolutions: 0, negative_feedback: 0,
  };
  const resolutionRate = a.total_conversations
    ? Math.round((a.customer_confirmed_resolutions / a.total_conversations) * 100)
    : 0;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">AI Usage Overview</h1>
        <p className="text-gray-600">AI assistant usage, resolutions and escalations</p>
      </div>
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <StatCard title="Conversations" value={a.total_conversations} icon={<MessageCircle />} variant="indigo" />
        <StatCard title="AI Responses" value={a.ai_responses} icon={<FileText />} variant="indigo" />
        <StatCard title="Human Escalations" value={a.human_escalations} icon={<Users />} variant="red" />
        <StatCard title="Resolution Rate" value={`${resolutionRate}%`} icon={<ThumbsUp />} variant="green" />
      </div>
      <div className="rounded-lg border border-gray-200 bg-white shadow-sm overflow-hidden">
        <div className="px-4 py-3 border-b border-gray-200 font-semibold text-gray-900">Feedback</div>
        <div className="p-4 space-y-3 text-sm">
          <div className="flex justify-between items-center border-b border-gray-100 pb-2">
            <span className="text-gray-600">Helpful</span>
            <Badge className="bg-green-100 text-green-800">{a.negative_feedback === 0 ? 'n/a' : ''}</Badge>
          </div>
          <div className="flex justify-between items-center border-b border-gray-100 pb-2">
            <span className="text-gray-600">Negative feedback</span>
            <span className="font-mono text-gray-900">{a.negative_feedback}</span>
          </div>
          <div className="flex justify-between items-center">
            <span className="text-gray-600">Customer confirmed resolutions</span>
            <span className="font-mono text-gray-900">{a.customer_confirmed_resolutions}</span>
          </div>
        </div>
      </div>
      <div className="text-xs text-gray-500">
        Metrics are computed from AI conversations, messages and feedback stored in the database.
      </div>
    </div>
  );
}

function StatCard({ title, value, icon, variant = 'default' }: { title: string; value: number | string; icon: React.ReactNode; variant?: string }) {
  const colors: Record<string, { bg: string; border: string; text: string }> = {
    indigo: { bg: 'bg-indigo-50', border: 'border-indigo-100', text: 'text-indigo-600' },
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
