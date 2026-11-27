import React, { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import { 
  ArrowLeft, 
  Mail, 
  Sparkles, 
  BookOpen, 
  AlertTriangle, 
  FileText, 
  ExternalLink,
  Layers,
  Copy,
  Check
} from 'lucide-react';
import { getEmailDetails, ProcessedEmail } from '../services/api';

export const EmailDetailsPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const [email, setEmail] = useState<ProcessedEmail | null>(null);
  const [loading, setLoading] = useState(true);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    if (id) {
      getEmailDetails(id)
        .then(setEmail)
        .catch(console.error)
        .finally(() => setLoading(false));
    }
  }, [id]);

  if (loading) {
    return <div className="max-w-7xl mx-auto px-4 py-12 text-center text-xs text-slate-500">Loading details...</div>;
  }

  if (!email) {
    return (
      <div className="max-w-7xl mx-auto px-4 py-12 text-center text-slate-500">
        <p className="text-sm">Email record not found.</p>
        <Link to="/inbox" className="text-xs text-indigo-600 mt-2 inline-block">Back to Inbox</Link>
      </div>
    );
  }

  const analysis = email.analysis;
  const chunks = email.retrieved_chunks || [];
  const generated = email.generated_response;

  const handleCopyResponse = () => {
    if (generated?.response) {
      navigator.clipboard.writeText(generated.response);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      {/* Back button & Title */}
      <div className="flex items-center justify-between">
        <div className="flex items-center space-x-3">
          <Link to="/inbox" className="p-1.5 border border-slate-200 rounded-lg text-slate-500 hover:bg-slate-50">
            <ArrowLeft className="w-4 h-4" />
          </Link>
          <div>
            <h1 className="text-xl font-bold text-slate-900 tracking-tight">{email.subject}</h1>
            <p className="text-xs text-slate-500">
              Message ID: <span className="font-mono">{email.message_id}</span> &bull; Thread ID:{' '}
              <span className="font-mono">{email.thread_id}</span>
            </p>
          </div>
        </div>

        <span
          className={`inline-flex items-center px-3 py-1 rounded-full text-xs font-semibold border ${
            email.status === 'draft_created'
              ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
              : email.status === 'review_required'
              ? 'bg-amber-50 text-amber-700 border-amber-200'
              : 'bg-blue-50 text-blue-700 border-blue-200'
          }`}
        >
          {email.status.replace('_', ' ')}
        </span>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left Column: Original Email & Extracted Understanding */}
        <div className="lg:col-span-5 space-y-6">
          {/* Original Email Card */}
          <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-5 space-y-3">
            <div className="flex items-center space-x-2 text-xs font-bold text-slate-700 uppercase tracking-wider">
              <Mail className="w-4 h-4 text-indigo-600" />
              <span>Original Customer Message</span>
            </div>

            <div className="bg-slate-50 p-3 rounded-lg text-xs space-y-1 text-slate-600">
              <div><span className="font-semibold text-slate-800">From:</span> {email.sender_name} &lt;{email.sender}&gt;</div>
              <div><span className="font-semibold text-slate-800">To:</span> {email.recipient}</div>
              <div><span className="font-semibold text-slate-800">Date:</span> {new Date(email.created_at).toLocaleString()}</div>
            </div>

            <div className="text-xs text-slate-800 whitespace-pre-wrap font-sans leading-relaxed bg-slate-50/50 p-4 rounded-xl border border-slate-100">
              {email.body}
            </div>
          </div>

          {/* AI Email Understanding */}
          <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-5 space-y-3">
            <div className="flex items-center space-x-2 text-xs font-bold text-slate-700 uppercase tracking-wider">
              <Sparkles className="w-4 h-4 text-purple-600" />
              <span>AI Intent & Question Extraction</span>
            </div>

            <div className="space-y-2 text-xs">
              <div className="flex items-center justify-between py-1 border-b border-slate-100">
                <span className="text-slate-500">Detected Intent:</span>
                <span className="font-semibold text-slate-900 bg-indigo-50 text-indigo-700 px-2 py-0.5 rounded">
                  {analysis?.intent || 'inquiry'}
                </span>
              </div>

              {analysis?.entities?.product && (
                <div className="flex items-center justify-between py-1 border-b border-slate-100">
                  <span className="text-slate-500">Product Mentioned:</span>
                  <span className="font-semibold text-slate-900">{analysis.entities.product}</span>
                </div>
              )}

              {analysis?.entities?.order_id && (
                <div className="flex items-center justify-between py-1 border-b border-slate-100">
                  <span className="text-slate-500">Order ID:</span>
                  <span className="font-mono text-slate-900">{analysis.entities.order_id}</span>
                </div>
              )}

              <div className="pt-2">
                <span className="text-slate-500 block mb-1">Identified Questions:</span>
                <ul className="space-y-1">
                  {(analysis?.all_questions || [email.subject]).map((q, idx) => (
                    <li key={idx} className="bg-slate-50 p-2 rounded text-slate-800 border border-slate-100 font-medium">
                      &bull; {q}
                    </li>
                  ))}
                </ul>
              </div>

              {analysis?.requires_human_review && (
                <div className="p-3 bg-amber-50 border border-amber-200 text-amber-800 rounded-lg flex items-start space-x-2">
                  <AlertTriangle className="w-4 h-4 shrink-0 text-amber-600 mt-0.5" />
                  <div>
                    <span className="font-semibold">Review Required:</span> {analysis.review_reason}
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>

        {/* Right Column: RAG Retrieved Chunks & Generated Draft */}
        <div className="lg:col-span-7 space-y-6">
          {/* Generated Response & Draft Card */}
          <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-6 space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center space-x-2 text-xs font-bold text-slate-700 uppercase tracking-wider">
                <FileText className="w-4 h-4 text-emerald-600" />
                <span>AI Generated Reply & Draft</span>
              </div>

              <div className="flex items-center space-x-2">
                <button
                  onClick={handleCopyResponse}
                  className="inline-flex items-center space-x-1 px-2.5 py-1 bg-white border border-slate-200 text-slate-600 rounded text-xs hover:bg-slate-50"
                >
                  {copied ? <Check className="w-3.5 h-3.5 text-emerald-600" /> : <Copy className="w-3.5 h-3.5" />}
                  <span>{copied ? 'Copied' : 'Copy'}</span>
                </button>
                <a
                  href="https://mail.google.com/mail/u/0/#drafts"
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center space-x-1 px-3 py-1 bg-indigo-600 text-white rounded text-xs font-semibold hover:bg-indigo-700"
                >
                  <span>Open in Gmail</span>
                  <ExternalLink className="w-3 h-3" />
                </a>
              </div>
            </div>

            <div className="bg-slate-50 p-4 rounded-xl border border-slate-200 text-xs text-slate-800 whitespace-pre-wrap leading-relaxed font-sans">
              {generated?.response || 'Response generation in progress...'}
            </div>

            {/* Source Citations */}
            {generated?.sources && generated.sources.length > 0 && (
              <div className="space-y-1.5 pt-2">
                <span className="text-xs font-semibold text-slate-700 flex items-center space-x-1">
                  <BookOpen className="w-3.5 h-3.5 text-indigo-600" />
                  <span>Cited Official Sources:</span>
                </span>
                <div className="flex flex-wrap gap-2">
                  {generated.sources.map((src, i) => (
                    <span key={i} className="px-2.5 py-1 bg-indigo-50 border border-indigo-200 text-indigo-800 rounded-lg text-xs font-medium">
                      {src.document} (Page {src.page})
                    </span>
                  ))}
                </div>
              </div>
            )}
          </div>

          {/* Retrieved Knowledge Base Evidence Chunks */}
          <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-6 space-y-4">
            <div className="flex items-center space-x-2 text-xs font-bold text-slate-700 uppercase tracking-wider">
              <Layers className="w-4 h-4 text-indigo-600" />
              <span>ChromaDB Semantic Search Chunks ({chunks.length} Retrieved)</span>
            </div>

            {chunks.length === 0 ? (
              <div className="text-xs text-slate-400 italic">No document chunks met the relevance threshold.</div>
            ) : (
              <div className="space-y-3">
                {chunks.map((chunk: any, i: number) => (
                  <div key={i} className="p-3 bg-slate-50 rounded-xl border border-slate-200 text-xs space-y-1.5">
                    <div className="flex items-center justify-between text-[11px]">
                      <span className="font-semibold text-slate-900">{chunk.source} &bull; Page {chunk.page}</span>
                      <span className="text-indigo-600 font-mono font-medium">
                        Score: {Math.round((chunk.score || 0) * 100)}%
                      </span>
                    </div>
                    <p className="text-slate-600 leading-relaxed font-sans line-clamp-3">
                      {chunk.text}
                    </p>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
