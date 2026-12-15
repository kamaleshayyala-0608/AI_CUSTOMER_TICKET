import { createBrowserRouter, RouterProvider } from 'react-router-dom';
import { AuthLayout } from '@/layouts/AuthLayout';
import { MainLayout } from '@/layouts/MainLayout';
import { ProtectedRoute } from '@/components/ProtectedRoute';
import LoginPage from '@/pages/Login';
import RegisterPage from '@/pages/Register';
import CustomerDashboard from '@/pages/customer/Dashboard';
import CustomerChat from '@/pages/customer/Chat';
import CustomerTickets from '@/pages/customer/Tickets';
import CustomerTicketDetail from '@/pages/customer/TicketDetail';
import CustomerProfile from '@/pages/customer/Profile';
import PortalDashboard from '@/pages/customer/PortalDashboard';
import AgentDashboard from '@/pages/agent/Dashboard';
import AgentTickets from '@/pages/agent/Tickets';
import AgentTicketDetail from '@/pages/agent/TicketDetail';
import ManagerDashboard from '@/pages/manager/Dashboard';
import ManagerTickets from '@/pages/manager/Tickets';
import ManagerTicketDetail from '@/pages/manager/TicketDetail';
import ManagerAgents from '@/pages/manager/Agents';
import AdminDashboard from '@/pages/admin/Dashboard';
import AdminUsers from '@/pages/admin/Users';
import AdminRoles from '@/pages/admin/Roles';
import AdminKnowledge from '@/pages/admin/Knowledge';
import AdminTickets from '@/pages/admin/Tickets';
import AdminAiUsage from '@/pages/admin/AiUsage';
import AdminSLA from '@/pages/admin/SLA';
import AdminAuditLogs from '@/pages/admin/AuditLogs';
import UnauthorizedPage from '@/pages/Unauthorized';

import { AuthProvider } from '@/contexts/AuthContext';

const router = createBrowserRouter([
  {
    path: '/',
    element: <MainLayout />,
    children: [
      { path: 'customer/dashboard', element: <ProtectedRoute roles={['Customer']}><PortalDashboard /></ProtectedRoute> },
      { path: 'customer/chat', element: <ProtectedRoute roles={['Customer']}><CustomerChat /></ProtectedRoute> },
      { path: 'customer/tickets', element: <ProtectedRoute roles={['Customer']}><CustomerTickets /></ProtectedRoute> },
      { path: 'customer/tickets/:id', element: <ProtectedRoute roles={['Customer']}><CustomerTicketDetail /></ProtectedRoute> },
      { path: 'customer/profile', element: <ProtectedRoute roles={['Customer']}><CustomerProfile /></ProtectedRoute> },
      { path: 'agent/dashboard', element: <ProtectedRoute roles={['Agent', 'Manager', 'Administrator']}><AgentDashboard /></ProtectedRoute> },
      { path: 'agent/tickets', element: <ProtectedRoute roles={['Agent', 'Manager', 'Administrator']}><AgentTickets /></ProtectedRoute> },
      { path: 'agent/tickets/:id', element: <ProtectedRoute roles={['Agent', 'Manager', 'Administrator']}><AgentTicketDetail /></ProtectedRoute> },
      { path: 'manager/dashboard', element: <ProtectedRoute roles={['Manager', 'Administrator']}><ManagerDashboard /></ProtectedRoute> },
      { path: 'manager/tickets', element: <ProtectedRoute roles={['Manager', 'Administrator']}><ManagerTickets /></ProtectedRoute> },
      { path: 'manager/tickets/:id', element: <ProtectedRoute roles={['Manager', 'Administrator']}><ManagerTicketDetail /></ProtectedRoute> },
      { path: 'manager/agents', element: <ProtectedRoute roles={['Manager', 'Administrator']}><ManagerAgents /></ProtectedRoute> },
      { path: 'manager/sla', element: <ProtectedRoute roles={['Administrator', 'Manager']}><AdminSLA /></ProtectedRoute> },
      { path: 'admin/dashboard', element: <ProtectedRoute roles={['Administrator']}><AdminDashboard /></ProtectedRoute> },
      { path: 'admin/users', element: <ProtectedRoute roles={['Administrator']}><AdminUsers /></ProtectedRoute> },
      { path: 'admin/roles', element: <ProtectedRoute roles={['Administrator']}><AdminRoles /></ProtectedRoute> },
      { path: 'admin/knowledge', element: <ProtectedRoute roles={['Administrator', 'Manager']}><AdminKnowledge /></ProtectedRoute> },
      { path: 'admin/tickets', element: <ProtectedRoute roles={['Administrator', 'Manager']}><AdminTickets /></ProtectedRoute> },
      { path: 'admin/ai-usage', element: <ProtectedRoute roles={['Administrator', 'Manager']}><AdminAiUsage /></ProtectedRoute> },
      { path: 'admin/sla', element: <ProtectedRoute roles={['Administrator', 'Manager']}><AdminSLA /></ProtectedRoute> },
      { path: 'admin/audit-logs', element: <ProtectedRoute roles={['Administrator']}><AdminAuditLogs /></ProtectedRoute> },
    ],
  },
  {
    path: '/login',
    element: <AuthLayout><LoginPage /></AuthLayout>,
  },
  {
    path: '/register',
    element: <AuthLayout><RegisterPage /></AuthLayout>,
  },
  {
    path: '/unauthorized',
    element: <UnauthorizedPage />,
  },
]);

export default function App() {
  return (
    <AuthProvider>
      <RouterProvider router={router} />
    </AuthProvider>
  );
}
