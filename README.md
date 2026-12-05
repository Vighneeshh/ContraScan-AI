# ContraScan AI 🔍📄

ContraScan AI is an automated, local legal-compliance audit platform and interactive RAG (Retrieval-Augmented Generation) workspace. Built for corporate legal workflows, the application ingests multi-page PDFs, chunks and vectorizes legal clauses into a semantic map, runs a structured, severity-ranked liability audit on each contract, and establishes a character-by-character live streaming conversational assistant.

---

## 🛠️ Tech Stack & Systems Architecture

* **Frontend Workspace:** ReactJS (TypeScript), Tailwind CSS, Vite, Lucide Vector Components.
* **API Middleware Server:** FastAPI (Python), Uvicorn ASGI Server Wrapper, Pydantic Data Validations.
* **Vector Engine & Relational Storage:** MySQL Server (handling contract profiles, granular clause fragments, high-dimensional coordinate embeddings, and history records).
* **Intelligence Pipeline:** Google GenAI SDK (`google-genai` production engine).
    * `gemini-embedding-001` (High-dimensional semantic vector representations).
    * `gemini-3.5-flash` (Automated structural risk matrix classification and live stream chat completion engine).

---

## 📦 Directory Structure

```text
contrascan-ai/
├── backend/
│   ├── main.py                # FastAPI server application hub
│   ├── chat.py                # RAG chat router: top-3 clause retrieval + SSE token streaming
│   ├── database.py            # Async MySQL connection wrappers and query execution
│   ├── mcp_server.py          # FastMCP server exposing semantic contract search tools
│   ├── schema.sql             # MySQL database schema for contracts, clauses, and chat
│   ├── .env                   # Local configuration variables (Ignored by VCS)
│   ├── requirements.txt       # Python environment dependencies
│   ├── uploads/               # Local persistent cache for uploaded PDF files
│   ├── workers/
│   │   └── indexer.py         # Background PDF ingestion, embedding, and risk audit worker
│   └── lib/
│       ├── chunker.py         # Regex-based legal clause splitter and page offset mapper
│       ├── gemini_client.py   # Isolated SDK client module (embeddings and compliance audits)
│       ├── pdf_parser.py      # PDF text extraction and character-to-page mapping
│       └── similarity.py      # Cosine similarity and top-k semantic retrieval helpers
└── frontend/
    ├── src/
    │   ├── App.tsx            # Main interface layout grid logic
    │   ├── api.ts             # Axios client endpoints mapping
    │   ├── UploadZone.tsx     # Drag-and-drop PDF upload component
    │   ├── ChatPanel.tsx      # SSE stream decoder wrapper and visual terminal window
    │   └── RiskReport.tsx     # Dynamic vulnerability matrix and compliance analyzer cards
    ├── vite.config.ts         # Vite & Tailwind CSS v4 plugin configuration
    └── package.json           # Frontend scripts and component dependencies
```

---

## 🚀 Quick Start & Local Setup

### 1. Database Initialization (MySQL)
Create the `contractscan` database and run the schema script:
```bash
mysql -u root -p -e "CREATE DATABASE IF NOT EXISTS contractscan;"
mysql -u root -p contractscan < backend/schema.sql
```

### 2. Backend Setup (FastAPI + Gemini 3.5 Flash + FastMCP)
```bash
cd backend
python -m venv venv
venv\Scripts\activate        # On macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
copy .env.example .env       # Configure GEMINI_API_KEY and MySQL credentials
python main.py
```

### 3. Frontend Setup (React 19 + TypeScript + Tailwind v4)
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173` to upload contract PDFs, inspect automated clause-level risk audits, and chat with the streaming RAG assistant.
