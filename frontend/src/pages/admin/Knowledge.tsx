import { useEffect, useRef, useState } from 'react';
import { Upload, FileText, Download, Trash2, RefreshCw, Edit3 } from 'lucide-react';
import { knowledgeService } from '@/services/knowledgeService';
import { Badge } from '@/components/Badge';
import { Button } from '@/components/Button';
import { toast } from 'sonner';
import { useAuth } from '@/contexts/AuthContext';

const processingColor: Record<string, string> = {
  UPLOADED: 'bg-gray-100 text-gray-800',
  PROCESSING: 'bg-blue-100 text-blue-800 animate-pulse',
  PROCESSED: 'bg-green-100 text-green-800',
  FAILED: 'bg-red-100 text-red-800',
};

const statusColor: Record<string, string> = {
  DRAFT: 'bg-gray-100 text-gray-800',
  PENDING_APPROVAL: 'bg-amber-100 text-amber-800',
  APPROVED: 'bg-green-100 text-green-800',
  REJECTED: 'bg-red-100 text-red-800',
  ARCHIVED: 'bg-gray-100 text-gray-500',
};

export default function AdminKnowledge() {
  const { user } = useAuth();
  const isAdmin = user?.role?.name === 'Administrator';
  const [docs, setDocs] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [openUpload, setOpenUpload] = useState(false);
  const [form, setForm] = useState({
    title: '', product_name: '', product_id: '', category: '', description: '',
  });
  const [file, setFile] = useState<File | null>(null);
  const [replaceDocId, setReplaceDocId] = useState<string | null>(null);
  const [replaceFile, setReplaceFile] = useState<File | null>(null);
  const replaceInputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (replaceDocId && replaceFile) {
      replaceDoc(replaceDocId, replaceFile);
    }
  }, [replaceDocId, replaceFile]);

  useEffect(() => { load(); }, []);
  async function load() {
    setLoading(true);
    try {
      setDocs((await knowledgeService.list({ page: 1, page_size: 200 })).data || []);
    } catch { toast.error('Failed to load documents'); } finally { setLoading(false); }
  }

  async function handleUpload(e: React.FormEvent) {
    e.preventDefault();
    if (!file) { toast.error('Please select a file'); return; }
    setUploading(true);
    const formData = new FormData();
    formData.append('file', file);
    formData.append('title', form.title);
    if (form.product_name) formData.append('product_name', form.product_name);
    if (form.product_id) formData.append('product_id', form.product_id);
    if (form.category) formData.append('category', form.category);
    if (form.description) formData.append('description', form.description);
    try {
      await knowledgeService.upload(formData);
      setOpenUpload(false);
      setForm({ title: '', product_name: '', product_id: '', category: '', description: '' });
      setFile(null);
      toast.success('Document uploaded and processing started');
      load();
    } catch (err: any) {
      toast.error(err.response?.data?.detail || 'Upload failed');
    } finally { setUploading(false); }
  }

  async function replaceDoc(id: string, f: File | null) {
    if (!f) return;
    setReplaceDocId(null);
    setReplaceFile(null);
    try {
      await knowledgeService.replace(id, f);
      toast.success('Document replaced');
      load();
    } catch (err: any) {
      toast.error(err.response?.data?.detail || 'Replace failed');
    }
  }

  async function removeDoc(id: string) {
    if (!window.confirm('Delete this document and its indexed content?')) return;
    try {
      await knowledgeService.remove(id);
      toast.success('Document deleted');
      load();
    } catch (err: any) {
      toast.error(err.response?.data?.detail || 'Delete failed');
    }
  }

  async function approve(id: string) {
    try { await knowledgeService.approve(id); load(); } catch { toast.error('Approve failed'); }
  }
  async function reject(id: string) {
    try { await knowledgeService.reject(id); load(); } catch { toast.error('Reject failed'); }
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Document Management</h1>
          <p className="text-gray-600">Upload and manage product knowledge documents</p>
        </div>
        {isAdmin && (
          <Button onClick={() => setOpenUpload(true)}><Upload className="w-4 h-4 mr-2" /> Upload Document</Button>
        )}
      </div>

      {openUpload && isAdmin && (
        <div className="rounded-lg border border-gray-200 bg-white shadow-sm p-6">
          <div className="mb-4">
            <h2 className="text-lg font-semibold text-gray-900 mb-1">Upload Document</h2>
            <p className="text-sm text-gray-500">PDF, DOCX or TXT. Max 10 MB.</p>
          </div>
          <form onSubmit={handleUpload} className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">File</label>
                <input
                  type="file" accept=".pdf,.docx,.txt"
                  onChange={(e) => setFile(e.target.files?.[0] || null)}
                  className="block w-full text-sm text-gray-500 file:mr-4 file:py-2 file:px-4 file:rounded-full file:border-0 file:text-sm file:font-semibold file:bg-primary file:text-white hover:file:bg-primary-hover"
                  required />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Title</label>
                <input type="text" required
                  className="w-full rounded-lg border border-gray-300 px-3 py-2 focus:ring-2 focus:ring-primary focus:border-primary outline-none"
                  value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} />
              </div>
              <div className="md:grid md:grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Product Name</label>
                  <input type="text"
                    className="w-full rounded-lg border border-gray-300 px-3 py-2 focus:ring-2 focus:ring-primary focus:border-primary outline-none"
                    value={form.product_name} onChange={(e) => setForm({ ...form, product_name: e.target.value })} />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Product ID</label>
                  <input type="text"
                    className="w-full rounded-lg border border-gray-300 px-3 py-2 focus:ring-2 focus:ring-primary focus:border-primary outline-none"
                    placeholder="e.g. PROD-101"
                    value={form.product_id} onChange={(e) => setForm({ ...form, product_id: e.target.value })} />
                </div>
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Category</label>
                <input type="text"
                  className="w-full rounded-lg border border-gray-300 px-3 py-2 focus:ring-2 focus:ring-primary focus:border-primary outline-none"
                  value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })} />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Description</label>
                <textarea rows={2}
                  className="w-full rounded-lg border border-gray-300 px-3 py-2 focus:ring-2 focus:ring-primary focus:border-primary outline-none"
                  value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
              </div>
            </div>
            <div className="flex gap-2 pt-4">
              <Button type="submit" disabled={uploading || !file}>
                {uploading ? <span className="flex items-center gap-2"><RefreshCw className="w-4 h-4 animate-spin" /> Processing…</span> : 'Upload Document'}
              </Button>
              <Button variant="outline" type="button" onClick={() => setOpenUpload(false)}>Cancel</Button>
            </div>
          </form>
        </div>
      )}

      <input type="file" accept=".pdf,.docx,.txt" hidden={true} ref={replaceInputRef}
        onChange={(e) => {
          const f = e.target.files?.[0] || null;
          if (f && replaceDocId) setReplaceFile(f);
        }} />

      <div className="rounded-lg border border-gray-200 bg-white shadow-sm overflow-hidden">
        <div className="px-4 py-3 border-b border-gray-200 font-semibold text-gray-900">Knowledge Documents</div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="bg-gray-50">
              <tr>
                <th className="px-4 py-3 font-medium text-gray-600">Title</th>
                <th className="px-4 py-3 font-medium text-gray-600">Product</th>
                <th className="px-4 py-3 font-medium text-gray-600">Category</th>
                <th className="px-4 py-3 font-medium text-gray-600">Processing</th>
                <th className="px-4 py-3 font-medium text-gray-600">Status</th>
                <th className="px-4 py-3 font-medium text-gray-600">Actions</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr><td colSpan={6} className="px-4 py-10 text-center text-gray-500">Loading...</td></tr>
              ) : docs.length === 0 ? (
                <tr><td colSpan={6} className="px-4 py-10 text-center text-gray-500">No documents.</td></tr>
              ) : (
                docs.map((d) => (
                  <tr key={d.id} className="border-b border-gray-100 hover:bg-gray-50">
                    <td className="px-4 py-3">{d.title}</td>
                    <td className="px-4 py-3 text-sm text-gray-600">{d.product_name || d.product_id || '-'}</td>
                    <td className="px-4 py-3">{d.category || '-'}</td>
                    <td className="px-4 py-3">
                      <Badge className={`px-2.5 py-1 rounded-full text-xs ${processingColor[d.processing_status || 'UPLOADED'] || 'bg-gray-100 text-gray-800'}`}>
                        {d.processing_status || 'UPLOADED'}
                      </Badge>
                      {d.processing_error && <span className="text-xs text-red-600 mt-1 block">{d.processing_error}</span>}
                    </td>
                    <td className="px-4 py-3"><Badge className={statusColor[d.status || 'DRAFT'] || 'bg-gray-100 text-gray-800'}>{d.status}</Badge></td>
                    <td className="px-4 py-3">
                      <div className="flex gap-1">
                        <Button size="sm" variant="outline" title="Download" onClick={() => knowledgeService.download(d.id)}>
                          <Download className="w-3 h-3" />
                        </Button>
                        {isAdmin && (
                          <>
                            <Button size="sm" variant="outline" title="Replace file" onClick={() => {
                              setReplaceFile(null);
                              setReplaceDocId(d.id);
                              replaceInputRef.current?.click();
                            }}>
                              <RefreshCw className="w-3 h-3" />
                            </Button>
                            <Button size="sm" variant="outline" title="Delete" onClick={() => removeDoc(d.id)} className="text-red-600 hover:bg-red-50">
                              <Trash2 className="w-3 h-3" />
                            </Button>
                          </>
                        )}
                        {d.status === 'PENDING_APPROVAL' && isAdmin && (
                          <div className="flex gap-1">
                            <Button size="sm" onClick={() => approve(d.id)}>Approve</Button>
                            <Button size="sm" variant="outline" onClick={() => reject(d.id)}>Reject</Button>
                          </div>
                        )}
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
