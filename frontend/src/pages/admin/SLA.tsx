import { useEffect, useState } from 'react';
import { slaService } from '@/services/slaService';
import { Badge } from '@/components/Badge';
import { Button } from '@/components/Button';

export default function AdminSLA() {
  const [rules, setRules] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  useEffect(() => { load(); }, []);
  async function load() {
    setLoading(true);
    try { setRules((await slaService.listRules()).data || []); }
    catch { } finally { setLoading(false); }
  }
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">SLA Rules</h1>
          <p className="text-gray-600">Configure response &amp; resolution targets</p>
        </div>
        <Button>Add Rule</Button>
      </div>
      <div className="rounded-lg border border-gray-200 bg-white shadow-sm overflow-hidden">
        <table className="w-full text-sm text-left">
          <thead className="bg-gray-50">
            <tr>
              <th className="px-4 py-3 font-medium text-gray-600">Priority</th>
              <th className="px-4 py-3 font-medium text-gray-600">Response Target (min)</th>
              <th className="px-4 py-3 font-medium text-gray-600">Resolution Target (min)</th>
              <th className="px-4 py-3 font-medium text-gray-600">Escalation (min)</th>
              <th className="px-4 py-3 font-medium text-gray-600">Active</th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr><td colSpan={5} className="px-4 py-10 text-center text-gray-500">Loading...</td></tr>
            ) : rules.length === 0 ? (
              <tr><td colSpan={5} className="px-4 py-10 text-center text-gray-500">No rules.</td></tr>
            ) : (
              rules.map((r) => (
                <tr key={r.id} className="border-b border-gray-100">
                  <td className="px-4 py-3">{r.priority_name || r.priority_id}</td>
                  <td className="px-4 py-3">{r.response_target_minutes}</td>
                  <td className="px-4 py-3">{r.resolution_target_minutes}</td>
                  <td className="px-4 py-3">{r.escalation_threshold_minutes || '-'}</td>
                  <td className="px-4 py-3">{r.is_active ? <Badge className="bg-green-100 text-green-800">Yes</Badge> : <Badge className="bg-gray-100 text-gray-800">No</Badge>}</td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
