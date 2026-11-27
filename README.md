# TechNova AI - Gmail Assistant with Google Drive PDF Knowledge Base (RAG)

An enterprise-grade, full-stack AI Gmail Assistant that monitors incoming customer emails, identifies questions and intent, performs semantic search over official company PDF documents in Google Drive using Retrieval-Augmented Generation (RAG), synthesizes grounded, context-aware email responses with exact page-level citations, and automatically creates reply drafts in the original Gmail conversation thread for human approval.

> **Safety Policy**: The application **never** sends emails automatically. AI-generated responses are saved as Gmail Drafts for human review, editing, and manual sending.

---

## 🚀 Key Capabilities

- **Google OAuth 2.0 Integration**: Secure Google authentication with minimal required scopes (`gmail.readonly`, `gmail.compose`, `gmail.modify`, `drive.readonly`).
- **Google Drive Knowledge Base**: Incremental synchronization of PDF documents, checksum change detection, automatic vector updates for modified PDFs, and vector removal for deleted files.
- **Advanced PDF Ingestion**: PyMuPDF page-level extraction, text normalization, and chunking with LangChain's `RecursiveCharacterTextSplitter` (800 chars, 150 overlap).
- **Persistent ChromaDB Vector Store**: High-dimensional vector search with cosine distance, configurable Top-K, MMR (Maximal Marginal Relevance) retrieval, and relevance thresholding.
- **Email Understanding Engine**: Structured extraction of primary and secondary questions, intent classification, entity detection (products, order numbers, purchase age), and prompt injection defense.
- **Grounded AI Response Generation**: Strict system prompt enforcing zero hallucinations, policy citation (exact document and page numbers), professional tone, and human review escalation.
- **Gmail Draft API Integration**: In-reply-to MIME message construction linked to the original conversation thread ID via Gmail API (`users.drafts.create`).
- **Dual Database Architecture**: MongoDB collections (`users`, `connected_accounts`, `documents`, `processed_emails`, `generated_drafts`, `processing_logs`, `sync_history`, `application_settings`) with an automatic, zero-dependency persistent JSON fallback for offline environments.
- **Interactive React Dashboard**: Modern SaaS interface featuring real-time KPI metrics, Gmail inbox monitoring, knowledge base manager with sync controls, detailed RAG inspection view, and draft management.
- **Optional n8n Orchestration**: Ready-to-import n8n workflow template (`n8n/workflows/gmail_assistant_workflow.json`) for automated background execution.

---

## 🛠️ Technology Stack

| Layer | Technologies |
|---|---|
| **Frontend** | React 18, TypeScript, Vite, Tailwind CSS, Lucide React, Axios, React Router v7 |
| **Backend** | Python 3.11, FastAPI, Pydantic v2, Uvicorn |
| **AI & RAG** | LangChain, OpenAI GPT (gpt-4o-mini / gpt-4o), OpenAI text-embedding-3-small, ChromaDB, PyMuPDF |
| **Integrations** | Gmail API v1, Google Drive API v3, Google OAuth 2.0 |
| **Databases** | MongoDB (Motor / PyMongo) & Persistent ChromaDB |
| **Orchestration** | Optional n8n Workflow Automation |
| **Testing** | Pytest, Pytest-Asyncio (12 automated verification scenarios) |

---

## 📁 Project Architecture

```
internship1/
├── backend/
│   ├── app/
│   │   ├── api/                  # Modular FastAPI REST route handlers
│   │   │   ├── auth_routes.py
│   │   │   ├── gmail_routes.py
│   │   │   ├── knowledge_base_routes.py
│   │   │   ├── rag_routes.py
│   │   │   ├── assistant_routes.py
│   │   │   ├── draft_routes.py
│   │   │   ├── history_routes.py
│   │   │   ├── dashboard_routes.py
│   │   │   └── settings_routes.py
│   │   ├── core/                 # Settings and resilient MongoDB database client
│   │   │   ├── config.py
│   │   │   └── database.py
│   │   ├── schemas/              # Pydantic v2 validation models
│   │   ├── services/             # Core business logic services
│   │   │   ├── pdf_processor.py
│   │   │   ├── embedding_service.py
│   │   │   ├── vector_store.py
│   │   │   ├── rag_pipeline.py
│   │   │   ├── email_analyzer.py
│   │   │   ├── response_generator.py
│   │   │   ├── gmail_service.py
│   │   │   ├── drive_service.py
│   │   │   ├── draft_service.py
│   │   │   └── assistant_service.py
│   │   ├── scripts/
│   │   │   └── generate_demo_pdfs.py  # Generates the 7 TechNova demo PDFs
│   │   └── main.py               # FastAPI application & startup lifespan
│   ├── data/
│   │   ├── knowledge_base_demo/  # Official 7 demo PDF documents
│   │   ├── chroma/               # Persistent ChromaDB vector store
│   │   └── db/                   # Resilient database store
│   ├── tests/
│   │   └── test_all_scenarios.py # 12 automated verification tests
│   ├── requirements.txt
│   └── Dockerfile
│
├── frontend/
│   ├── src/
│   │   ├── components/           # Navbar, SimulateEmailModal
│   │   ├── pages/                # Dashboard, Inbox, KB, Drafts, EmailDetails, History, Settings, Login
│   │   ├── services/api.ts       # Typed Axios API client
│   │   ├── App.tsx
│   │   └── main.tsx
│   ├── package.json
│   ├── vite.config.ts
│   └── tailwind.config.js
│
├── n8n/
│   ├── workflows/
│   │   └── gmail_assistant_workflow.json
│   └── README.md
│
├── docker-compose.yml
├── .env.example
├── .gitignore
└── README.md
```

---

## ⚙️ Quick Start Guide

### 1. Prerequisites
- Python 3.11+
- Node.js v18+ & npm
- (Optional) Docker & Docker Compose for containerized deployment

### 2. Configure Environment Variables
Copy `.env.example` to `backend/.env`:

```bash
cp .env.example backend/.env
```

Fill in your API credentials:
```env
OPENAI_API_KEY=your_openai_api_key_here
GOOGLE_CLIENT_ID=your_google_client_id.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=your_google_client_secret
GOOGLE_REDIRECT_URI=http://localhost:8000/api/auth/google/callback
MONGODB_URI=mongodb://localhost:27017
```

### 3. Start Backend Server
```bash
cd backend
# Create virtual environment & install requirements
uv venv .venv
.venv\Scripts\activate        # On Windows (or source .venv/bin/activate on Linux/Mac)
pip install -r requirements.txt

# Start FastAPI server
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
The backend starts at `http://localhost:8000`. Swagger documentation is available at `http://localhost:8000/docs`.

### 4. Start Frontend Client
```bash
cd frontend
npm install
npm run dev
```
The frontend is live at `http://localhost:5173`.

---

## 🧪 Automated Test Suite (12 Scenarios)

The test suite validates every functional requirement end-to-end:

```bash
cd backend
.venv\Scripts\pytest.exe tests/test_all_scenarios.py -v
```

### Test Scenarios Covered:
1. **`test_01_refund_within_10_days`**: Customer asks about refund within 10 days of delivery -> Retrieves `02_Refund_Return_Policy.pdf` (Page 1) and confirms full refund eligibility conditions.
2. **`test_02_product_pricing`**: Customer asks for hardware prices -> Retrieves `04_Product_Catalog.pdf` and outputs official price ($1,199.00 for NovaBook Air 14).
3. **`test_03_warranty_coverage`**: Customer asks about display defect coverage -> Retrieves `05_Warranty_Guidelines.pdf` (1-year manufacturer warranty).
4. **`test_04_delivery_tracking`**: Customer asks for order tracking -> Retrieves `03_Shipping_Delivery_Guidelines.pdf` and tracking portal.
5. **`test_05_unrelated_question`**: Customer asks out-of-domain question (recipe) -> No hallucination; states knowledge base has insufficient data.
6. **`test_06_multiple_questions`**: Customer asks multiple questions in one email -> Identifies and addresses each question with multi-source evidence.
7. **`test_07_prevent_duplicate_processing`**: Re-submitting an existing email -> Prevents duplicate processing and duplicate drafts.
8. **`test_08_pdf_modified_reindexing`**: Modifying a PDF -> Incremental sync detects checksum change and updates chunks.
9. **`test_09_pdf_deleted_removes_vectors`**: Deleting a PDF -> Purges vectors from ChromaDB.
10. **`test_10_auth_failure_handling`**: Handles unauthenticated state with clean error reporting.
11. **`test_11_prompt_injection_safety`**: Detects prompt injection attempts (e.g. "ignore previous instructions") -> Treats as untrusted input and routes for human review.
12. **`test_12_no_supporting_source_requires_review`**: Missing supporting source -> Flags `requires_human_review: true`.

---

## 🐳 Docker Deployment

To launch the complete stack with persistent MongoDB and ChromaDB volumes:

```bash
docker compose up -d --build
```
- Frontend: `http://localhost:5173`
- Backend API: `http://localhost:8000`
- MongoDB: `localhost:27017`
- ChromaDB volume: `chroma_data`

---

## 🔒 Security Best Practices
- OAuth 2.0 tokens are encrypted and stored server-side; tokens are never exposed to the frontend.
- Strict prompt injection filtering treats email bodies as untrusted data.
- Gmail Draft creation associates with the original thread ID while preserving manual control over sending.
- Secret credentials are loaded exclusively through environment variables.
