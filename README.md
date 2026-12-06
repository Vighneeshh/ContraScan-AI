# ContraScan AI 🔍📄

**Automated legal contract risk auditing with a structure-aware RAG pipeline and a FastMCP agent server.**

Drop a contract PDF into ContraScan AI. In the background, an async ingestion pipeline:
1. parses the PDF and records the exact page of every character,
2. splits it along legal clause boundaries with regex,
3. embeds each clause with `gemini-embedding-001`,
4. runs a structured JSON liability audit with `gemini-3.5-flash`.

You get a severity-ranked risk matrix and a streaming legal assistant that cites the exact section and page for every answer. An MCP server lets external AI agents query the same contracts.

**Live demo:** https://contrascan-ai.vercel.app
**API docs:** https://contrascan-api.onrender.com/docs

> The demo runs on free tiers. The first request after about 15 idle minutes can take 30–60 seconds while the backend wakes up. Please upload only sample contracts: the demo has no login.

---

## ✨ Features

- **Proactive risk audit matrix.** Flags `critical`, `high`, `medium` and `low` clause risks with the verbatim wording, the core issue and actionable advice. It also lists missing protective clauses, such as limitation of liability or force majeure.
- **Citation-backed streaming Q&A.** Answers stream over Server-Sent Events (SSE). They are based only on the top-3 most relevant clauses, each tagged `[Source: Page X - Section: Y]`.
- **Structure-aware chunking.** Detects `1.2 Heading`, `SECTION X`, `Article IV` and ALL-CAPS headers. A 1,500-character safety splitter keeps every chunk focused.
- **Exact page tracking.** A character-offset → page map built during extraction means every clause and sub-chunk keeps its true page number.
- **Agent-ready via FastMCP.** Exposes `list_contracts()` and `search_clauses(contract_id, query_text)` to Claude Desktop, Cursor and other MCP clients.

---

## 🏗️ Architecture

```mermaid
flowchart LR
    U[Browser] -->|REST + SSE| FE[React 19 frontend<br/>Vercel]
    FE -->|/api/*| BE[FastAPI backend<br/>Render]
    BE -->|embeddings + audit + chat| G[Google Gemini API]
    BE -->|aiomysql pool, TLS| DB[(MySQL / TiDB Cloud)]
    CD[Claude Desktop / Cursor] -->|stdio| MCP[mcp_server.py<br/>runs locally]
    MCP --> DB
    MCP --> G
```

### Ingestion pipeline (background task)
```
POST /api/upload ─► validate (.pdf + %PDF- magic bytes + 10 MB) ─► save ─► INSERT status='INDEXING'
        │
        └─► BackgroundTasks: index_contract()
               parse_pdf()          (in a worker thread)  → full_text + page_map
               chunk_by_clauses()   regex headings + 1,500-char splitter
               embed_texts()        batches of 10, 0.5 s pause (rate limits)
               analyze_contract_risks()  gemini-3.5-flash, enforced JSON schema
               UPDATE status='READY' (or 'FAILED')
```

### Chat pipeline
```
POST /api/chat ─► embed question ─► cosine similarity (NumPy) over this contract's clauses
              ─► top-3 clauses with page/section tags ─► gemini-3.5-flash stream
              ─► worker thread → asyncio.Queue → SSE `data: {"text": ...}` frames
```

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| Frontend | React 19, TypeScript, Tailwind CSS v4, Vite, Axios, `fetch` + `ReadableStream` for SSE, Lucide icons |
| Backend | FastAPI (async), Uvicorn, Pydantic, `BackgroundTasks`, `aiomysql` connection pool |
| AI | Unified `google-genai` SDK: `gemini-3.5-flash` (JSON-schema mode + streaming), `gemini-embedding-001` (3072-dim vectors) |
| Storage | MySQL 8/9 locally, TiDB Cloud (MySQL-compatible) in production. Vectors are stored as JSON next to the relational data. |
| Retrieval | NumPy cosine similarity, `find_top_k(k=3)` |
| Agents | FastMCP server (`mcp_server.py`) |
| Hosting | Vercel (frontend), Render (backend), TiDB Cloud Starter (database) |

---

## 📦 Project Structure

```text
ContraScan-AI/
├── backend/
│   ├── main.py              # FastAPI app: CORS (env-driven), /api/upload, /api/contracts, /api/contracts/{id}/analysis
│   ├── chat.py              # POST /api/chat: RAG retrieval + SSE streaming via a thread-safe asyncio.Queue
│   ├── database.py          # aiomysql pool, optional TLS (DB_SSL / DB_SSL_CA) for hosted MySQL
│   ├── mcp_server.py        # FastMCP tools: list_contracts, search_clauses
│   ├── schema.sql           # Tables: contracts, clauses, chat_messages
│   ├── requirements.txt     # Python dependencies (UTF-8)
│   ├── .env.example         # All configuration variables, documented
│   ├── test_key.py          # Checks the Gemini API key and model
│   ├── test_rag.py          # End-to-end indexer test on sample.pdf
│   ├── workers/
│   │   └── indexer.py       # Background pipeline: parse → chunk → embed → audit → READY/FAILED
│   └── lib/
│       ├── pdf_parser.py    # pdfplumber extraction + character-offset → page map
│       ├── chunker.py       # 4 legal heading regexes, 1,500-char splitter, binary-search page lookup
│       ├── gemini_client.py # Embeddings + risk audit with Pydantic-enforced response schema
│       └── similarity.py    # NumPy cosine similarity + top-k retrieval
├── frontend/
│   ├── src/
│   │   ├── App.tsx          # Dashboard: 4 s polling, race-safe contract selection, split workspace
│   │   ├── api.ts           # Axios client + shared types; API URL from VITE_API_URL
│   │   ├── UploadZone.tsx   # Drag-and-drop upload with .pdf + 10 MB checks
│   │   ├── ChatPanel.tsx    # SSE reader: streaming UTF-8 decoding, line buffering, error recovery
│   │   ├── RiskReport.tsx   # Severity-ranked risk cards + missing-clause badges
│   │   └── index.css        # Tailwind v4 + custom fade-in animation
│   ├── .env.example         # VITE_API_URL
│   └── vite.config.ts
├── DEPLOYMENT.md            # Step-by-step local setup + free hosting guide
└── README.md
```

---

## 🚀 Run Locally

**Requirements:** Python 3.12, Node.js 20+, MySQL 8 or 9, and a Gemini API key from [Google AI Studio](https://aistudio.google.com).

### 1. Database
```bash
mysql -u root -p -e "CREATE DATABASE IF NOT EXISTS contractscan;"
mysql -u root -p contractscan < backend/schema.sql
```

### 2. Backend
```bash
cd backend
python -m venv venv
venv\Scripts\activate          # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
copy .env.example .env         # macOS/Linux: cp .env.example .env  → then fill in GEMINI_API_KEY and DB_PASSWORD
python test_key.py             # should print: SUCCESS
python main.py                 # http://127.0.0.1:8000/docs
```

### 3. Frontend
```bash
cd frontend
npm install
npm run dev                    # http://localhost:5173
```

---

## ⚙️ Configuration

### Backend (`backend/.env`)
| Variable | Default | Purpose |
|---|---|---|
| `GEMINI_API_KEY` | (none) | Google AI Studio key (required) |
| `GEMINI_MODEL` | `gemini-3.5-flash` | Model for the risk audit and chat |
| `GEMINI_EMBEDDING_MODEL` | `gemini-embedding-001` | Embedding model |
| `DB_HOST` / `DB_PORT` | `localhost` / `3306` | MySQL server (TiDB Cloud uses port `4000`) |
| `DB_USER` / `DB_PASSWORD` | `root` / (empty) | MySQL credentials |
| `DB_NAME` | `contractscan` | Database name |
| `DB_SSL` | (empty) | `true` = TLS using the system's trusted CAs (TiDB Cloud) |
| `DB_SSL_CA` | (empty) | Path to a provider CA file, for TLS with a private CA (e.g. Aiven) |
| `ALLOWED_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Comma-separated frontend URLs allowed by CORS |

### Frontend (`frontend/.env`)
| Variable | Default | Purpose |
|---|---|---|
| `VITE_API_URL` | `http://localhost:8000/api` | Backend base URL. It is fixed at **build time**, so redeploy after changing it. |

> The Gemini key lives only on the backend. The browser never sees it.

---

## 🤖 MCP Server (Claude Desktop / Cursor)

`mcp_server.py` runs on your machine over stdio and reads the same database as the web app.

Add this to `%APPDATA%\Claude\claude_desktop_config.json` (on macOS: `~/Library/Application Support/Claude/claude_desktop_config.json`):
```json
{
  "mcpServers": {
    "contrascan": {
      "command": "C:\\path\\to\\ContraScan-AI\\backend\\venv\\Scripts\\python.exe",
      "args": ["C:\\path\\to\\ContraScan-AI\\backend\\mcp_server.py"]
    }
  }
}
```
Restart Claude Desktop and ask *"List my ContraScan contracts"* or *"Search contract &lt;id&gt; for termination clauses"*.

To query the **hosted** contracts, put the TiDB Cloud connection values (with `DB_SSL=true`) in your local `backend/.env`.

---

## ☁️ Deployment

The live demo uses free tiers: **Vercel** (frontend), **Render** (backend) and **TiDB Cloud Starter** (database). The full click-by-click guide is in **[DEPLOYMENT.md](DEPLOYMENT.md)**.

| Service | Key settings |
|---|---|
| TiDB Cloud | Create the `contractscan` database and run `schema.sql` in the SQL Editor |
| Render | Root `backend` · Build `pip install -r requirements.txt` · Start `uvicorn main:app --host 0.0.0.0 --port $PORT` · `PYTHON_VERSION=3.12.8` · DB vars + `DB_SSL=true` |
| Vercel | Root `frontend` · Preset Vite · `VITE_API_URL=https://<render-app>.onrender.com/api` |
| CORS | On Render, set `ALLOWED_ORIGINS` to the Vercel URL |

---

## 📝 Changelog (latest update)

**Correctness and robustness**
- **Non-blocking PDF parsing.** `parse_pdf()` now runs via `asyncio.to_thread`, so large PDFs no longer freeze polling or chat requests.
- **Enforced audit schema.** `analyze_contract_risks()` passes a Pydantic `response_schema` to Gemini and validates the result, so the output always matches the TypeScript `ClauseRisk` / `ContractAnalysis` interfaces.
- **Stronger upload validation.** The server checks the `%PDF-` magic bytes, not just the file extension, and deletes the saved file if the database insert fails.
- **Chunker fixes.** Sub-chunks created by the 1,500-char splitter now start at the correct offset and page. Page lookup uses binary search (`bisect`) over offsets sorted once.
- **Shared Gemini client.** `chat.py` reuses the client from `lib/gemini_client.py` instead of creating one per request.
- **SSE end-of-stream.** `[DONE]` now stops reading and cancels the stream reader correctly.

**Models and dependencies**
- **Model update.** Migrated from `gemini-2.5-flash` to `gemini-3.5-flash`, because 2.5 Flash is no longer available to new API users. The model is configurable via `GEMINI_MODEL`.
- **Dependency fixes.** `requirements.txt` was re-encoded from UTF-16 to UTF-8, `numpy` is pinned to a range, and `cryptography` was added (required for MySQL 8/9 `caching_sha2_password` auth).
- **Frontend dependencies.** Updated to clear `npm audit` vulnerabilities (axios, vite, postcss and others).

**Hosting readiness**
- **CORS from configuration.** Allowed origins come from the `ALLOWED_ORIGINS` environment variable.
- **TLS for hosted MySQL.** Supported via `DB_SSL=true` (TiDB Cloud) or `DB_SSL_CA` (CA file).
- **Single API base URL.** The frontend's API URL comes from `VITE_API_URL` and is shared by Axios and the SSE chat.
- **Docs.** Added `DEPLOYMENT.md`, plus `.env.example` files for both backend and frontend.

**UI**
- **Fade-in animation.** Defined `animate-fade-in` for Tailwind v4, which has no built-in class by that name.
- **Clearer contract rows.** Rows that are still processing or failed no longer look clickable, and show a tooltip.
- **Name.** The project is now consistently called **ContraScan AI**.

---

## 🧭 Design Decisions

- **MySQL + NumPy instead of a vector DB.** Search is always scoped to one contract (30–150 clauses), so in-memory cosine similarity takes milliseconds. It also needs no extra infrastructure. For cross-contract search at scale, the next step would be pgvector (HNSW) or Qdrant.
- **SSE instead of WebSockets.** Each chat turn is one request followed by a token stream. SSE over HTTP POST is stateless and needs no sticky sessions.
- **Clause-boundary chunking.** Keeping legal clauses whole preserves exceptions and qualifiers that fixed-size chunking would split apart.

## 🚧 Known Limitations & Roadmap
- Scanned (image-only) PDFs are marked **FAILED**. Next step: an OCR fallback using Tesseract or Gemini vision.
- Very large contracts. Next step: move to a distributed task queue (Celery/ARQ + Redis) and run a hierarchical map-reduce audit.
- No authentication yet. The public demo is for sample contracts only.
