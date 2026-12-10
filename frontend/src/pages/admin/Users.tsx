import { useEffect, useState } from 'react';
import { Users, User as UserIcon, Plus, X } from 'lucide-react';
import { adminService } from '@/services/slaService';
import { Badge } from '@/components/Badge';
import { Button } from '@/components/Button';
import { toast } from 'sonner';

export default function AdminUsers() {
  const [users, setUsers] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [roles, setRoles] = useState<any[]>([]);
  const [rolesLoading, setRolesLoading] = useState(true);
  const [addOpen, setAddOpen] = useState(false);
  const [addData, setAddData] = useState({ email: '', password: '', full_name: '', role_id: '' });
  const [addLoading, setAddLoading] = useState(false);

  useEffect(() => { load(); }, []);

  async function load() {
    setLoading(true);
    try { setUsers((await adminService.listUsers()).data || []); }
    catch { } finally { setLoading(false); }
  }

  async function loadRoles() {
    try { setRoles((await adminService.listRoles()).data || []); }
    catch { } finally { setRolesLoading(false); }
  }

  const handleAddSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setAddLoading(true);
    try {
      await adminService.createUser(addData);
      toast.success('User created');
      setAddOpen(false);
      setAddData({ email: '', password: '', full_name: '', role_id: '' });
      load();
    } catch (err: any) {
      toast.error(err.response?.data?.detail || 'Failed to create user');
    } finally { setAddLoading(false); }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Users</h1>
          <p className="text-gray-600">Manage system users</p>
        </div>
        <Button onClick={() => { loadRoles(); setAddOpen(true); }}>Add User</Button>
      </div>

      {addOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 backdrop-blur-sm p-4">
          <div className="bg-white rounded-lg shadow-lg w-full max-w-md p-6">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-bold text-gray-900">Add User</h2>
              <Button variant="ghost" size="sm" onClick={() => setAddOpen(false)}>
                <X className="w-4 h-4" />
              </Button>
            </div>
            <form onSubmit={handleAddSubmit} className="space-y-4">
              <div className="space-y-2">
                <label className="text-sm font-medium text-gray-700">Full name</label>
                <input className="w-full rounded-lg border border-gray-300 px-3 py-2 focus:ring-2 focus:ring-primary focus:border-primary outline-none" type="text" value={addData.full_name} onChange={(e) => setAddData({ ...addData, full_name: e.target.value })} required />
              </div>
              <div className="space-y-2">
                <label className="text-sm font-medium text-gray-700">Email</label>
                <input className="w-full rounded-lg border border-gray-300 px-3 py-2 focus:ring-2 focus:ring-primary focus:border-primary outline-none" type="email" value={addData.email} onChange={(e) => setAddData({ ...addData, email: e.target.value })} required />
              </div>
              <div className="space-y-2">
                <label className="text-sm font-medium text-gray-700">Password</label>
                <input className="w-full rounded-lg border border-gray-300 px-3 py-2 focus:ring-2 focus:ring-primary focus:border-primary outline-none" type="password" value={addData.password} onChange={(e) => setAddData({ ...addData, password: e.target.value })} required />
              </div>
              <div className="space-y-2">
                <label className="text-sm font-medium text-gray-700">Role</label>
                <select className="w-full rounded-lg border border-gray-300 px-3 py-2 focus:ring-2 focus:ring-primary focus:border-primary outline-none" value={addData.role_id || ''} onChange={(e) => setAddData({ ...addData, role_id: e.target.value })}>
                  <option value="">Select role</option>
                  {roles.map((r) => <option key={r.id} value={r.id}>{r.name}</option>)}
                </select>
                {rolesLoading && <p className="text-xs text-gray-500">Loading roles...</p>}
              </div>
              <div className="flex justify-end gap-2">
                <Button type="button" variant="outline" onClick={() => setAddOpen(false)}>Cancel</Button>
                <Button type="submit" className="w-auto" disabled={addLoading || !addData.email || !addData.password || !addData.full_name || !addData.role_id}>
                  {addLoading ? 'Creating...' : 'Create user'}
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
              <th className="px-4 py-3 font-medium text-gray-600">Name</th>
              <th className="px-4 py-3 font-medium text-gray-600">Email</th>
              <th className="px-4 py-3 font-medium text-gray-600">Role</th>
              <th className="px-4 py-3 font-medium text-gray-600">Status</th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr><td colSpan={4} className="px-4 py-10 text-center text-gray-500">Loading...</td></tr>
            ) : users.length === 0 ? (
              <tr><td colSpan={4} className="px-4 py-10 text-center text-gray-500">No users.</td></tr>
            ) : (
              users.map((u) => (
                <tr key={u.id} className="border-b border-gray-100">
                  <td className="px-4 py-3">{u.full_name || '-'}</td>
                  <td className="px-4 py-3">{u.email}</td>
                  <td className="px-4 py-3"><Badge>{u.role?.name || '-'}</Badge></td>
                  <td className="px-4 py-3">{u.is_active ? <Badge className="bg-green-100 text-green-800">Active</Badge> : <Badge className="bg-gray-100 text-gray-800">Inactive</Badge>}</td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
