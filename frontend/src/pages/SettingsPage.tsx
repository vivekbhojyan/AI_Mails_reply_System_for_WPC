import React, { useEffect, useState } from 'react';
import { 
  CheckCircle2, 
  AlertCircle, 
  Key, 
  Sliders
} from 'lucide-react';
import { getSettings, updateSettings, disconnectGoogle, getGoogleAuthUrl, SettingsData } from '../services/api';

export const SettingsPage: React.FC = () => {
  const [settings, setSettings] = useState<SettingsData | null>(null);
  const [loading, setLoading] = useState(true);
  const [claudeKeyInput, setClaudeKeyInput] = useState('');
  const [claudeModelInput, setClaudeModelInput] = useState('claude-sonnet-4-5');
  const [geminiKeyInput, setGeminiKeyInput] = useState('');
  const [chunkSize, setChunkSize] = useState(800);
  const [chunkOverlap, setChunkOverlap] = useState(150);
  const [topK, setTopK] = useState(4);
  const [threshold, setThreshold] = useState(0.65);
  const [driveFolderId, setDriveFolderId] = useState('');
  const [message, setMessage] = useState<string | null>(null);

  const loadSettings = async () => {
    try {
      setLoading(true);
      const data = await getSettings();
      setSettings(data);
      setClaudeModelInput(data.claude_model || 'claude-sonnet-4-5');
      setChunkSize(data.chunk_size);
      setChunkOverlap(data.chunk_overlap);
      setTopK(data.top_k);
      setThreshold(data.similarity_threshold);
      setDriveFolderId(data.google_drive_folder_id || '');
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadSettings();
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const payload: any = {
        llm_provider: 'claude',
        claude_model: claudeModelInput,
        chunk_size: chunkSize,
        chunk_overlap: chunkOverlap,
        top_k: topK,
        similarity_threshold: threshold,
        google_drive_folder_id: driveFolderId || undefined
      };
      if (claudeKeyInput.trim()) {
        payload.anthropic_api_key = claudeKeyInput.trim();
      }
      if (geminiKeyInput.trim()) {
        payload.gemini_api_key = geminiKeyInput.trim();
      }
      const updated = await updateSettings(payload);
      setSettings(updated);
      setClaudeKeyInput('');
      setGeminiKeyInput('');
      setMessage('Settings updated successfully.');
      setTimeout(() => setMessage(null), 3000);
    } catch (err: any) {
      setMessage('Failed to update settings.');
    }
  };

  const handleConnectGoogle = async () => {
    try {
      const { auth_url } = await getGoogleAuthUrl();
      window.location.href = auth_url;
    } catch (e) {
      alert('Could not start Google OAuth flow. Please check Google credentials in .env.');
    }
  };

  const handleDisconnectGoogle = async () => {
    if (!confirm('Disconnect current Google Account?')) return;
    try {
      await disconnectGoogle();
      await loadSettings();
    } catch (e) {
      console.error(e);
    }
  };

  if (loading) {
    return <div className="max-w-7xl mx-auto px-4 py-12 text-center text-xs text-slate-500">Loading settings...</div>;
  }

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-slate-900 tracking-tight">System & Integration Settings</h1>
        <p className="text-sm text-slate-500 mt-1">
          Configure Google OAuth, Claude &amp; Gemini models, and ChromaDB RAG chunking parameters
        </p>
      </div>

      {message && (
        <div className="p-3 bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs rounded-xl flex items-center justify-between">
          <span>{message}</span>
          <button onClick={() => setMessage(null)} className="text-emerald-400 hover:text-emerald-600">&times;</button>
        </div>
      )}

      {/* 1. Google OAuth Card */}
      <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-6 space-y-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-3">
            <div className="w-10 h-10 rounded-xl bg-blue-50 text-blue-600 flex items-center justify-center">
              <svg className="w-5 h-5" viewBox="0 0 24 24">
                <path
                  fill="currentColor"
                  d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"
                />
                <path
                  fill="currentColor"
                  d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"
                />
                <path
                  fill="currentColor"
                  d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.06H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.94l2.85-2.22.81-.63z"
                />
                <path
                  fill="currentColor"
                  d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.06l3.66 2.84c.87-2.6 3.3-4.52 6.16-4.52z"
                />
              </svg>
            </div>
            <div>
              <h2 className="text-base font-semibold text-slate-900">Google OAuth 2.0 Connection</h2>
              <p className="text-xs text-slate-500">Authorizes Gmail Inbox monitoring and Google Drive PDF sync</p>
            </div>
          </div>

          <div>
            {settings?.google_connected ? (
              <span className="inline-flex items-center space-x-1.5 px-3 py-1 bg-emerald-50 text-emerald-700 border border-emerald-200 text-xs rounded-full font-medium">
                <CheckCircle2 className="w-3.5 h-3.5" />
                <span>Connected</span>
              </span>
            ) : (
              <span className="inline-flex items-center space-x-1.5 px-3 py-1 bg-amber-50 text-amber-700 border border-amber-200 text-xs rounded-full font-medium">
                <AlertCircle className="w-3.5 h-3.5" />
                <span>Not Connected</span>
              </span>
            )}
          </div>
        </div>

        <div className="bg-slate-50 p-4 rounded-xl text-xs space-y-2 border border-slate-100">
          <div className="flex items-center justify-between">
            <span className="text-slate-500">Connected Account:</span>
            <span className="font-semibold text-slate-800">{settings?.google_connected_email || 'None'}</span>
          </div>
          <div className="flex items-center justify-between">
            <span className="text-slate-500">Google Drive Folder ID:</span>
            <span className="font-mono text-slate-800">{settings?.google_drive_folder_id || 'Default / Root'}</span>
          </div>
          <div className="flex items-center justify-between">
            <span className="text-slate-500">OAuth Credentials Status:</span>
            <span className={settings?.google_oauth_configured ? 'text-emerald-600 font-medium' : 'text-slate-500'}>
              {settings?.google_oauth_configured ? 'Configured in backend .env' : 'Pending configuration'}
            </span>
          </div>
        </div>

        <div className="pt-2 border-t border-slate-100 space-y-2">
          <label className="block text-xs font-medium text-slate-700">
            Google Drive Knowledge Base Folder Link or ID
          </label>
          <div className="flex flex-col sm:flex-row gap-2">
            <input
              type="text"
              placeholder="https://drive.google.com/drive/folders/... or Folder ID"
              value={driveFolderId}
              onChange={(e) => setDriveFolderId(e.target.value)}
              className="flex-1 px-3 py-2 border border-slate-300 rounded-lg text-xs font-mono focus:ring-2 focus:ring-indigo-500"
            />
            <button
              type="button"
              onClick={handleSave}
              className="px-4 py-2 bg-slate-800 hover:bg-slate-900 text-white text-xs font-semibold rounded-lg transition-colors shrink-0"
            >
              Update Drive Link
            </button>
          </div>
          <p className="text-[11px] text-slate-400">
            Paste the full Google Drive folder URL or just the folder ID. Syncing will pull PDFs from this folder.
          </p>
        </div>

        <div className="flex items-center justify-end space-x-3">
          {settings?.google_connected ? (
            <button
              type="button"
              onClick={handleDisconnectGoogle}
              className="px-4 py-2 border border-rose-200 text-rose-600 hover:bg-rose-50 text-xs font-semibold rounded-lg transition-colors"
            >
              Disconnect Google Account
            </button>
          ) : (
            <button
              type="button"
              onClick={handleConnectGoogle}
              className="px-4 py-2 bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-semibold rounded-lg shadow-sm transition-colors"
            >
              Connect with Google
            </button>
          )}
        </div>
      </div>

      {/* 2. Claude (Anthropic) API Configuration Card */}
      <form onSubmit={handleSave} className="space-y-6">
        <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-6 space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <div className="w-10 h-10 rounded-xl bg-violet-50 text-violet-600 flex items-center justify-center">
                <Key className="w-5 h-5" />
              </div>
              <div>
                <h2 className="text-base font-semibold text-slate-900">Claude (Anthropic) — Primary LLM</h2>
                <p className="text-xs text-slate-500">Powers email understanding and response drafting</p>
              </div>
            </div>
            <a
              href="https://console.anthropic.com/settings/keys"
              target="_blank"
              rel="noreferrer"
              className="text-xs font-medium text-indigo-600 hover:text-indigo-800 underline"
            >
              Get API Key &rarr;
            </a>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">
                Anthropic API Key {settings?.claude_api_key_configured && <span className="text-emerald-600">(Configured)</span>}
              </label>
              <input
                type="password"
                placeholder={settings?.claude_api_key_configured ? '••••••••••••••••' : 'sk-ant-...'}
                value={claudeKeyInput}
                onChange={(e) => setClaudeKeyInput(e.target.value)}
                className="w-full px-3 py-2 border border-slate-300 rounded-lg text-xs font-mono focus:ring-2 focus:ring-indigo-500"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Claude Model</label>
              <select
                value={claudeModelInput}
                onChange={(e) => setClaudeModelInput(e.target.value)}
                className="w-full px-3 py-2 border border-slate-300 rounded-lg text-xs bg-white focus:ring-2 focus:ring-indigo-500"
              >
                <option value="claude-sonnet-4-5">claude-sonnet-4-5 (Recommended)</option>
                <option value="claude-opus-4-5">claude-opus-4-5 (Most Capable)</option>
                <option value="claude-haiku-3-5">claude-haiku-3-5 (Fastest)</option>
                <option value="claude-3-5-sonnet-20241022">claude-3-5-sonnet-20241022</option>
              </select>
            </div>
          </div>
        </div>

        {/* 2b. Google Gemini — Embeddings only */}
        <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-6 space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <div className="w-10 h-10 rounded-xl bg-emerald-50 text-emerald-600 flex items-center justify-center">
                <Key className="w-5 h-5" />
              </div>
              <div>
                <h2 className="text-base font-semibold text-slate-900">Google Gemini — Embeddings Only</h2>
                <p className="text-xs text-slate-500">Used for ChromaDB vector embeddings (gemini-embedding-001). Do not change.</p>
              </div>
            </div>
            <a
              href="https://aistudio.google.com/apikey"
              target="_blank"
              rel="noreferrer"
              className="text-xs font-medium text-indigo-600 hover:text-indigo-800 underline"
            >
              Get Free API Key &rarr;
            </a>
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">
              Gemini API Key {settings?.gemini_api_key_configured && <span className="text-emerald-600">(Configured)</span>}
            </label>
            <input
              type="password"
              placeholder={settings?.gemini_api_key_configured ? '••••••••••••••••' : 'AIzaSy...'}
              value={geminiKeyInput}
              onChange={(e) => setGeminiKeyInput(e.target.value)}
              className="w-full px-3 py-2 border border-slate-300 rounded-lg text-xs font-mono focus:ring-2 focus:ring-indigo-500"
            />
          </div>
        </div>

        {/* 3. RAG & ChromaDB Settings */}
        <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-6 space-y-4">
          <div className="flex items-center space-x-3">
            <div className="w-10 h-10 rounded-xl bg-purple-50 text-purple-600 flex items-center justify-center">
              <Sliders className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-base font-semibold text-slate-900">RAG Chunking & Retrieval Parameters</h2>
              <p className="text-xs text-slate-500">Fine-tune text splitting and ChromaDB vector relevance</p>
            </div>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Chunk Size (chars)</label>
              <input
                type="number"
                value={chunkSize}
                onChange={(e) => setChunkSize(Number(e.target.value))}
                className="w-full px-3 py-2 border border-slate-300 rounded-lg text-xs focus:ring-2 focus:ring-indigo-500"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Chunk Overlap</label>
              <input
                type="number"
                value={chunkOverlap}
                onChange={(e) => setChunkOverlap(Number(e.target.value))}
                className="w-full px-3 py-2 border border-slate-300 rounded-lg text-xs focus:ring-2 focus:ring-indigo-500"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Top-K Chunks</label>
              <input
                type="number"
                value={topK}
                onChange={(e) => setTopK(Number(e.target.value))}
                className="w-full px-3 py-2 border border-slate-300 rounded-lg text-xs focus:ring-2 focus:ring-indigo-500"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Similarity Threshold</label>
              <input
                type="number"
                step="0.05"
                value={threshold}
                onChange={(e) => setThreshold(Number(e.target.value))}
                className="w-full px-3 py-2 border border-slate-300 rounded-lg text-xs focus:ring-2 focus:ring-indigo-500"
              />
            </div>
          </div>
        </div>

        <div className="flex justify-end">
          <button
            type="submit"
            className="px-6 py-2.5 bg-indigo-600 hover:bg-indigo-700 text-white rounded-xl text-xs font-semibold shadow-sm transition-all"
          >
            Save All Settings
          </button>
        </div>
      </form>
    </div>
  );
};
