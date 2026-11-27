import React, { useEffect, useState } from 'react';
import { History, Clock, RefreshCw } from 'lucide-react';
import { getHistoryLogs } from '../services/api';

export const HistoryPage: React.FC = () => {
  const [logs, setLogs] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  const loadLogs = async () => {
    try {
      setLoading(true);
      const res = await getHistoryLogs();
      setLogs(res.logs);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadLogs();
  }, []);

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 tracking-tight">Processing Logs & Audit Trail</h1>
          <p className="text-sm text-slate-500 mt-1">
            Complete audit record of email parsing, RAG query events, and draft creation
          </p>
        </div>

        <button
          onClick={loadLogs}
          className="inline-flex items-center space-x-1.5 px-3 py-1.5 border border-slate-200 text-slate-700 bg-white hover:bg-slate-50 rounded-lg text-xs font-medium shadow-sm"
        >
          <RefreshCw className="w-3.5 h-3.5 text-slate-500" />
          <span>Refresh Logs</span>
        </button>
      </div>

      <div className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
        {loading ? (
          <div className="p-12 text-center text-xs text-slate-500">Loading audit logs...</div>
        ) : logs.length === 0 ? (
          <div className="p-12 text-center text-slate-500 space-y-2">
            <History className="w-10 h-10 mx-auto text-slate-300" />
            <p className="text-sm font-medium">No processing logs recorded yet.</p>
          </div>
        ) : (
          <div className="divide-y divide-slate-100">
            {logs.map((log, idx) => (
              <div key={log._id || idx} className="p-4 hover:bg-slate-50/70 transition-colors flex items-start space-x-3 text-xs">
                <div className="w-8 h-8 rounded-lg bg-indigo-50 text-indigo-600 flex items-center justify-center shrink-0 mt-0.5">
                  <Clock className="w-4 h-4" />
                </div>
                <div className="flex-1 space-y-1">
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-slate-900 uppercase tracking-wider text-[11px]">
                      {log.event}
                    </span>
                    <span className="text-slate-400 font-mono text-[11px]">
                      {log.timestamp ? new Date(log.timestamp).toLocaleString() : ''}
                    </span>
                  </div>
                  <div className="text-slate-600 font-mono text-[11px] bg-slate-50 p-2 rounded border border-slate-100">
                    {JSON.stringify(log, null, 2)}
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
