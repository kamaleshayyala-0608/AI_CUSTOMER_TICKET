import { useEffect, useState } from 'react';
import { useAuth } from '@/contexts/AuthContext';
import { customerService } from '@/services/customerService';
import { User as UserIcon, Mail, Phone, Ticket as TicketIcon } from 'lucide-react';
import { Button } from '@/components/Button';
import { toast } from 'sonner';

export default function CustomerProfile() {
  const { user } = useAuth();
  const [customer, setCustomer] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [data, setData] = useState({ name: '', phone: '' });

  useEffect(() => {
    loadProfile();
  }, []);

  async function loadProfile() {
    setLoading(true);
    try {
      const res = await customerService.me();
      setCustomer(res.data);
      setData({ name: res.data.name || '', phone: res.data.phone || '' });
    } catch (e) {
      toast.error('Failed to load profile');
    } finally {
      setLoading(false);
    }
  }

  async function updateProfile() {
    try {
      await customerService.update(customer.id, data);
      toast.success('Profile updated');
    } catch (e) {
      toast.error('Update failed');
    }
  }

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      <h1 className="text-2xl font-bold text-gray-900">My Profile</h1>
      {loading ? (
        <div className="p-4 text-center"><UserIcon className="w-8 h-8 animate-spin" /></div>
      ) : (
        <div className="rounded-lg border border-gray-200 p-6 bg-white">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div>
              <p className="text-xs text-gray-500 uppercase">Name</p>
              <input className="w-full rounded-lg border border-gray-300 px-3 py-2 focus:ring-2 focus:ring-primary outline-none" value={data.name} onChange={(e) => setData({ ...data, name: e.target.value })} />
            </div>
            <div>
              <p className="text-xs text-gray-500 uppercase">Email</p>
              <input className="w-full rounded-lg border border-gray-300 px-3 py-2 focus:ring-2 focus:ring-primary outline-none" value={customer.email} disabled />
            </div>
            <div>
              <p className="text-xs text-gray-500 uppercase">Phone</p>
              <input className="w-full rounded-lg border border-gray-300 px-3 py-2 focus:ring-2 focus:ring-primary outline-none" value={data.phone} onChange={(e) => setData({ ...data, phone: e.target.value })} />
            </div>
            <div>
              <p className="text-xs text-gray-500 uppercase">Account Status</p>
              <span className="text-sm font-medium">{customer.account_status}</span>
            </div>
          </div>
          <div className="mt-6 flex gap-2">
            <Button onClick={updateProfile}>Save changes</Button>
          </div>
        </div>
      )}
    </div>
  );
}
