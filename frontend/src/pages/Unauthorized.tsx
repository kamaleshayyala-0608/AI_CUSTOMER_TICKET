import { Button } from '@/components/Button';

export default function UnauthorizedPage() {
  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-50 p-4">
      <div className="max-w-md w-full rounded-xl border border-gray-200 bg-white p-8 shadow-sm text-center">
        <h2 className="text-xl font-bold text-gray-900 mb-2">Not authorized</h2>
        <p className="text-gray-600 mb-6">You don't have permission to access this page.</p>
        <Button href="/" className="w-full bg-[#2563EB] text-white">
          Back to home
        </Button>
      </div>
    </div>
  );
}
