import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import api from '@/services/api';
import { authService } from '@/services/authService';
import { Button } from '@/components/Button';
import { AlertCircle } from 'lucide-react';
import { toast } from 'sonner';

export default function RegisterPage() {
  const [data, setData] = useState({ email: '', password: '', full_name: '', role_id: '' });
  const [roles, setRoles] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [rolesLoading, setRolesLoading] = useState(true);
  const navigate = useNavigate();

  useEffect(() => {
    fetchRoles();
  }, []);

  async function fetchRoles() {
    try {
      const res = await api.get('/auth/roles');
      const list = res.data || [];
      setRoles(list);
      const customer = list.find((r: any) => r.name === 'Customer');
      if (customer) setData((d) => ({ ...d, role_id: customer.id }));
    } catch { } finally { setRolesLoading(false); }
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      await authService.register(data);
      toast.success('Customer account created. Please sign in.');
      navigate('/login');
    } catch (err: any) {
      toast.error(err.response?.data?.detail || 'Registration failed');
    } finally { setLoading(false); }
  };

  const customerRole = roles.find((r) => r.name === 'Customer');
  const staffRoles = roles.filter((r) => r.name !== 'Customer');

  return (
    <div className="flex w-full flex-col items-center justify-center p-4">
      <div className="w-full max-w-md space-y-6">
        <div className="flex flex-col items-center">
          <h2 className="text-2xl font-bold text-gray-900">Create account</h2>
          <p className="text-gray-600 mt-1">Join the support portal as a customer</p>
        </div>
        <div className="bg-amber-50 border border-amber-200 rounded-lg p-3 mb-2">
          <div className="flex items-start gap-2">
            <AlertCircle className="w-4 h-4 text-amber-600 mt-0.5" />
            <p className="text-sm text-amber-800">
              Public registration creates a <strong>Customer</strong> account only.
              Support Agent, Manager and Administrator accounts are created by an
              administrator through the Admin &rarr; Users section.
            </p>
          </div>
        </div>
        <form onSubmit={handleSubmit} className="mt-4 space-y-4">
          <div className="space-y-2">
            <label className="text-sm font-medium text-gray-700">Full name</label>
            <input className="w-full rounded-lg border border-gray-300 px-3 py-2 focus:ring-2 focus:ring-primary focus:border-primary outline-none" type="text" value={data.full_name} onChange={(e) => setData({ ...data, full_name: e.target.value })} required />
          </div>
          <div className="space-y-2">
            <label className="text-sm font-medium text-gray-700">Email</label>
            <input className="w-full rounded-lg border border-gray-300 px-3 py-2 focus:ring-2 focus:ring-primary focus:border-primary outline-none" type="email" value={data.email} onChange={(e) => setData({ ...data, email: e.target.value })} required />
          </div>
          <div className="space-y-2">
            <label className="text-sm font-medium text-gray-700">Password</label>
            <input className="w-full rounded-lg border border-gray-300 px-3 py-2 focus:ring-2 focus:ring-primary focus:border-primary outline-none" type="password" value={data.password} onChange={(e) => setData({ ...data, password: e.target.value })} required />
          </div>
          <div className="space-y-2">
            <label className="text-sm font-medium text-gray-700">Role (public registration)</label>
            <select className="w-full rounded-lg border border-gray-300 px-3 py-2 focus:ring-2 focus:ring-primary focus:border-primary outline-none" value={data.role_id || ''} disabled onChange={(e) => setData({ ...data, role_id: e.target.value })}>
              <option value="">Select role</option>
              {roles.map((r) => (
                <option key={r.id} value={r.id} disabled={r.name !== 'Customer'}>
                  {r.name} {r.name !== 'Customer' ? '(admin-controlled)' : ''}
                </option>
              ))}
              <option value={customerRole?.id || ''}>
                {customerRole?.name || 'Customer'}
              </option>
            </select>
            <p className="text-xs text-gray-500">Public registration is limited to Customer. Staff accounts are administrator-created.</p>
          </div>
          <Button type="submit" className="w-full" disabled={loading || !data.password || !data.full_name || !data.email}>
            {loading ? 'Creating...' : 'Create account'}
          </Button>
        </form>
        <div className="text-sm text-gray-600">
          Already have an account? <a href="/login" className="text-primary hover:underline">Sign in</a>
        </div>
      </div>
    </div>
  );
}
