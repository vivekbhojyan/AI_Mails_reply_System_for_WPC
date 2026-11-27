import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Inbox, RefreshCw, Sparkles, Filter, Search } from 'lucide-react';
import { getEmails, syncGmail, ProcessedEmail } from '../services/api';

export const InboxPage: React.FC<{ onOpenSimulate: () => void }> = ({ onOpenSimulate }) => {
  const [emails, setEmails] = useState<ProcessedEmail[]>([]);
  const [loading, setLoading] = useState(true);
  const [filterStatus, setFilterStatus] = useState<string>('');
  const [searchQuery, setSearchQuery] = useState('');
  const [syncing, setSyncing] = useState(false);

  const loadEmails = async () => {
    setLoading(true);
    try {
      const data = await getEmails(filterStatus || undefined);
      setEmails(data.emails);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadEmails();
  }, [filterStatus]);

  const handleSync = async () => {
    setSyncing(true);
    try {
      await syncGmail();
      await loadEmails();
    } finally {
      setSyncing(false);
    }
  };

  const filtered = emails.filter((e) => {
    const q = searchQuery.toLowerCase();
    return (
      e.subject.toLowerCase().includes(q) ||
      e.sender.toLowerCase().includes(q) ||
      (e.sender_name && e.sender_name.toLowerCase().includes(q)) ||
      e.body.toLowerCase().includes(q)
    );
  });

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 tracking-tight">Gmail Inbox Monitoring</h1>
          <p className="text-sm text-slate-500 mt-1">
            Tracks incoming emails, verifies thread associations, and prevents duplicate processing
          </p>
        </div>

        <div className="flex items-center space-x-2.5">
          <button
            onClick={handleSync}
            disabled={syncing}
            className="inline-flex items-center space-x-1.5 px-3.5 py-2 bg-white border border-slate-200 text-slate-700 hover:bg-slate-50 rounded-lg text-xs font-medium shadow-sm"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${syncing ? 'animate-spin text-indigo-600' : 'text-slate-500'}`} />
            <span>{syncing ? 'Checking...' : 'Check New Emails'}</span>
          </button>
          <button
            onClick={onOpenSimulate}
            className="inline-flex items-center space-x-1.5 px-4 py-2 bg-indigo-600 hover:bg-indigo-700 text-white rounded-lg text-xs font-medium shadow-sm"
          >
            <Sparkles className="w-3.5 h-3.5" />
            <span>Simulate Incoming Email</span>
          </button>
        </div>
      </div>

      {/* Filter & Search Bar */}
      <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div className="relative flex-1 max-w-md">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
          <input
            type="text"
            placeholder="Search emails by sender, subject, or content..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="w-full pl-9 pr-3 py-1.5 border border-slate-200 rounded-lg text-xs focus:ring-2 focus:ring-indigo-500"
          />
        </div>

        <div className="flex items-center space-x-2">
          <Filter className="w-3.5 h-3.5 text-slate-400" />
          <span className="text-xs text-slate-500">Filter Status:</span>
          <select
            value={filterStatus}
            onChange={(e) => setFilterStatus(e.target.value)}
            className="text-xs border border-slate-200 rounded-lg px-2.5 py-1.5 bg-white text-slate-700 focus:ring-2 focus:ring-indigo-500"
          >
            <option value="">All Statuses</option>
            <option value="draft_created">Draft Created</option>
            <option value="review_required">Review Required</option>
            <option value="processing">Processing</option>
            <option value="failed">Failed</option>
          </select>
        </div>
      </div>

      {/* Email Table */}
      <div className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
        {loading ? (
          <div className="p-12 text-center text-slate-500 text-xs">Loading emails...</div>
        ) : filtered.length === 0 ? (
          <div className="p-12 text-center text-slate-500 space-y-2">
            <Inbox className="w-10 h-10 mx-auto text-slate-300" />
            <p className="text-sm font-medium">No emails found.</p>
            <p className="text-xs text-slate-400">Sync with your Google account or use the simulate button to test.</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 text-slate-500 uppercase tracking-wider border-b border-slate-100 font-medium">
                <tr>
                  <th className="px-6 py-3">Sender</th>
                  <th className="px-6 py-3">Subject & Preview</th>
                  <th className="px-6 py-3">Intent</th>
                  <th className="px-6 py-3">Draft Status</th>
                  <th className="px-6 py-3">Thread ID</th>
                  <th className="px-6 py-3 text-right">Details</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 text-slate-700">
                {filtered.map((item) => (
                  <tr key={item.message_id} className="hover:bg-slate-50 transition-colors">
                    <td className="px-6 py-4">
                      <div className="font-semibold text-slate-900">{item.sender_name || 'Customer'}</div>
                      <div className="text-[11px] text-slate-400 font-mono">{item.sender}</div>
                    </td>
                    <td className="px-6 py-4 max-w-sm">
                      <div className="font-semibold text-slate-900 truncate">{item.subject}</div>
                      <div className="text-[11px] text-slate-500 line-clamp-1">{item.snippet || item.body}</div>
                    </td>
                    <td className="px-6 py-4">
                      <span className="px-2 py-0.5 rounded-full text-[10px] font-medium bg-slate-100 text-slate-700 border border-slate-200">
                        {item.analysis?.intent || 'inquiry'}
                      </span>
                    </td>
                    <td className="px-6 py-4">
                      <span
                        className={`inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-medium border ${
                          item.status === 'draft_created'
                            ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                            : item.status === 'review_required'
                            ? 'bg-amber-50 text-amber-700 border-amber-200'
                            : item.status === 'failed'
                            ? 'bg-rose-50 text-rose-700 border-rose-200'
                            : 'bg-blue-50 text-blue-700 border-blue-200'
                        }`}
                      >
                        {item.status.replace('_', ' ')}
                      </span>
                    </td>
                    <td className="px-6 py-4 font-mono text-[11px] text-slate-400">
                      {item.thread_id ? `${item.thread_id.substring(0, 12)}...` : '&mdash;'}
                    </td>
                    <td className="px-6 py-4 text-right">
                      <Link
                        to={`/emails/${item.message_id}`}
                        className="text-xs font-semibold text-indigo-600 hover:text-indigo-800"
                      >
                        Inspect &rarr;
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};
