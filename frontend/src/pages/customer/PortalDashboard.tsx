import { useState, useEffect, useCallback } from 'react';
import { Plus, Search, Ticket as TicketIcon, Clock, CheckCircle, MessageCircle, BookOpen, Phone, User, Filter, ChevronRight } from 'lucide-react';
import { useAuth } from '@/contexts/AuthContext';
import { useNavigate } from 'react-router-dom';
import { ticketService } from '@/services/ticketService';
import { Badge } from '@/components/Badge';
import { Button } from '@/components/Button';
import { toast } from 'sonner';

const NAVY = '#0B1221';
const BLUE = '#2563EB';
const BG = '#F8FAFC';
const CARD_BORDER = '#E2E8F0';

type TicketStatus = 'All' | 'Open' | 'In Progress' | 'Resolved';

interface Ticket {
  id: string;
  ticket_number: string;
  subject: string;
  category?: { name: string } | string;
  priority?: { name: string } | string;
  status?: { name: string } | string;
  updated_at?: string;
  created_at?: string;
}

export default function PortalDashboard() {
  const { user } = useAuth();
  const navigate = useNavigate();
const [tickets, setTickets] = useState<Ticket[]>([]);
const [filteredTickets, setFilteredTickets] = useState<Ticket[]>([]);
const [statusFilter, setStatusFilter] = useState<TicketStatus>('All');
const [searchQuery, setSearchQuery] = useState('');
const [loading, setLoading] = useState(true);
const [lookups, setLookups] = useState<{ categories: any[]; priorities: any[]; statuses: any[] }>({ categories: [], priorities: [], statuses: [] });
const [createModalOpen, setCreateModalOpen] = useState(false);
const [newTicket, setNewTicket] = useState({ subject: '', category_id: '', priority_id: '', description: '' });

const STATUS_LABEL_TO_NAME: Record<TicketStatus, string> = {
  All: '',
  Open: 'NEW',
  'In Progress': 'IN_PROGRESS',
  Resolved: 'RESOLVED',
};

useEffect(() => {
  loadTickets();
}, []);

useEffect(() => {
  let mounted = true;
  ticketService.lookups().then((res) => {
    if (mounted) setLookups(res.data);
  }).catch(() => toast.error('Failed to load ticket options'));
  return () => { mounted = false; };
}, []);

  const loadTickets = useCallback(async () => {
    setLoading(true);
    try {
      const res = await ticketService.list({ page: 1, page_size: 50 });
      const data = res.data?.items || res.data || [];
      setTickets(data);
      applyFilters(data);
    } catch (e) {
      toast.error('Failed to load tickets');
    } finally {
      setLoading(false);
    }
  }, []);

  const applyFilters = useCallback((data: Ticket[]) => {
    let result = data;
    if (statusFilter !== 'All') {
      const target = STATUS_LABEL_TO_NAME[statusFilter];
      result = result.filter((t) => {
        const statusName = typeof t.status === 'string' ? t.status : t.status?.name;
        return statusName?.toUpperCase() === target?.toUpperCase();
      });
    }
    if (searchQuery.trim()) {
      const q = searchQuery.toLowerCase();
      result = result.filter((t) =>
        t.ticket_number?.toLowerCase().includes(q) ||
        t.subject?.toLowerCase().includes(q) ||
        (typeof t.category === 'string' ? t.category : t.category?.name)?.toLowerCase().includes(q)
      );
    }
    setFilteredTickets(result);
  }, [statusFilter, searchQuery]);

  useEffect(() => {
    applyFilters(tickets);
  }, [tickets, statusFilter, searchQuery, applyFilters]);

  const stats = {
    open: tickets.filter((t) => {
      const s = typeof t.status === 'string' ? t.status : t.status?.name;
      return !['RESOLVED', 'CLOSED'].includes((s || '').toUpperCase());
    }).length,
    inProgress: tickets.filter((t) => {
      const s = typeof t.status === 'string' ? t.status : t.status?.name;
      return s?.toUpperCase() === 'IN_PROGRESS';
    }).length,
    resolved: tickets.filter((t) => {
      const s = typeof t.status === 'string' ? t.status : t.status?.name;
      return s?.toUpperCase() === 'RESOLVED';
    }).length,
    total: tickets.length,
  };

  const handleCreateTicket = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await ticketService.create({ subject: newTicket.subject, description: newTicket.description, category_id: newTicket.category_id, priority_id: newTicket.priority_id });
      setCreateModalOpen(false);
      setNewTicket({ subject: '', category_id: '', priority_id: '', description: '' });
      toast.success('Ticket created successfully');
      loadTickets();
    } catch (e) {
      toast.error('Failed to create ticket');
    }
  };

  const statusColor = (status: string) => {
    switch (status.toUpperCase()) {
      case 'OPEN': return 'bg-blue-100 text-blue-800 border-blue-100';
      case 'IN_PROGRESS': return 'bg-purple-100 text-purple-800 border-purple-100';
      case 'RESOLVED': return 'bg-green-100 text-green-800 border-green-100';
      case 'CLOSED': return 'bg-gray-100 text-gray-800 border-gray-100';
      default: return 'bg-gray-100 text-gray-600 border-gray-100';
    }
  };

  const priorityColor = (priority: string) => {
    switch (priority.toUpperCase()) {
      case 'CRITICAL': return 'bg-red-100 text-red-800 border-red-100';
      case 'HIGH': return 'bg-orange-100 text-orange-800 border-orange-100';
      case 'MEDIUM': return 'bg-amber-100 text-amber-800 border-amber-100';
      case 'LOW': return 'bg-green-100 text-green-800 border-green-100';
      default: return 'bg-gray-100 text-gray-600 border-gray-100';
    }
  };

  const formatDate = (dateStr?: string) => {
    if (!dateStr) return '-';
    return new Date(dateStr).toLocaleDateString(undefined, { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' });
  };

  const categoryName = (t: Ticket) => typeof t.category === 'string' ? t.category : t.category?.name || 'General';
  const priorityName = (t: Ticket) => typeof t.priority === 'string' ? t.priority : t.priority?.name || 'Medium';
  const statusName = (t: Ticket) => typeof t.status === 'string' ? t.status : t.status?.name || 'Open';

  return (
    <div className={`min-h-screen bg-${BG.replace('#', '')} text-gray-900`}>
      <div className="px-6 md:px-8 py-6 space-y-6">

        {/* Hero Banner */}
        <section className="rounded-xl border border-gray-200 bg-white shadow-sm p-6 md:p-8">
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
            <div className="space-y-2">
              <h1 className="text-2xl font-bold text-gray-900">How can we help you today?</h1>
              <p className="text-gray-500 text-sm">Welcome back, {user?.full_name || 'Customer'}. Manage your support tickets and get help quickly.</p>
            </div>
            <div className="flex flex-col sm:flex-row gap-3 w-full sm:w-auto">
              <div className="relative flex-1 sm:w-80">
                <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
                <input
                  type="text"
                  placeholder="Search tickets..."
                  className="w-full pl-9 pr-4 py-2.5 rounded-lg border border-gray-200 bg-gray-50 text-sm focus:border-primary focus:ring-1 focus:ring-primary outline-none transition-colors"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                />
              </div>
              <Button onClick={() => setCreateModalOpen(true)} className="bg-[#2563EB] text-white hover:bg-blue-600 shadow-sm">
                <Plus className="w-4 h-4 mr-2" /> + Raise a New Ticket
              </Button>
              <Button variant="outline" className="text-gray-700 hover:bg-gray-50 shadow-sm" onClick={() => navigate('/customer/chat')}>
                <MessageCircle className="w-4 h-4 mr-2" /> Ask AI Assistant
              </Button>
            </div>
          </div>
        </section>

        {/* Ticket Summary Cards */}
        <section className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <StatCard
            title="Open Tickets"
            value={stats.open}
            icon={<TicketIcon className="w-5 h-5" />}
            labelColor="text-blue-600"
            bgClass="bg-blue-50"
            borderClass="border-blue-100"
          />
          <StatCard
            title="In Progress"
            value={stats.inProgress}
            icon={<Clock className="w-5 h-5" />}
            labelColor="text-purple-600"
            bgClass="bg-purple-50"
            borderClass="border-purple-100"
          />
          <StatCard
            title="Resolved"
            value={stats.resolved}
            icon={<CheckCircle className="w-5 h-5" />}
            labelColor="text-green-600"
            bgClass="bg-green-50"
            borderClass="border-green-100"
          />
          <StatCard
            title="Total Tickets"
            value={stats.total}
            icon={<User className="w-5 h-5" />}
            labelColor="text-gray-600"
            bgClass="bg-gray-50"
            borderClass="border-gray-100"
            onClick={() => setStatusFilter('All')}
          />
        </section>

        {/* Recent Support Tickets Table */}
        <section className="rounded-xl border border-gray-200 bg-white shadow-sm overflow-hidden">
          <div className="px-6 py-4 border-b border-gray-100 flex flex-col md:flex-row md:items-center justify-between gap-3">
            <h2 className="font-semibold text-gray-900">Recent Support Tickets</h2>
            <div className="flex gap-2">
              {['All', 'Open', 'In Progress', 'Resolved'].map((status) => (
                <button
                  key={status}
                  onClick={() => setStatusFilter(status as TicketStatus)}
                  className={`px-3 py-1.5 rounded-md text-sm font-medium transition-colors border ${
                    statusFilter === status
                      ? 'bg-[#2563EB] text-white border-blue-600'
                      : 'bg-white text-gray-600 border-gray-200 hover:bg-gray-50'
                  }`}
                >
                  {status}
                </button>
              ))}
            </div>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-gray-50 text-gray-600">
                <tr>
                  <th className="px-6 py-4 font-medium text-left">Ticket ID</th>
                  <th className="px-6 py-4 font-medium text-left">Subject</th>
                  <th className="px-6 py-4 font-medium text-left">Category</th>
                  <th className="px-6 py-4 font-medium text-left">Priority</th>
                  <th className="px-6 py-4 font-medium text-left">Status</th>
                  <th className="px-6 py-4 font-medium text-left">Last Updated</th>
                  <th className="px-6 py-4 font-medium text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {loading ? (
                  <tr>
                    <td colSpan={7} className="px-6 py-12 text-center text-gray-500">Loading tickets...</td>
                  </tr>
                ) : filteredTickets.length === 0 ? (
                  <tr>
                    <td colSpan={7} className="px-6 py-12 text-center text-gray-500">No tickets found.</td>
                  </tr>
                ) : (
                  filteredTickets.map((t) => (
                    <tr key={t.id} className="hover:bg-gray-50 transition-colors group">
                      <td className="px-6 py-4 font-mono text-sm text-gray-900">{t.ticket_number}</td>
                      <td className="px-6 py-4 text-gray-900 font-medium truncate max-w-xs">{t.subject}</td>
                      <td className="px-6 py-4 text-gray-600">{categoryName(t)}</td>
                      <td className="px-6 py-4">
                        <Badge className={`px-2.5 py-1 ${priorityColor(priorityName(t))}`}>{priorityName(t)}</Badge>
                      </td>
                      <td className="px-6 py-4">
                        <Badge className={`px-2.5 py-1 ${statusColor(statusName(t))}`}>{statusName(t)}</Badge>
                      </td>
                      <td className="px-6 py-4 text-gray-500">{formatDate(t.updated_at || t.created_at)}</td>
                      <td className="px-6 py-4 text-right">
                        <Button size="sm" variant="outline" className="text-xs h-8 px-3 text-gray-600 hover:text-primary border-gray-200 hover:border-primary">
                          View <ChevronRight className="w-3 h-3 ml-1" />
                        </Button>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </section>

        {/* Quick Self-Service Cards */}
        <section className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <QuickCard
            title="AI Support Chat"
            description="Get instant help from our AI assistant for common issues and troubleshooting."
            icon={<MessageCircle className="w-5 h-5 text-blue-600" />}
            bgClass="bg-blue-50"
            onClick={() => {
              // Routes to AI Chat view
            }}
          />
          <QuickCard
            title="Knowledge Base"
            description="Browse frequently asked questions and helpful articles to resolve issues on your own."
            icon={<BookOpen className="w-5 h-5 text-purple-600" />}
            bgClass="bg-purple-50"
            onClick={() => {
              // Routes to Knowledge Base view
            }}
          />
          <QuickCard
            title="Contact Support"
            description="Reach out to our support team directly for personalized assistance with your account."
            icon={<Phone className="w-5 h-5 text-green-600" />}
            bgClass="bg-green-50"
            onClick={() => {
              // Routes to Contact Support view
            }}
          />
        </section>

      </div>

      {/* Create Ticket Modal */}
      <div className={`fixed inset-0 z-50 ${createModalOpen ? 'flex' : 'hidden'} items-center justify-center`}>
        <div className="fixed inset-0 bg-black/40 backdrop-blur-sm" onClick={() => setCreateModalOpen(false)} />
        <div className="relative w-full max-w-md mx-4 rounded-xl border border-gray-200 bg-white shadow-2xl p-6">
          <div className="flex items-center justify-between mb-6">
            <h3 className="text-lg font-bold text-gray-900">Create New Ticket</h3>
            <button
              onClick={() => setCreateModalOpen(false)}
              className="rounded-lg p-1.5 text-gray-400 hover:bg-gray-100 hover:text-gray-600 transition-colors"
            >
              <span className="sr-only">Close</span>
              <ChevronRight className="w-5 h-5 rotate-90" />
            </button>
          </div>
          <form onSubmit={handleCreateTicket} className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Subject</label>
              <input
                type="text"
                required
                className="w-full px-3 py-2 rounded-lg border border-gray-200 bg-gray-50 text-sm focus:border-[#2563EB] focus:ring-1 focus:ring-[#2563EB] outline-none"
                value={newTicket.subject}
                onChange={(e) => setNewTicket({ ...newTicket, subject: e.target.value })}
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Category</label>
              <select
                className="w-full px-3 py-2 rounded-lg border border-gray-200 bg-gray-50 text-sm focus:border-[#2563EB] focus:ring-1 focus:ring-[#2563EB] outline-none"
                value={newTicket.category_id}
                onChange={(e) => setNewTicket({ ...newTicket, category_id: e.target.value })}
              >
                <option value="">Select category</option>
                {lookups.categories.map((c) => (
                  <option key={c.id} value={c.id}>{c.name}</option>
                ))}
              </select>
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Priority</label>
                <select
                  className="w-full px-3 py-2 rounded-lg border border-gray-200 bg-gray-50 text-sm focus:border-[#2563EB] focus:ring-1 focus:ring-[#2563EB] outline-none"
                  value={newTicket.priority_id}
                  onChange={(e) => setNewTicket({ ...newTicket, priority_id: e.target.value })}
                >
                  <option value="">Select priority</option>
                  {lookups.priorities.map((p) => (
                    <option key={p.id} value={p.id}>{p.name}</option>
                  ))}
                </select>
              </div>
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Description</label>
              <textarea
                rows={3}
                className="w-full px-3 py-2 rounded-lg border border-gray-200 bg-gray-50 text-sm focus:border-[#2563EB] focus:ring-1 focus:ring-[#2563EB] outline-none"
                value={newTicket.description}
                onChange={(e) => setNewTicket({ ...newTicket, description: e.target.value })}
              />
            </div>
            <div className="flex justify-end gap-3 pt-4">
              <Button type="button" variant="outline" onClick={() => setCreateModalOpen(false)} className="text-gray-600 hover:bg-gray-50">
                Cancel
              </Button>
              <Button type="submit" className="bg-[#2563EB] text-white hover:bg-blue-600 shadow-sm">
                Create Ticket
              </Button>
            </div>
          </form>
        </div>
      </div>
    </div>
  );
}

function StatCard({
  title,
  value,
  icon,
  labelColor,
  bgClass,
  borderClass,
  onClick,
}: {
  title: string;
  value: number | string;
  icon: React.ReactNode;
  labelColor: string;
  bgClass: string;
  borderClass: string;
  onClick?: () => void;
}) {
  return (
    <div
      className={`rounded-xl p-5 ${bgClass} border ${borderClass} cursor-pointer hover:shadow-md transition-shadow ${onClick ? '' : ''}`}
      onClick={onClick}
      role="button"
      tabIndex={0}
    >
      <div className="flex items-center justify-between">
        <div>
          <p className={`text-sm ${labelColor} font-medium`}>{title}</p>
          <p className="text-2xl font-bold text-gray-900 mt-1">{value}</p>
        </div>
        <div className="p-2.5 rounded-lg bg-white shadow-sm">{icon}</div>
      </div>
    </div>
  );
}

function QuickCard({
  title,
  description,
  icon,
  bgClass,
  onClick,
}: {
  title: string;
  description: string;
  icon: React.ReactNode;
  bgClass: string;
  onClick: () => void;
}) {
  return (
    <div
      className={`rounded-xl p-6 ${bgClass} border border-gray-200 bg-white hover:shadow-md transition-shadow cursor-pointer`}
      onClick={onClick}
      role="button"
      tabIndex={0}
    >
      <div className="w-10 h-10 rounded-lg bg-blue-50 flex items-center justify-center mb-4">
        {icon}
      </div>
      <h3 className="font-semibold text-gray-900 mb-1">{title}</h3>
      <p className="text-sm text-gray-500 leading-relaxed">{description}</p>
    </div>
  );
}
