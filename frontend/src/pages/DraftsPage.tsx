import React, { useEffect, useState } from 'react';
import { FileText, Send, RotateCcw, Copy, Check, AlertCircle, Pencil, Save, X } from 'lucide-react';
import { getDrafts, regenerateDraft, updateDraft, sendDraft, DraftItem } from '../services/api';

export const DraftsPage: React.FC = () => {
  const [drafts, setDrafts] = useState<DraftItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [regeneratingId, setRegeneratingId] = useState<string | null>(null);
  const [sendingId, setSendingId] = useState<string | null>(null);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editSubject, setEditSubject] = useState('');
  const [editBody, setEditBody] = useState('');
  const [savingId, setSavingId] = useState<string | null>(null);
  const [feedbackMessage, setFeedbackMessage] = useState<string | null>(null);

  const loadDrafts = async () => {
    try {
      setLoading(true);
      const res = await getDrafts();
      setDrafts(Array.isArray(res?.drafts) ? res.drafts : []);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadDrafts();
  }, []);

  const handleCopy = (id: string, text: string) => {
    navigator.clipboard.writeText(text);
    setCopiedId(id);
    setTimeout(() => setCopiedId(null), 2000);
  };

  const handleRegenerate = async (draftId: string) => {
    setRegeneratingId(draftId);
    setFeedbackMessage(null);
    try {
      await regenerateDraft(draftId);
      setFeedbackMessage('Draft regenerated with updated RAG knowledge.');
      await loadDrafts();
    } catch (e) {
      setFeedbackMessage('Failed to regenerate draft.');
    } finally {
      setRegeneratingId(null);
    }
  };

  const handleSaveEdit = async (draftId: string) => {
    setSavingId(draftId);
    setFeedbackMessage(null);
    try {
      await updateDraft(draftId, { response_body: editBody, subject: editSubject });
      setEditingId(null);
      setFeedbackMessage('Draft updated successfully.');
      await loadDrafts();
    } catch (e) {
      setFeedbackMessage('Failed to save draft changes.');
    } finally {
      setSavingId(null);
    }
  };

  const handleSendDraft = async (draftId: string) => {
    setSendingId(draftId);
    setFeedbackMessage(null);
    try {
      await sendDraft(draftId);
      setFeedbackMessage('Email sent successfully to the customer!');
      await loadDrafts();
    } catch (e) {
      setFeedbackMessage('Failed to send email. Check credentials.');
    } finally {
      setSendingId(null);
    }
  };

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-6 space-y-6">
      
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-slate-900 tracking-tight">Drafts Needing Human Review</h1>
          <p className="text-xs text-slate-500 mt-0.5">
            AI-generated replies ready for one-click sending to customer
          </p>
        </div>

        <div className="flex items-center space-x-2 px-3 py-1.5 bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs rounded-lg">
          <AlertCircle className="w-4 h-4 shrink-0 text-emerald-600" />
          <span>One-Click Send: Review the message below and send directly to customer.</span>
        </div>
      </div>

      {feedbackMessage && (
        <div className="p-3 bg-indigo-50 border border-indigo-200 text-indigo-800 text-xs rounded-lg flex items-center justify-between">
          <span>{feedbackMessage}</span>
          <button onClick={() => setFeedbackMessage(null)} className="font-semibold text-indigo-600">Dismiss</button>
        </div>
      )}

      {loading ? (
        <div className="p-12 text-center text-slate-500 text-xs">Loading drafts...</div>
      ) : drafts.length === 0 ? (
        <div className="bg-white rounded-xl border border-slate-200 p-12 text-center text-slate-500 space-y-2">
          <FileText className="w-8 h-8 mx-auto text-slate-300" />
          <p className="text-sm font-medium">No drafts currently pending review.</p>
          <p className="text-xs text-slate-400">Incoming emails automatically create review drafts here.</p>
        </div>
      ) : (
        <div className="space-y-4">
          {drafts.map((d) => (
            <div key={d.draft_id} className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
              {/* Draft Header */}
              <div className="px-5 py-3 bg-slate-50 border-b border-slate-200 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
                <div>
                  <div className="flex items-center space-x-2">
                    <span className="font-semibold text-sm text-slate-900">{d.subject}</span>
                    {d.is_sent ? (
                      <span className="px-2 py-0.5 bg-emerald-100 text-emerald-800 rounded text-[11px] font-semibold">Sent</span>
                    ) : (
                      <span className="px-2 py-0.5 bg-amber-100 text-amber-800 rounded text-[11px] font-semibold">Ready to Send</span>
                    )}
                  </div>
                  <div className="text-xs text-slate-500 mt-0.5">
                    To: <span className="font-medium text-slate-700">{d.recipient}</span>
                  </div>
                </div>

                <div className="flex items-center space-x-2">
                  {!d.is_sent && editingId !== d.draft_id && (
                    <button
                      onClick={() => {
                        setEditingId(d.draft_id);
                        setEditSubject(d.subject);
                        setEditBody(d.response_body);
                      }}
                      className="inline-flex items-center space-x-1 px-2.5 py-1.5 border border-indigo-200 bg-indigo-50/50 rounded text-xs font-medium text-indigo-700 hover:bg-indigo-100"
                    >
                      <Pencil className="w-3.5 h-3.5" />
                      <span>Edit</span>
                    </button>
                  )}

                  <button
                    onClick={() => handleCopy(d.draft_id, d.response_body)}
                    className="inline-flex items-center space-x-1 px-2.5 py-1.5 border border-slate-200 rounded text-xs font-medium text-slate-600 hover:bg-slate-100"
                  >
                    {copiedId === d.draft_id ? <Check className="w-3.5 h-3.5 text-emerald-600" /> : <Copy className="w-3.5 h-3.5" />}
                    <span>{copiedId === d.draft_id ? 'Copied' : 'Copy'}</span>
                  </button>

                  <button
                    onClick={() => handleRegenerate(d.draft_id)}
                    disabled={regeneratingId === d.draft_id}
                    className="inline-flex items-center space-x-1 px-2.5 py-1.5 border border-slate-200 rounded text-xs font-medium text-slate-600 hover:bg-slate-100"
                  >
                    <RotateCcw className={`w-3.5 h-3.5 ${regeneratingId === d.draft_id ? 'animate-spin' : ''}`} />
                    <span>Regenerate</span>
                  </button>

                  {/* ONE CLICK SEND BUTTON */}
                  {!d.is_sent && (
                    <button
                      onClick={() => handleSendDraft(d.draft_id)}
                      disabled={sendingId === d.draft_id}
                      className="inline-flex items-center space-x-1.5 px-3.5 py-1.5 bg-emerald-600 hover:bg-emerald-700 text-white rounded text-xs font-semibold shadow-sm transition-all"
                    >
                      <Send className={`w-3.5 h-3.5 ${sendingId === d.draft_id ? 'animate-spin' : ''}`} />
                      <span>{sendingId === d.draft_id ? 'Sending...' : 'Send (One-Click)'}</span>
                    </button>
                  )}
                </div>
              </div>

              {/* Draft Content */}
              <div className="p-5 space-y-3">
                {editingId === d.draft_id ? (
                  <div className="space-y-3">
                    <div>
                      <label className="block text-[11px] font-medium text-slate-600 mb-1">Subject</label>
                      <input
                        type="text"
                        value={editSubject}
                        onChange={(e) => setEditSubject(e.target.value)}
                        className="w-full px-3 py-2 border border-slate-300 rounded-lg text-xs text-slate-900 focus:ring-2 focus:ring-indigo-500 focus:outline-none"
                      />
                    </div>
                    <div>
                      <label className="block text-[11px] font-medium text-slate-600 mb-1">Reply Body</label>
                      <textarea
                        value={editBody}
                        onChange={(e) => setEditBody(e.target.value)}
                        rows={10}
                        className="w-full p-3 border border-slate-300 rounded-lg text-xs text-slate-800 font-sans leading-relaxed focus:ring-2 focus:ring-indigo-500 focus:outline-none"
                      />
                    </div>
                    <div className="flex items-center justify-end space-x-2">
                      <button
                        onClick={() => setEditingId(null)}
                        className="inline-flex items-center space-x-1 px-3 py-1.5 border border-slate-200 rounded-lg text-xs font-medium text-slate-600 hover:bg-slate-50"
                      >
                        <X className="w-3.5 h-3.5" />
                        <span>Cancel</span>
                      </button>
                      <button
                        onClick={() => handleSaveEdit(d.draft_id)}
                        disabled={savingId === d.draft_id}
                        className="inline-flex items-center space-x-1 px-4 py-1.5 bg-indigo-600 hover:bg-indigo-700 text-white rounded-lg text-xs font-semibold"
                      >
                        <Save className="w-3.5 h-3.5" />
                        <span>{savingId === d.draft_id ? 'Saving...' : 'Save Changes'}</span>
                      </button>
                    </div>
                  </div>
                ) : (
                  <div className="bg-slate-50 p-4 rounded-lg border border-slate-200 text-xs text-slate-800 whitespace-pre-wrap font-sans leading-relaxed">
                    {d.response_body}
                  </div>
                )}

                {/* Sources if present */}
                {d.sources && d.sources.length > 0 && (
                  <div className="flex flex-wrap items-center gap-1.5 pt-1">
                    <span className="text-[11px] font-medium text-slate-400">Cited Knowledge:</span>
                    {d.sources.map((s, idx) => (
                      <span key={idx} className="text-[10px] bg-slate-100 text-slate-600 px-2 py-0.5 rounded border border-slate-200 font-mono">
                        {s.document} (p. {s.page})
                      </span>
                    ))}
                  </div>
                )}
              </div>
            </div>
          ))}
        </div>
      )}

    </div>
  );
};
