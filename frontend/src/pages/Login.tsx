import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/contexts/AuthContext';
import { authService } from '@/services/authService';
import { setToken } from '@/services/api';
import { Button } from '@/components/Button';
import { Mail, Lock } from 'lucide-react';
import { toast } from 'sonner';

export default function LoginPage() {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();
  const { login } = useAuth();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      const res = await authService.login(email, password);
      const { access_token } = res.data;
      localStorage.setItem('css_token', access_token);
      const me = await authService.me();
      login(access_token, me.data);
      toast.success('Welcome back!');
      const role = me.data?.role?.name || 'Customer';
      const redirectMap: Record<string, string> = {
        Customer: '/customer/dashboard',
        Agent: '/agent/dashboard',
        Manager: '/manager/dashboard',
        Administrator: '/admin/dashboard',
      };
      navigate(redirectMap[role] || '/customer/dashboard');
    } catch (err: any) {
      toast.error(err.response?.data?.detail || 'Login failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex w-full flex-col items-center justify-center p-4">
      <div className="w-full max-w-md space-y-6">
        <div className="flex flex-col items-center">
          <h2 className="text-2xl font-bold text-gray-900">Sign in</h2>
          <p className="text-gray-600 mt-1">Access your support portal</p>
        </div>
        <form onSubmit={handleSubmit} className="mt-8 space-y-4">
          <div className="space-y-2">
            <label className="text-sm font-medium text-gray-700">Email</label>
            <input
              className="w-full rounded-lg border border-gray-300 px-3 py-2 focus:ring-2 focus:ring-primary focus:border-primary outline-none"
              type="email" value={email} onChange={(e) => setEmail(e.target.value)} required
            />
          </div>
          <div className="space-y-2">
            <label className="text-sm font-medium text-gray-700">Password</label>
            <input
              className="w-full rounded-lg border border-gray-300 px-3 py-2 focus:ring-2 focus:ring-primary focus:border-primary outline-none"
              type="password" value={password} onChange={(e) => setPassword(e.target.value)} required
            />
          </div>
          <Button type="submit" className="w-full" disabled={loading}>
            {loading ? 'Signing in...' : 'Sign in'}
          </Button>
        </form>
        <div className="text-sm text-gray-600">
          Don't have an account? <a href="/register" className="text-primary hover:underline">Register</a>
        </div>
      </div>
    </div>
  );
}
