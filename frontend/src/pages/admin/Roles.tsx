import { useEffect, useState } from 'react';
import { Shield } from 'lucide-react';
import { adminService } from '@/services/slaService';
import { Button } from '@/components/Button';

export default function AdminRoles() {
  const [roles, setRoles] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  useEffect(() => { load(); }, []);
  async function load() {
    setLoading(true);
    try { setRoles((await adminService.listRoles()).data || []); }
    catch { } finally { setLoading(false); }
  }
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Roles</h1>
          <p className="text-gray-600">Manage roles and permissions</p>
        </div>
        <Button>Add Role</Button>
      </div>
      <div className="rounded-lg border border-gray-200 bg-white shadow-sm overflow-hidden">
        <table className="w-full text-sm text-left">
          <thead className="bg-gray-50">
            <tr>
              <th className="px-4 py-3 font-medium text-gray-600">Role</th>
              <th className="px-4 py-3 font-medium text-gray-600">Description</th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr><td colSpan={2} className="px-4 py-10 text-center text-gray-500">Loading...</td></tr>
            ) : roles.length === 0 ? (
              <tr><td colSpan={2} className="px-4 py-10 text-center text-gray-500">No roles.</td></tr>
            ) : (
              roles.map((r) => (
                <tr key={r.id} className="border-b border-gray-100">
                  <td className="px-4 py-3">{r.name}</td>
                  <td className="px-4 py-3">{r.description || '-'}</td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
