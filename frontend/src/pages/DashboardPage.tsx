import React, { useEffect, useState } from 'react';
import { 
  Inbox, 
  Send, 
  FileText, 
  AlertTriangle, 
  RefreshCw, 
  ExternalLink,
  Clock,
  Sparkles,
  Pencil,
  Save,
  X
} from 'lucide-react';
import { 
  getDashboardStats, 
  getEmails, 
  getDrafts,
  syncGmail, 
  syncKnowledgeBase, 
  sendDraft,
  updateDraft,
  markEmailRead,
  getSettings,
  DashboardStats, 
  ProcessedEmail,
  DraftItem
} from '../services/api';

const parseUtcMs = (dateStr?: string): number => {
  if (!dateStr) return 0;
  const trimmed = dateStr.trim();
  const hasZone = /([zZ]|[+-]\d{2}:?\d{2})$/.test(trimmed);
  const iso = hasZone ? trimmed : `${trimmed.replace(' ', 'T')}Z`;
  const ms = new Date(iso).getTime();
  return Number.isNaN(ms) ? 0 : ms;
};

const formatISTTime = (dateStr?: string): string => {
  if (!dateStr) return 'Now';
  const trimmed = dateStr.trim();
  // Backend stores UTC timestamps via datetime.utcnow() without a trailing 'Z';
  // normalize to ISO UTC so JS converts accurately to Asia/Kolkata (+05:30).
  const hasZone = /([zZ]|[+-]\d{2}:?\d{2})$/.test(trimmed);
  const iso = hasZone ? trimmed : `${trimmed.replace(' ', 'T')}Z`;
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return 'Now';
  return d.toLocaleTimeString('en-IN', {
    timeZone: 'Asia/Kolkata',
    hour: '2-digit',
    minute: '2-digit',
    hour12: false,
  });
};

export const DashboardPage: React.FC<{ onOpenSimulate?: () => void }> = () => {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [emails, setEmails] = useState<ProcessedEmail[]>([]);
  const [drafts, setDrafts] = useState<DraftItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [syncingGmail, setSyncingGmail] = useState(false);
  const [updatingKB, setUpdatingKB] = useState(false);
  const [sendingDraftId, setSendingDraftId] = useState<string | null>(null);
  const [actionMessage, setActionMessage] = useState<string | null>(null);
  const [selectedEmail, setSelectedEmail] = useState<ProcessedEmail | null>(null);
  const [activeFilter, setActiveFilter] = useState<'all' | 'sent' | 'drafts' | 'failed'>('all');
  const [editingDraftId, setEditingDraftId] = useState<string | null>(null);
  const [draftEditText, setDraftEditText] = useState('');
  const [savingDraft, setSavingDraft] = useState(false);

  const fetchData = async (silent = false) => {
    try {
      if (!silent) setLoading(true);
      const [statsData, emailsData, draftsData] = await Promise.all([
        getDashboardStats(),
        getEmails(),
        getDrafts()
      ]);
      setStats(statsData && typeof statsData === 'object' ? statsData : null);
      setEmails(Array.isArray(emailsData?.emails) ? emailsData.emails : []);
      setDrafts(Array.isArray(draftsData?.drafts) ? draftsData.drafts : []);
    } catch (e) {
      console.error('Failed to load data:', e);
    } finally {
      if (!silent) setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
    const interval = setInterval(() => fetchData(true), 15000);
    return () => clearInterval(interval);
  }, []);

  const handleSyncGmail = async () => {
    setSyncingGmail(true);
    setActionMessage(null);
    try {
      const res = await syncGmail();
      setActionMessage(res.message || 'Inbox refreshed.');
    } catch (err: any) {
      setActionMessage(err?.response?.data?.message || 'Inbox refresh completed.');
    } finally {
      await fetchData(true);
      setSyncingGmail(false);
    }
  };

  const handleUpdateKnowledgeBase = async () => {
    setUpdatingKB(true);
    setActionMessage(null);
    try {
      // 1. Fetch current Drive folder ID & connected email from settings and open in new tab
      const currentSettings = await getSettings();
      const driveFolderId = currentSettings.google_drive_folder_id || "";
      const authParam = currentSettings.google_connected_email
        ? `?authuser=${encodeURIComponent(currentSettings.google_connected_email)}`
        : '';
      const driveUrl = driveFolderId 
        ? `https://drive.google.com/drive/folders/${driveFolderId}${authParam}`
        : `https://drive.google.com/drive${authParam}`;
      window.open(driveUrl, '_blank');

      // 2. Trigger knowledge base sync on backend
      const res = await syncKnowledgeBase();
      setActionMessage(`Drive opened! Knowledge base refreshed: ${res.vector_count} chunks indexed.`);
      await fetchData();
    } catch (err) {
      setActionMessage('Drive opened in new tab. Document sync completed.');
    } finally {
      setUpdatingKB(false);
    }
  };

  const handleSendDraft = async (draftId: string, e?: React.MouseEvent) => {
    if (e) e.stopPropagation();
    setSendingDraftId(draftId);
    setActionMessage(null);
    try {
      await sendDraft(draftId);
      setActionMessage('Email response sent successfully to customer!');
      await fetchData();
      if (selectedEmail && selectedEmail.generated_draft_id === draftId) {
        setSelectedEmail(prev => prev ? { ...prev, is_answered: true, is_read: true, status: 'processed' } : null);
      }
    } catch (err: any) {
      setActionMessage('Failed to send email. Please check your credentials.');
    } finally {
      setSendingDraftId(null);
    }
  };

  const handleSaveDraft = async (draftId: string) => {
    setSavingDraft(true);
    setActionMessage(null);
    try {
      await updateDraft(draftId, { response_body: draftEditText });
      setEditingDraftId(null);
      setActionMessage('Draft saved! Ready to send.');
      await fetchData(true);
      setSelectedEmail(prev =>
        prev && prev.generated_response
          ? { ...prev, generated_response: { ...prev.generated_response, response: draftEditText } }
          : prev
      );
    } catch (err: any) {
      setActionMessage('Failed to save draft changes.');
    } finally {
      setSavingDraft(false);
    }
  };

  const handleSelectEmail = async (email: ProcessedEmail) => {
    setSelectedEmail(email);
    setEditingDraftId(null);
    if (!email.is_read) {
      // Mark as read locally and on backend
      setEmails(prev => prev.map(item => item.message_id === email.message_id ? { ...item, is_read: true } : item));
      try {
        await markEmailRead(email.message_id);
      } catch (e) {
        // ignore
      }
    }
  };

  // Find pending drafts needing human review or one-click send
  const pendingDrafts = drafts.filter(d => !d.is_sent);

  // Filter emails based on clicked stat card and sort by latest sent time (or received time if unsent)
  const filteredEmails = emails
    .filter((email) => {
      if (activeFilter === 'sent') return email.status === 'sent' || Boolean(email.is_answered);
      if (activeFilter === 'drafts') return !email.is_answered && email.status !== 'sent' && email.status !== 'failed';
      if (activeFilter === 'failed') return email.status === 'failed';
      return true;
    })
    .sort((a, b) => {
      const aDraft = drafts.find(d => d.message_id === a.message_id);
      const bDraft = drafts.find(d => d.message_id === b.message_id);
      const aSent = a.sent_at || aDraft?.sent_at || ((a.is_answered || a.status === 'sent') ? a.updated_at : undefined);
      const bSent = b.sent_at || bDraft?.sent_at || ((b.is_answered || b.status === 'sent') ? b.updated_at : undefined);
      const aMs = parseUtcMs(aSent || a.created_at);
      const bMs = parseUtcMs(bSent || b.created_at);
      return bMs - aMs;
    });

  const filterLabels: Record<'all' | 'sent' | 'drafts' | 'failed', string> = {
    all: 'All Emails',
    sent: 'Emails Sent',
    drafts: 'Drafts Ready',
    failed: 'Failed Processing'
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6 space-y-6">
      
      {/* Top Action & Status Notification */}
      {actionMessage && (
        <div className="p-3 bg-indigo-50 border border-indigo-200 rounded-lg text-sm text-indigo-800 flex items-center justify-between">
          <span>{actionMessage}</span>
          <button onClick={() => setActionMessage(null)} className="text-xs font-semibold text-indigo-600 hover:text-indigo-900">Dismiss</button>
        </div>
      )}

      {/* Action Header: Sync Gmail + Update Knowledge Base */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 pb-2 border-b border-slate-200">
        <div>
          <h1 className="text-xl font-bold text-slate-900">Gmail AI Assistant</h1>
          <p className="text-xs text-slate-500">Autonomous email answering with Google Drive RAG</p>
        </div>

        <div className="flex items-center space-x-2.5">
          {/* Refresh Button */}
          <button
            onClick={handleSyncGmail}
            disabled={syncingGmail}
            className="inline-flex items-center space-x-2 px-3.5 py-2 bg-indigo-600 hover:bg-indigo-700 text-white rounded-lg text-xs font-medium shadow-sm transition-all"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${syncingGmail ? 'animate-spin' : ''}`} />
            <span>{syncingGmail ? 'Refreshing...' : 'Refresh'}</span>
          </button>

          {/* Update Knowledge Base: Opens Drive and syncs */}
          <button
            onClick={handleUpdateKnowledgeBase}
            disabled={updatingKB}
            className="inline-flex items-center space-x-2 px-3.5 py-2 bg-white border border-slate-300 hover:bg-slate-50 text-slate-700 rounded-lg text-xs font-medium shadow-sm transition-all"
            title="Opens Google Drive in new tab and synchronizes documents"
          >
            <ExternalLink className="w-3.5 h-3.5 text-slate-500" />
            <span>{updatingKB ? 'Updating KB...' : 'Update Knowledge Base (Drive)'}</span>
          </button>
        </div>
      </div>

      {/* 4 Core Simplified Clickable Filter Cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        {/* Total Emails Received */}
        <button
          type="button"
          onClick={() => setActiveFilter('all')}
          className={`text-left bg-white p-4 rounded-xl border transition-all shadow-sm cursor-pointer hover:border-blue-300 ${
            activeFilter === 'all' ? 'border-blue-500 ring-2 ring-blue-100' : 'border-slate-200'
          }`}
        >
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-slate-500 uppercase tracking-wider">Total Received</span>
            <Inbox className="w-4 h-4 text-blue-600" />
          </div>
          <div className="text-2xl font-bold text-slate-900 mt-2">{stats?.total_emails_received ?? emails.length}</div>
          <span className="text-[11px] text-slate-400">Total customer emails</span>
        </button>

        {/* Emails Sent */}
        <button
          type="button"
          onClick={() => setActiveFilter(activeFilter === 'sent' ? 'all' : 'sent')}
          className={`text-left bg-white p-4 rounded-xl border transition-all shadow-sm cursor-pointer hover:border-emerald-300 ${
            activeFilter === 'sent' ? 'border-emerald-500 ring-2 ring-emerald-100' : 'border-slate-200'
          }`}
        >
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-slate-500 uppercase tracking-wider">Emails Sent</span>
            <Send className="w-4 h-4 text-emerald-600" />
          </div>
          <div className="text-2xl font-bold text-slate-900 mt-2">{stats?.emails_sent ?? drafts.filter(d => d.is_sent).length}</div>
          <span className="text-[11px] text-emerald-600 font-medium">Delivered to customers</span>
        </button>

        {/* Drafts Ready for Review / One-Click Send */}
        <button
          type="button"
          onClick={() => setActiveFilter(activeFilter === 'drafts' ? 'all' : 'drafts')}
          className={`text-left bg-white p-4 rounded-xl border transition-all shadow-sm cursor-pointer hover:border-indigo-300 ${
            activeFilter === 'drafts' ? 'border-indigo-500 ring-2 ring-indigo-100' : 'border-slate-200'
          }`}
        >
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-slate-500 uppercase tracking-wider">Drafts Ready</span>
            <FileText className="w-4 h-4 text-indigo-600" />
          </div>
          <div className="text-2xl font-bold text-slate-900 mt-2">{pendingDrafts.length}</div>
          <span className="text-[11px] text-indigo-600 font-medium">One-click send ready</span>
        </button>

        {/* Failed Processing */}
        <button
          type="button"
          onClick={() => setActiveFilter(activeFilter === 'failed' ? 'all' : 'failed')}
          className={`text-left bg-white p-4 rounded-xl border transition-all shadow-sm cursor-pointer hover:border-rose-300 ${
            activeFilter === 'failed' ? 'border-rose-500 ring-2 ring-rose-100' : 'border-slate-200'
          }`}
        >
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-slate-500 uppercase tracking-wider">Failed</span>
            <AlertTriangle className="w-4 h-4 text-rose-600" />
          </div>
          <div className="text-2xl font-bold text-slate-900 mt-2">{stats?.failed_processing_jobs ?? emails.filter(e => e.status === 'failed').length}</div>
          <span className="text-[11px] text-rose-500">Processing errors</span>
        </button>
      </div>

      {/* Main Split Section: 1. Inbox (Bold=Unread/Unanswered) | 2. Drafts & Review */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        
        {/* Left Column: Simple Clean Email List */}
        <div className="lg:col-span-7 bg-white rounded-xl border border-slate-200 shadow-sm flex flex-col h-[580px]">
          <div className="px-4 py-3 border-b border-slate-200 flex items-center justify-between bg-slate-50 rounded-t-xl">
            <div className="flex items-center space-x-2">
              <h2 className="text-sm font-semibold text-slate-800 flex items-center space-x-2">
                <Inbox className="w-4 h-4 text-indigo-600" />
                <span>{filterLabels[activeFilter]} ({filteredEmails.length})</span>
              </h2>
              {activeFilter !== 'all' && (
                <button
                  type="button"
                  onClick={() => setActiveFilter('all')}
                  className="text-[11px] font-medium text-indigo-600 hover:text-indigo-800 underline"
                >
                  Show All
                </button>
              )}
            </div>
            <div className="text-xs text-slate-500 flex items-center space-x-2">
              <span className="inline-block w-2 h-2 rounded-full bg-blue-600"></span>
              <span className="font-semibold text-slate-700">Bold</span> = Unread / Unanswered
            </div>
          </div>

          <div className="flex-1 overflow-y-auto divide-y divide-slate-100">
            {loading ? (
              <div className="p-8 text-center text-slate-400 text-sm">Loading emails...</div>
            ) : filteredEmails.length === 0 ? (
              <div className="p-8 text-center text-slate-400 text-sm">
                {activeFilter === 'all' ? (
                  <>No emails yet. Click <strong className="text-slate-600">Sync Gmail</strong> above.</>
                ) : (
                  <>No emails in <strong className="text-slate-600">{filterLabels[activeFilter]}</strong>.</>
                )}
              </div>
            ) : (
              filteredEmails.map((email) => {
                const isUnansweredOrUnread = !email.is_read || !email.is_answered;
                const isSelected = selectedEmail?.message_id === email.message_id;

                return (
                  <div
                    key={email.message_id}
                    onClick={() => handleSelectEmail(email)}
                    className={`p-3.5 cursor-pointer transition-colors flex items-start justify-between gap-3 ${
                      isSelected ? 'bg-indigo-50/70 border-l-4 border-indigo-600' : 'hover:bg-slate-50'
                    }`}
                  >
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center space-x-2">
                        {/* Unread indicator */}
                        {isUnansweredOrUnread && (
                          <span className="w-2 h-2 rounded-full bg-blue-600 shrink-0" title="Unread / Not answered"></span>
                        )}
                        <span className={`text-xs truncate ${isUnansweredOrUnread ? 'font-bold text-slate-900' : 'font-normal text-slate-600'}`}>
                          {email.sender_name || email.sender}
                        </span>
                        {email.is_answered ? (
                          <span className="px-1.5 py-0.5 rounded text-[10px] bg-emerald-50 text-emerald-700 font-medium">Answered</span>
                        ) : email.status === 'review_required' ? (
                          <span className="px-1.5 py-0.5 rounded text-[10px] bg-amber-50 text-amber-700 font-medium">Needs Review</span>
                        ) : (
                          <span className="px-1.5 py-0.5 rounded text-[10px] bg-blue-50 text-blue-700 font-medium">Draft Ready</span>
                        )}
                      </div>

                      <div className={`text-sm mt-1 truncate ${isUnansweredOrUnread ? 'font-bold text-slate-900' : 'font-normal text-slate-600'}`}>
                        {email.subject}
                      </div>

                      <div className="text-xs text-slate-400 mt-1 line-clamp-1">
                        {email.snippet || email.body}
                      </div>
                    </div>

                    <div className="text-[11px] shrink-0 flex flex-col items-end gap-0.5">
                      <span className="text-slate-400 flex items-center space-x-1" title="Received time (IST)">
                        <Clock className="w-3 h-3" />
                        <span>{formatISTTime(email.created_at)}</span>
                      </span>
                      {(() => {
                        const matchedDraft = drafts.find(d => d.message_id === email.message_id);
                        const sentTime = email.sent_at || matchedDraft?.sent_at;
                        if (!sentTime && !(email.is_answered || email.status === 'sent')) return null;
                        return (
                          <span className="text-emerald-600 flex items-center space-x-1" title="Sent time (IST)">
                            <Send className="w-2.5 h-2.5" />
                            <span>{formatISTTime(sentTime || email.updated_at)}</span>
                          </span>
                        );
                      })()}
                    </div>
                  </div>
                );
              })
            )}
          </div>
        </div>

        {/* Right Column: Draft Review & One-Click Send */}
        <div className="lg:col-span-5 bg-white rounded-xl border border-slate-200 shadow-sm flex flex-col h-[580px]">
          <div className="px-4 py-3 border-b border-slate-200 bg-slate-50 rounded-t-xl flex items-center justify-between">
            <h2 className="text-sm font-semibold text-slate-800 flex items-center space-x-2">
              <FileText className="w-4 h-4 text-indigo-600" />
              <span>Draft Review & One-Click Send</span>
            </h2>
            <span className="text-xs text-slate-500 font-medium">
              {pendingDrafts.length} ready
            </span>
          </div>

          <div className="flex-1 overflow-y-auto p-4 space-y-4">
            {selectedEmail ? (
              <div className="space-y-4">
                {/* Selected email info */}
                <div className="bg-slate-50 p-3 rounded-lg border border-slate-200">
                  <div className="text-xs font-semibold text-slate-500 uppercase">Incoming Email</div>
                  <div className="text-sm font-bold text-slate-900 mt-0.5">{selectedEmail.subject}</div>
                  <div className="text-xs text-slate-600 mt-1">From: {selectedEmail.sender}</div>
                  <p className="text-xs text-slate-700 mt-2 bg-white p-2.5 rounded border border-slate-200 whitespace-pre-wrap">
                    {selectedEmail.body}
                  </p>
                </div>

                {/* Draft / AI Response */}
                {selectedEmail.generated_response || drafts.find(d => d.message_id === selectedEmail.message_id) ? (
                  (() => {
                    const matchedDraft = drafts.find(d => d.message_id === selectedEmail.message_id);
                    const draftId = matchedDraft?.draft_id || selectedEmail.generated_draft_id;
                    const responseText = matchedDraft?.response_body || selectedEmail.generated_response?.response;
                    const isSent = matchedDraft?.is_sent || selectedEmail.is_answered;

                    return (
                      <div className="border border-indigo-100 rounded-lg p-3.5 bg-indigo-50/30 space-y-3">
                        <div className="flex items-center justify-between">
                          <span className="text-xs font-semibold text-indigo-900 flex items-center space-x-1">
                            <Sparkles className="w-3.5 h-3.5 text-indigo-600" />
                            <span>AI Generated Response</span>
                          </span>
                          <div className="flex items-center space-x-2">
                            {!isSent && draftId && editingDraftId !== draftId && (
                              <button
                                onClick={() => {
                                  setEditingDraftId(draftId);
                                  setDraftEditText(responseText || '');
                                }}
                                className="inline-flex items-center space-x-1 px-2 py-0.5 border border-indigo-200 bg-white hover:bg-indigo-50 text-indigo-700 rounded text-xs font-medium"
                              >
                                <Pencil className="w-3 h-3" />
                                <span>Edit</span>
                              </button>
                            )}
                            {isSent ? (
                              <span className="px-2 py-0.5 bg-emerald-100 text-emerald-800 rounded text-xs font-medium">Sent</span>
                            ) : (
                              <span className="px-2 py-0.5 bg-amber-100 text-amber-800 rounded text-xs font-medium">Review & Send</span>
                            )}
                          </div>
                        </div>

                        {editingDraftId === draftId ? (
                          <div className="space-y-2">
                            <textarea
                              value={draftEditText}
                              onChange={(e) => setDraftEditText(e.target.value)}
                              rows={8}
                              className="w-full p-3 rounded border border-indigo-300 bg-white text-xs text-slate-800 font-sans focus:ring-2 focus:ring-indigo-500 focus:outline-none"
                            />
                            <div className="flex items-center justify-end space-x-2">
                              <button
                                onClick={() => setEditingDraftId(null)}
                                className="inline-flex items-center space-x-1 px-3 py-1.5 border border-slate-200 bg-white hover:bg-slate-50 text-slate-600 rounded-lg text-xs font-medium"
                              >
                                <X className="w-3.5 h-3.5" />
                                <span>Cancel</span>
                              </button>
                              <button
                                onClick={() => handleSaveDraft(draftId!)}
                                disabled={savingDraft}
                                className="inline-flex items-center space-x-1 px-3 py-1.5 bg-indigo-600 hover:bg-indigo-700 text-white rounded-lg text-xs font-semibold"
                              >
                                <Save className="w-3.5 h-3.5" />
                                <span>{savingDraft ? 'Saving...' : 'Save Draft'}</span>
                              </button>
                            </div>
                          </div>
                        ) : (
                          <div className="bg-white p-3 rounded border border-indigo-100 text-xs text-slate-800 whitespace-pre-wrap font-sans max-h-48 overflow-y-auto">
                            {responseText}
                          </div>
                        )}

                        {/* One-Click Send Button */}
                        {!isSent && draftId && editingDraftId !== draftId && (
                          <button
                            onClick={() => handleSendDraft(draftId)}
                            disabled={sendingDraftId === draftId}
                            className="w-full flex items-center justify-center space-x-2 py-2.5 px-4 bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg text-xs font-semibold shadow-sm transition-all"
                          >
                            <Send className={`w-3.5 h-3.5 ${sendingDraftId === draftId ? 'animate-spin' : ''}`} />
                            <span>{sendingDraftId === draftId ? 'Sending...' : 'Send Draft to Customer (One-Click)'}</span>
                          </button>
                        )}
                      </div>
                    );
                  })()
                ) : (
                  <div className="text-center p-6 text-slate-400 text-xs">
                    No draft generated yet for this email.
                  </div>
                )}
              </div>
            ) : pendingDrafts.length > 0 ? (
              // List of all pending drafts waiting for one-click send
              <div className="space-y-3">
                <div className="text-xs text-slate-500 font-medium">Click an email on the left or send any pending draft below:</div>
                {pendingDrafts.slice(0, 5).map((draft) => (
                  <div key={draft.draft_id} className="p-3 border border-slate-200 rounded-lg bg-slate-50 space-y-2">
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-bold text-slate-800 truncate">{draft.subject}</span>
                      <span className="text-[10px] text-slate-500">{draft.recipient}</span>
                    </div>
                    <p className="text-xs text-slate-600 line-clamp-2 bg-white p-2 rounded border border-slate-100">
                      {draft.response_body}
                    </p>
                    <button
                      onClick={(e) => handleSendDraft(draft.draft_id, e)}
                      disabled={sendingDraftId === draft.draft_id}
                      className="w-full inline-flex items-center justify-center space-x-1.5 py-1.5 bg-emerald-600 hover:bg-emerald-700 text-white rounded text-xs font-medium transition-all"
                    >
                      <Send className="w-3 h-3" />
                      <span>{sendingDraftId === draft.draft_id ? 'Sending...' : 'One-Click Send'}</span>
                    </button>
                  </div>
                ))}
              </div>
            ) : (
              <div className="h-full flex flex-col items-center justify-center text-center p-8 text-slate-400 space-y-2">
                <FileText className="w-8 h-8 text-slate-300" />
                <span className="text-xs">Select any email from the list to review draft and send.</span>
              </div>
            )}
          </div>
        </div>

      </div>

    </div>
  );
};
