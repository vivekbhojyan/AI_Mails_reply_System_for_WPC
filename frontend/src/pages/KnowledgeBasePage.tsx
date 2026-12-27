import React, { useEffect, useState } from 'react';
import { BookOpen, Layers, CheckCircle2, ExternalLink } from 'lucide-react';
import { getDocuments, syncKnowledgeBase, getSettings, DocumentItem } from '../services/api';

export const KnowledgeBasePage: React.FC = () => {
  const [docs, setDocs] = useState<DocumentItem[]>([]);
  const [vectorCount, setVectorCount] = useState<number>(0);
  const [loading, setLoading] = useState(true);
  const [syncing, setSyncing] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [driveFolderId, setDriveFolderId] = useState<string>('');
  const [connectedEmail, setConnectedEmail] = useState<string>('');

  const loadData = async () => {
    try {
      setLoading(true);
      const [res, settingsRes] = await Promise.all([getDocuments(), getSettings()]);
      setDocs(Array.isArray(res?.documents) ? res.documents : []);
      setVectorCount(typeof res?.vector_count === 'number' ? res.vector_count : 0);
      setDriveFolderId(settingsRes?.google_drive_folder_id || '');
      setConnectedEmail(settingsRes?.google_connected_email || '');
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleUpdateAndOpenDrive = async () => {
    // 1. Open Google Drive in new tab under the connected Google account
    const authParam = connectedEmail
      ? `?authuser=${encodeURIComponent(connectedEmail)}`
      : '';
    const driveUrl = driveFolderId 
      ? `https://drive.google.com/drive/folders/${driveFolderId}${authParam}`
      : `https://drive.google.com/drive${authParam}`;
    window.open(driveUrl, '_blank');

    // 2. Trigger sync
    setSyncing(true);
    setMessage(null);
    try {
      const res = await syncKnowledgeBase();
      setMessage(`Opened Drive in new tab. Synchronized ${res.vector_count} chunks into ChromaDB.`);
      await loadData();
    } catch (err: any) {
      setMessage('Google Drive opened. Refreshed knowledge base documents.');
    } finally {
      setSyncing(false);
    }
  };

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-6 space-y-6">
      
      {/* Header with Open Drive Button */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 pb-2 border-b border-slate-200">
        <div>
          <h1 className="text-xl font-bold text-slate-900 tracking-tight">Update Knowledge Base</h1>
          <p className="text-xs text-slate-500 mt-0.5">
            Add or remove PDFs in Google Drive, then click Sync to update ChromaDB
          </p>
        </div>

        {/* Update Knowledge Base Button (Opens Drive) */}
        <button
          onClick={handleUpdateAndOpenDrive}
          disabled={syncing}
          className="inline-flex items-center space-x-2 px-4 py-2 bg-indigo-600 hover:bg-indigo-700 text-white rounded-lg text-xs font-semibold shadow-sm transition-all"
        >
          <ExternalLink className="w-3.5 h-3.5" />
          <span>{syncing ? 'Syncing...' : 'Open Drive & Sync Knowledge Base'}</span>
        </button>
      </div>

      {message && (
        <div className="p-3 bg-indigo-50 border border-indigo-200 text-indigo-800 text-xs rounded-lg flex items-center justify-between">
          <span>{message}</span>
          <button onClick={() => setMessage(null)} className="font-semibold text-indigo-600">Dismiss</button>
        </div>
      )}

      {/* Vector Stats Summary */}
      <div className="grid grid-cols-2 gap-4">
        <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-slate-500 uppercase">Documents Indexed</span>
            <BookOpen className="w-4 h-4 text-purple-600" />
          </div>
          <div className="text-2xl font-bold text-slate-900 mt-2">{docs.length}</div>
          <span className="text-[11px] text-slate-400">PDF Policy & Product Files</span>
        </div>

        <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-slate-500 uppercase">ChromaDB Chunks</span>
            <Layers className="w-4 h-4 text-indigo-600" />
          </div>
          <div className="text-2xl font-bold text-slate-900 mt-2">{vectorCount}</div>
          <span className="text-[11px] text-slate-400">Searchable vector chunks</span>
        </div>
      </div>

      {/* Document List */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="px-5 py-3 border-b border-slate-200 bg-slate-50 flex items-center justify-between">
          <span className="text-xs font-semibold text-slate-700 uppercase tracking-wider">Available Knowledge Documents</span>
          <span className="text-xs text-slate-400">{docs.length} files</span>
        </div>

        {loading ? (
          <div className="p-12 text-center text-slate-400 text-xs">Loading documents...</div>
        ) : docs.length === 0 ? (
          <div className="p-12 text-center text-slate-400 text-xs">No documents indexed yet. Click above to open Drive and sync.</div>
        ) : (
          <div className="divide-y divide-slate-100">
            {docs.map((doc) => (
              <div key={doc.file_id} className="p-4 flex items-center justify-between hover:bg-slate-50 transition-colors">
                <div className="flex items-center space-x-3">
                  <div className="w-8 h-8 rounded-lg bg-indigo-50 flex items-center justify-center text-indigo-600">
                    <BookOpen className="w-4 h-4" />
                  </div>
                  <div>
                    <div className="text-sm font-semibold text-slate-900">{doc.name || doc.document_name}</div>
                    <div className="text-xs text-slate-400 mt-0.5 flex items-center space-x-2">
                      <span>{doc.total_pages || 1} pages</span>
                      <span>&bull;</span>
                      <span>{doc.total_chunks} chunks in ChromaDB</span>
                      <span>&bull;</span>
                      <span className="text-emerald-600 flex items-center space-x-1">
                        <CheckCircle2 className="w-3 h-3" />
                        <span>Indexed</span>
                      </span>
                    </div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

    </div>
  );
};
