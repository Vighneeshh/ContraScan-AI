# ContractScan AI 🔍📄

ContractScan AI is an automated, local legal-compliance audit platform and interactive RAG (Retrieval-Augmented Generation) workspace. Built for corporate legal workflows, the application ingests multi-page PDFs, chunks and vectorizes legal clauses into a semantic map, audits cross-document liabilities, and establishes a character-by-character live streaming conversational assistant.

---

## 🛠️ Tech Stack & Systems Architecture

* **Frontend Workspace:** ReactJS (TypeScript), Tailwind CSS, Vite, Lucide Vector Components.
* **API Middleware Server:** FastAPI (Python), Uvicorn ASGI Server Wrapper, Pydantic Data Validations.
* **Vector Engine & Relational Storage:** MySQL Server (handling contract profiles, granular clause fragments, high-dimensional coordinate embeddings, and history records).
* **Intelligence Pipeline:** Google GenAI SDK (`google-genai` production engine targeting the stable API layer).
    * `text-embedding-004` (High-dimensional semantic vector representations).
    * `gemini-1.5-flash` (Automated structural risk matrix classification and live stream chat completion engine).

---

## 📦 Directory Structure

```text
contractscan-ai/
├── backend/
│   ├── main.py                # FastAPI server application hub
│   ├── chat.py                # Unified legal chat streaming router (Google GenAI API v1)
│   ├── database.py            # Async MySQL connection wrappers and query execution
│   ├── .env                   # Local configuration variables (Ignored by VCS)
│   ├── requirements.txt       # Python environment dependencies
│   ├── uploads/               # Local persistent cache for uploaded PDF files
│   └── lib/
│       └── gemini_client.py   # Isolated SDK client module (embeddings and automated compliance audits)
└── frontend/
    ├── src/
    │   ├── App.tsx            # Main interface layout grid logic
    │   ├── api.ts             # Axios client endpoints mapping 
    │   ├── ChatPanel.tsx      # SSE stream decoder wrapper and visual terminal window
    │   └── RiskReport.tsx     # Dynamic vulnerability matrix and compliance analyzer cards
    ├── tailwind.config.js     # Tailwind design token configuration properties
    └── package.json           # Frontend scripts and component dependencies