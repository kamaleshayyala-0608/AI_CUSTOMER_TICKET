import { useEffect, useState } from 'react';
import { adminService } from '@/services/slaService';
import { Badge } from '@/components/Badge';

export default function AdminAuditLogs() {
  const [logs, setLogs] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  useEffect(() => { load(); }, []);
  async function load() {
    setLoading(true);
    try { setLogs((await adminService.auditLogs({})).data || []); }
    catch { } finally { setLoading(false); }
  }
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Audit Logs</h1>
        <p className="text-gray-600">System audit trail</p>
      </div>
      <div className="rounded-lg border border-gray-200 bg-white shadow-sm overflow-hidden">
        <table className="w-full text-sm text-left">
          <thead className="bg-gray-50">
            <tr>
              <th className="px-4 py-3 font-medium text-gray-600">Timestamp</th>
              <th className="px-4 py-3 font-medium text-gray-600">Action</th>
              <th className="px-4 py-3 font-medium text-gray-600">Entity</th>
              <th className="px-4 py-3 font-medium text-gray-600">Entity ID</th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr><td colSpan={4} className="px-4 py-10 text-center text-gray-500">Loading...</td></tr>
            ) : logs.length === 0 ? (
              <tr><td colSpan={4} className="px-4 py-10 text-center text-gray-500">No logs.</td></tr>
            ) : (
              logs.map((l) => (
                <tr key={l.id} className="border-b border-gray-100">
                  <td className="px-4 py-3">{new Date(l.timestamp).toLocaleString()}</td>
                  <td className="px-4 py-3">{l.action}</td>
                  <td className="px-4 py-3">{l.entity_type}</td>
                  <td className="px-4 py-3">{l.entity_id || '-'}</td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
