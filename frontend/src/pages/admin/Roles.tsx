import { useEffect, useState } from 'react';
import { Shield, Plus, X } from 'lucide-react';
import { adminService } from '@/services/slaService';
import { Button } from '@/components/Button';
import { toast } from 'sonner';

export default function AdminRoles() {
  const [roles, setRoles] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [addOpen, setAddOpen] = useState(false);
  const [addData, setAddData] = useState({ name: '', description: '' });
  const [addLoading, setAddLoading] = useState(false);
  useEffect(() => { load(); }, []);
  async function load() {
    setLoading(true);
    try { setRoles((await adminService.listRoles()).data || []); }
    catch { } finally { setLoading(false); }
  }

  const handleAddSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setAddLoading(true);
    try {
      await adminService.createRole(addData);
      toast.success('Role created');
      setAddOpen(false);
      setAddData({ name: '', description: '' });
      load();
    } catch (err: any) {
      toast.error(err.response?.data?.detail || 'Failed to create role');
    } finally { setAddLoading(false); }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Roles</h1>
          <p className="text-gray-600">Manage roles and permissions</p>
        </div>
        <Button onClick={() => setAddOpen(true)}>Add Role</Button>
      </div>

      {addOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 backdrop-blur-sm p-4">
          <div className="bg-white rounded-lg shadow-lg w-full max-w-md p-6">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-bold text-gray-900">Add Role</h2>
              <Button variant="ghost" size="sm" onClick={() => setAddOpen(false)}>
                <X className="w-4 h-4" />
              </Button>
            </div>
            <form onSubmit={handleAddSubmit} className="space-y-4">
              <div className="space-y-2">
                <label className="text-sm font-medium text-gray-700">Role name</label>
                <input className="w-full rounded-lg border border-gray-300 px-3 py-2 focus:ring-2 focus:ring-primary focus:border-primary outline-none" type="text" value={addData.name} onChange={(e) => setAddData({ ...addData, name: e.target.value })} required />
              </div>
              <div className="space-y-2">
                <label className="text-sm font-medium text-gray-700">Description</label>
                <input className="w-full rounded-lg border border-gray-300 px-3 py-2 focus:ring-2 focus:ring-primary focus:border-primary outline-none" type="text" value={addData.description} onChange={(e) => setAddData({ ...addData, description: e.target.value })} />
              </div>
              <div className="flex justify-end gap-2">
                <Button type="button" variant="outline" onClick={() => setAddOpen(false)}>Cancel</Button>
                <Button type="submit" className="w-auto" disabled={addLoading || !addData.name}>
                  {addLoading ? 'Creating...' : 'Create role'}
                </Button>
              </div>
            </form>
          </div>
        </div>
      )}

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
