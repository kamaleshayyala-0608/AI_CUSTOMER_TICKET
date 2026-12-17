import { User as UserIcon, Shield, Ticket, Users, BarChart3, FileText, Bell, LogOut, LayoutDashboard, Ticket as TicketIcon } from 'lucide-react';
import { useAuth } from '@/contexts/AuthContext';
import { Link, useLocation } from 'react-router-dom';
import { useState } from 'react';
import { NotificationBell } from '@/components/NotificationBell';

const navItems: Record<string, { label: string; href: string; icon: any }[]> = {
  Customer: [
    { label: 'Dashboard', href: '/customer/dashboard', icon: LayoutDashboard },
    { label: 'AI Chat', href: '/customer/chat', icon: UserIcon },
    { label: 'Tickets', href: '/customer/tickets', icon: TicketIcon },
    { label: 'Profile', href: '/customer/profile', icon: UserIcon },
  ],
  Agent: [
    { label: 'Dashboard', href: '/agent/dashboard', icon: LayoutDashboard },
    { label: 'Tickets', href: '/agent/tickets', icon: Ticket },
    { label: 'SLA', href: '/manager/sla', icon: Bell },
  ],
  Manager: [
    { label: 'Dashboard', href: '/manager/dashboard', icon: LayoutDashboard },
    { label: 'Tickets', href: '/manager/tickets', icon: Ticket },
    { label: 'Agents', href: '/manager/agents', icon: Users },
    { label: 'SLA', href: '/manager/sla', icon: Bell },
  ],
  Administrator: [
    { label: 'Dashboard', href: '/admin/dashboard', icon: LayoutDashboard },
    { label: 'Users', href: '/admin/users', icon: Users },
    { label: 'Roles', href: '/admin/roles', icon: Shield },
    { label: 'Knowledge', href: '/admin/knowledge', icon: FileText },
    { label: 'SLA', href: '/admin/sla', icon: Bell },
    { label: 'Audit Logs', href: '/admin/audit-logs', icon: FileText },
  ],
};

export function Sidebar() {
  const { user, logout } = useAuth();
  const role = user?.role?.name || 'Customer';
  const items = navItems[role] || navItems.Customer;
  const [collapsed, setCollapsed] = useState(false);

  return (
    <aside className={`fixed inset-y-0 left-0 z-50 w-64 ${collapsed ? 'w-16' : ''} bg-gray-900 text-white transition-all duration-300 border-r border-gray-800`}>
      <div className="flex items-center justify-between h-16 px-4">
        {!collapsed && (
          <span className="font-bold text-xl tracking-tight">CS<span className="text-primary">Support</span></span>
        )}
        <button
          onClick={() => setCollapsed(!collapsed)}
          className="p-2 hover:bg-gray-800 rounded"
          aria-label="Toggle sidebar"
        >
          <span className={collapsed ? 'chevron-right' : 'chevron-left'} data-lucide={collapsed ? 'chevron-right' : 'chevron-left'} />
        </button>
      </div>
      <nav className="mt-4 space-y-1">
        {items.map((item) => {
          const Icon = item.icon;
          return (
            <Link
              key={item.href}
              to={item.href}
              className={`flex items-center gap-3 px-4 py-3 rounded-lg transition ${
                collapsed ? '' : 'text-gray-300 hover:bg-gray-800 hover:text-white'
              } ${collapsed ? 'justify-center' : ''}`}
              title={collapsed ? item.label : undefined}
            >
              <Icon className="w-5 h-5" />
              {!collapsed && <span className="font-medium">{item.label}</span>}
            </Link>
          );
        })}
      </nav>
      <div className="absolute bottom-0 w-full p-4 border-t border-gray-800">
        <button
          onClick={logout}
          className={`w-full flex items-center gap-3 px-4 py-3 rounded-lg text-gray-300 hover:bg-gray-800 hover:text-white transition ${collapsed ? 'justify-center' : ''}`}
          title={collapsed ? 'Logout' : undefined}
        >
          <LogOut className="w-5 h-5" />
          {!collapsed && <span className="font-medium">Logout</span>}
        </button>
      </div>
    </aside>
  );
}

export function Navbar() {
  const { user } = useAuth();
  return (
    <header className="sticky top-0 z-40 bg-white border-b border-gray-200">
      <div className="flex items-center justify-between px-6 py-3">
        <div className="flex items-center gap-3">
          <span className="font-bold text-gray-900">AI-Powered Support</span>
          <span className="text-xs bg-primary/10 text-primary px-2 py-0.5 rounded uppercase font-semibold">
            {user?.role?.name || 'Customer'}
          </span>
        </div>
        <div className="flex items-center gap-3">
          <NotificationBell />
          <span className="hidden sm:block text-sm text-gray-600">{user?.full_name || user?.email}</span>
        </div>
      </div>
    </header>
  );
}
