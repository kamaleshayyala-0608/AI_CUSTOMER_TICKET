import { Outlet } from 'react-router-dom';
import { Sidebar } from '@/components/Layout';
import { Navbar } from '@/components/Layout';
import { Toast } from '@/components/Toast';

export function MainLayout() {
  return (
    <div className="min-h-screen bg-gray-50">
      <Toast />
      <Sidebar />
      <div className="flex-1 ml-64">
        <Navbar />
        <main className="p-6 md:p-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
