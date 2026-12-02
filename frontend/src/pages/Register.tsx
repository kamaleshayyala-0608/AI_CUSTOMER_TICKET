import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { authService } from '@/services/authService';
import { Button } from '@/components/Button';
import { Mail, Lock, User } from 'lucide-react';
import { toast } from 'sonner';

export default function RegisterPage() {
  const [data, setData] = useState({ email: '', password: '', full_name: '', role_id: '' });
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      await authService.register(data);
      toast.success('Account created. Please sign in.');
      navigate('/login');
    } catch (err: any) {
      toast.error(err.response?.data?.detail || 'Registration failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex w-full flex-col items-center justify-center p-4">
      <div className="w-full max-w-md space-y-6">
        <div className="flex flex-col items-center">
          <h2 className="text-2xl font-bold text-gray-900">Create account</h2>
          <p className="text-gray-600 mt-1">Join the support portal</p>
        </div>
        <form onSubmit={handleSubmit} className="mt-8 space-y-4">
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
            <label className="text-sm font-medium text-gray-700">Role</label>
            <select className="w-full rounded-lg border border-gray-300 px-3 py-2 focus:ring-2 focus:ring-primary focus:border-primary outline-none" value={data.role_id} onChange={(e) => setData({ ...data, role_id: e.target.value })}>
              <option value="">Select role</option>
              <option value="customer">Customer</option>
              <option value="agent">Agent</option>
              <option value="administrator">Administrator</option>
              <option value="manager">Manager</option>
            </select>
          </div>
          <Button type="submit" className="w-full" disabled={loading || !data.role_id}>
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
