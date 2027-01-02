import axios from 'axios';

const isLocalhost =
  typeof window !== 'undefined' &&
  (window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1');

const API_BASE =
  import.meta.env.VITE_BACKEND_URL ||
  import.meta.env.VITE_API_URL ||
  (isLocalhost ? '/api' : 'https://wpc-82bu.onrender.com/api');

export const AUTH_TOKEN_KEY = 'wpc_auth_token';

export const getAuthToken = (): string | null => {
  return typeof window !== 'undefined' ? localStorage.getItem(AUTH_TOKEN_KEY) : null;
};

export const setAuthToken = (token: string): void => {
  localStorage.setItem(AUTH_TOKEN_KEY, token);
};

export const clearAuthToken = (): void => {
  localStorage.removeItem(AUTH_TOKEN_KEY);
};

export const api = axios.create({
  baseURL: API_BASE,
  headers: {
    'Content-Type': 'application/json',
  },
});

api.interceptors.request.use((config) => {
  const token = getAuthToken();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error?.response?.status === 401 && typeof window !== 'undefined') {
      const isLoginRequest = error?.config?.url?.includes('/auth/login');
      if (!isLoginRequest) {
        clearAuthToken();
        if (window.location.pathname !== '/login') {
          window.location.href = '/login';
        }
      }
    }
    return Promise.reject(error);
  }
);

export interface SourceReference {
  document: string;
  page: number;
  score?: number;
  chunk_text?: string;
}

export interface EmailAnalysis {
  intent: string;
  primary_question: string;
  additional_questions: string[];
  all_questions: string[];
  entities: {
    product?: string;
    order_id?: string;
    purchase_age_days?: number;
    customer_name?: string;
  };
  requires_human_review: boolean;
  review_reason?: string;
  detected_urgency: string;
  confidence: number;
}

export interface ProcessedEmail {
  _id?: string;
  id?: string;
  message_id: string;
  thread_id?: string;
  internet_message_id?: string;
  sender: string;
  sender_name?: string;
  recipient: string;
  subject: string;
  body: string;
  snippet?: string;
  is_read?: boolean;
  is_answered?: boolean;
  analysis?: EmailAnalysis;
  retrieved_chunks?: any[];
  generated_response?: {
    subject: string;
    response: string;
    sources: SourceReference[];
    confidence: string;
    requires_human_review: boolean;
    review_reason?: string;
    unanswered_questions: string[];
  };
  generated_draft_id?: string;
  status: 'processing' | 'draft_created' | 'review_required' | 'processed' | 'sent' | 'failed';
  error_message?: string;
  processing_time_ms?: number;
  created_at: string;
  updated_at: string;
  sent_at?: string;
}

export interface DocumentItem {
  _id?: string;
  file_id: string;
  name: string;
  document_name?: string;
  source: string;
  mime_type: string;
  file_size?: number;
  total_pages: number;
  total_chunks: number;
  sync_status: 'synced' | 'indexing' | 'error' | 'modified';
  source_type: 'local' | 'drive';
  drive_file_id?: string;
  last_synced_at?: string;
  checksum?: string;
  error_message?: string;
}

export interface DraftItem {
  _id?: string;
  draft_id: string;
  message_id: string;
  thread_id?: string;
  recipient: string;
  subject: string;
  response_body: string;
  sources: SourceReference[];
  status: string;
  is_sent?: boolean;
  created_at: string;
  sent_at?: string;
}

export interface DashboardStats {
  total_emails_received: number;
  emails_processed: number;
  emails_sent?: number;
  drafts_generated: number;
  emails_requiring_review: number;
  failed_processing_jobs: number;
  knowledge_base_document_count: number;
  knowledge_base_chunk_count: number;
}

export interface AuthStatus {
  is_authenticated: boolean;
  email?: string;
  name?: string;
  picture?: string;
  connected_at?: string;
  scopes: string[];
  has_drive_access: boolean;
  has_gmail_access: boolean;
}

export interface SettingsData {
  llm_provider: string;
  claude_api_key_configured: boolean;
  claude_model: string;
  gemini_api_key_configured: boolean;
  gemini_model: string;
  gemini_embedding_model: string;
  openai_api_key_configured: boolean;
  openai_model: string;
  openai_embedding_model: string;
  google_oauth_configured: boolean;
  google_connected: boolean;
  google_connected_email?: string;
  google_drive_folder_id?: string;
  chunk_size: number;
  chunk_overlap: number;
  top_k: number;
  similarity_threshold: number;
  vector_store_type: string;
  vector_count: number;
  ai_tone: string;
}

// API functions
export const getDashboardStats = async (): Promise<DashboardStats> => {
  const { data } = await api.get('/dashboard/stats');
  return data;
};

export const getEmails = async (status?: string): Promise<{ emails: ProcessedEmail[]; count: number }> => {
  const { data } = await api.get('/gmail/emails', { params: { status } });
  return data;
};

export const getEmailDetails = async (messageId: string): Promise<ProcessedEmail> => {
  const { data } = await api.get(`/gmail/emails/${messageId}`);
  return data;
};

export const syncGmail = async (): Promise<any> => {
  const { data } = await api.post('/gmail/sync');
  return data;
};

export const getDocuments = async (): Promise<{ documents: DocumentItem[]; total: number; vector_count: number }> => {
  const { data } = await api.get('/knowledge-base/documents');
  return data;
};

export const syncKnowledgeBase = async (folderId?: string): Promise<any> => {
  const { data } = await api.post('/knowledge-base/sync', null, { params: { folder_id: folderId } });
  return data;
};

export const reindexDocument = async (fileId: string): Promise<any> => {
  const { data } = await api.post(`/knowledge-base/documents/${fileId}/reindex`);
  return data;
};

export const deleteDocument = async (fileId: string): Promise<any> => {
  const { data } = await api.delete(`/knowledge-base/documents/${fileId}`);
  return data;
};

export const getDrafts = async (): Promise<{ drafts: DraftItem[]; count: number }> => {
  const { data } = await api.get('/drafts');
  return data;
};

export const regenerateDraft = async (draftId: string): Promise<any> => {
  const { data } = await api.post(`/drafts/${draftId}/regenerate`);
  return data;
};

export const updateDraft = async (
  draftId: string,
  payload: { response_body: string; subject?: string }
): Promise<{ success: boolean; draft: DraftItem }> => {
  const { data } = await api.put(`/drafts/${draftId}`, payload);
  return data;
};

export const sendDraft = async (draftId: string): Promise<any> => {
  const { data } = await api.post(`/drafts/${draftId}/send`);
  return data;
};

export const markEmailRead = async (messageId: string): Promise<any> => {
  const { data } = await api.post(`/gmail/emails/${messageId}/read`);
  return data;
};

export const loginWithPassword = async (password: string): Promise<{ access_token: string; token_type: string }> => {
  const { data } = await api.post('/auth/login', { password });
  setAuthToken(data.access_token);
  return data;
};

export const verifySession = async (): Promise<{ authenticated: boolean }> => {
  const { data } = await api.get('/auth/verify');
  return data;
};

export const requestPasswordReset = async (): Promise<{ success: boolean; message: string }> => {
  const { data } = await api.post('/auth/forgot-password');
  return data;
};

export const resetPasswordWithOtp = async (
  otp: string,
  newPassword: string
): Promise<{ success: boolean; message: string }> => {
  const { data } = await api.post('/auth/reset-password', { otp, new_password: newPassword });
  return data;
};

export const getAuthStatus = async (): Promise<AuthStatus> => {
  const { data } = await api.get('/auth/status');
  return data;
};

export const getGoogleAuthUrl = async (): Promise<{ auth_url: string }> => {
  const { data } = await api.post('/auth/google');
  return data;
};

export const disconnectGoogle = async (): Promise<any> => {
  const { data } = await api.post('/auth/disconnect');
  return data;
};

export const getSettings = async (): Promise<SettingsData> => {
  const { data } = await api.get('/settings');
  return data;
};

export const updateSettings = async (settings: Partial<SettingsData> & { gemini_api_key?: string; openai_api_key?: string }): Promise<SettingsData> => {
  const { data } = await api.put('/settings', settings);
  return data;
};

export const simulateIncomingEmail = async (payload: {
  subject: string;
  body: string;
  sender: string;
  sender_name?: string;
  auto_create_draft?: boolean;
}): Promise<any> => {
  const msgId = `sim_${Date.now()}_${Math.random().toString(36).substring(2, 7)}`;
  const { data } = await api.post('/assistant/process-email', {
    message_id: msgId,
    subject: payload.subject,
    body: payload.body,
    sender: payload.sender,
    sender_name: payload.sender_name,
    recipient: 'wpocdemointernal@gmail.com',
    auto_create_draft: payload.auto_create_draft ?? true
  });
  return data;
};

export const getHistoryLogs = async (): Promise<{ logs: any[]; count: number }> => {
  const { data } = await api.get('/history');
  return data;
};
