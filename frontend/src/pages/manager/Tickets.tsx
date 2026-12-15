import { useEffect, useState } from 'react';
import { Ticket as TicketIcon } from 'lucide-react';
import { ticketService } from '@/services/ticketService';
import { Badge } from '@/components/Badge';
import { Button } from '@/components/Button';

const statusColor: Record<string, string> = {
  NEW: 'bg-blue-100 text-blue-800', ASSIGNED: 'bg-indigo-100 text-indigo-800',
  IN_PROGRESS: 'bg-purple-100 text-purple-800', PENDING: 'bg-amber-100 text-amber-800',
  RESOLVED: 'bg-green-100 text-green-800', CLOSED: 'bg-gray-100 text-gray-800',
  REOPENED: 'bg-orange-100 text-orange-800', ESCALATED: 'bg-red-100 text-red-800',
};

export default function ManagerTickets() {
  const [tickets, setTickets] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  useEffect(() => { load(); }, []);
  async function load() {
    setLoading(true);
    try { setTickets((await ticketService.list({ page: 1, page_size: 100 })).data.items || []); }
    catch { } finally { setLoading(false); }
  }
  return (
    <div className="space-y-6">
      <div><h1 className="text-2xl font-bold text-gray-900">All Tickets</h1></div>
      <div className="rounded-lg border border-gray-200 bg-white shadow-sm overflow-hidden">
        <table className="w-full text-sm text-left">
          <thead className="bg-gray-50">
            <tr>
              <th className="px-4 py-3 font-medium text-gray-600">Ticket #</th>
              <th className="px-4 py-3 font-medium text-gray-600">Subject</th>
              <th className="px-4 py-3 font-medium text-gray-600">Status</th>
              <th className="px-4 py-3 font-medium text-gray-600">Priority</th>
              <th className="px-4 py-3 font-medium text-gray-600">Agent</th>
              <th className="px-4 py-3 font-medium text-gray-600">SLA</th>
              <th className="px-4 py-3 font-medium text-gray-600">Action</th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr><td colSpan={7} className="px-4 py-10 text-center text-gray-500">Loading...</td></tr>
            ) : tickets.length === 0 ? (
              <tr><td colSpan={7} className="px-4 py-10 text-center text-gray-500">No tickets.</td></tr>
            ) : (
              tickets.map((t) => (
                <tr key={t.id} className="border-b border-gray-100 hover:bg-gray-50">
                  <td className="px-4 py-3 font-mono">{t.ticket_number}</td>
                  <td className="px-4 py-3">{t.subject}</td>
                  <td className="px-4 py-3"><Badge className={statusColor[t.status?.name || '']}>{t.status?.name}</Badge></td>
                  <td className="px-4 py-3">{t.priority?.name || '-'}</td>
                  <td className="px-4 py-3">{t.assigned_agent_id || 'Unassigned'}</td>
                  <td className="px-4 py-3">{t.sla_status || 'ON_TRACK'}</td>
                  <td className="px-4 py-3"><Button size="sm" href={`/manager/tickets/${t.id}`}>Open</Button></td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
