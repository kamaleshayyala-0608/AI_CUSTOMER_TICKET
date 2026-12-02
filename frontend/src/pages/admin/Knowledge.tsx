import { useEffect, useState } from 'react';
import { knowledgeService } from '@/services/knowledgeService';
import { Badge } from '@/components/Badge';
import { Button } from '@/components/Button';

const statusColor: Record<string, string> = {
  DRAFT: 'bg-gray-100 text-gray-800',
  PENDING_APPROVAL: 'bg-amber-100 text-amber-800',
  APPROVED: 'bg-green-100 text-green-800',
  REJECTED: 'bg-red-100 text-red-800',
  ARCHIVED: 'bg-gray-100 text-gray-500',
};

export default function AdminKnowledge() {
  const [docs, setDocs] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  useEffect(() => { load(); }, []);
  async function load() {
    setLoading(true);
    try { setDocs((await knowledgeService.list({ page: 1, page_size: 100 })).data || []); }
    catch { } finally { setLoading(false); }
  }
  async function approve(id: string) {
    try { await knowledgeService.approve(id); load(); }
    catch { }
  }
  async function reject(id: string) {
    try { await knowledgeService.reject(id); load(); }
    catch { }
  }
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Knowledge Base</h1>
          <p className="text-gray-600">Manage support articles</p>
        </div>
        <Button>Upload Document</Button>
      </div>
      <div className="rounded-lg border border-gray-200 bg-white shadow-sm overflow-hidden">
        <table className="w-full text-sm text-left">
          <thead className="bg-gray-50">
            <tr>
              <th className="px-4 py-3 font-medium text-gray-600">Title</th>
              <th className="px-4 py-3 font-medium text-gray-600">Category</th>
              <th className="px-4 py-3 font-medium text-gray-600">Type</th>
              <th className="px-4 py-3 font-medium text-gray-600">Status</th>
              <th className="px-4 py-3 font-medium text-gray-600">Action</th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr><td colSpan={5} className="px-4 py-10 text-center text-gray-500">Loading...</td></tr>
            ) : docs.length === 0 ? (
              <tr><td colSpan={5} className="px-4 py-10 text-center text-gray-500">No documents.</td></tr>
            ) : (
              docs.map((d) => (
                <tr key={d.id} className="border-b border-gray-100">
                  <td className="px-4 py-3">{d.title}</td>
                  <td className="px-4 py-3">{d.category || '-'}</td>
                  <td className="px-4 py-3">{d.document_type || '-'}</td>
                  <td className="px-4 py-3"><Badge className={statusColor[d.status] || 'bg-gray-100 text-gray-800'}>{d.status}</Badge></td>
                  <td className="px-4 py-3">
                    {d.status === 'PENDING_APPROVAL' && (
                      <div className="flex gap-1">
                        <Button size="sm" onClick={() => approve(d.id)}>Approve</Button>
                        <Button size="sm" variant="outline" onClick={() => reject(d.id)}>Reject</Button>
                      </div>
                    )}
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
