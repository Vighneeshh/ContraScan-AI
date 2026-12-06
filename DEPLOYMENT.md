# ContraScan AI — Setup & Hosting Guide

Two parts: **Part A** runs everything on your own computer (do this first).
**Part B** puts it online for free: MySQL-compatible database on **TiDB Cloud Starter**, backend on **Render**, frontend on **Vercel**.

```
Browser ──► Vercel (React frontend) ──► Render (FastAPI backend) ──► TiDB Cloud (MySQL)
                                                  │
                                                  └──► Google Gemini API
Claude Desktop ──► mcp_server.py (runs on YOUR computer) ──► TiDB Cloud / local MySQL
```

---

## Part A — Run it locally

### A1. Install the tools (once)
- **Python 3.12**: python.org (tick "Add Python to PATH")
- **Node.js 20+ (LTS)**: nodejs.org
- **MySQL 8 or 9**: dev.mysql.com/downloads/installer (remember the root password)
- **Git**: git-scm.com

### A2. Get a Gemini API key
1. Go to **aistudio.google.com**, then **Get API key**, then **Create API key**.
2. Copy the key. Never put it in frontend code or commit it to Git.

### A3. Create the database
```powershell
mysql -u root -p -e "CREATE DATABASE IF NOT EXISTS contractscan;"
```
```powershell
Get-Content E:\ContraScan-AI-main\backend\schema.sql | mysql -u root -p contractscan
```

### A4. Configure and start the backend
```powershell
cd E:\ContraScan-AI-main\backend
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
notepad .env
```
In `.env`, set `GEMINI_API_KEY` and `DB_PASSWORD`. Leave `DB_SSL` and `DB_SSL_CA` empty for local MySQL.

```powershell
python test_key.py
python main.py
```
The API runs at http://127.0.0.1:8000. Open http://127.0.0.1:8000/docs to check it.

### A5. Start the frontend (new terminal)
```powershell
cd E:\ContraScan-AI-main\frontend
npm install
npm run dev
```
Open http://localhost:5173, upload a PDF, wait for **Ready**, then click the contract.

### A6. (Optional) Connect the MCP server to Claude Desktop
Edit `%APPDATA%\Claude\claude_desktop_config.json`:
```json
{
  "mcpServers": {
    "contrascan": {
      "command": "E:\\ContraScan-AI-main\\backend\\venv\\Scripts\\python.exe",
      "args": ["E:\\ContraScan-AI-main\\backend\\mcp_server.py"]
    }
  }
}
```
Restart Claude Desktop, then ask: "List my ContraScan contracts".

---

## Part B — Host it online (free tiers)

### B1. Push the code to GitHub
1. Check that `backend/.env`, `backend/uploads/*.pdf` and `node_modules` are **not** included.
   The `.gitignore` files handle this. Consider deleting `backend/sample.pdf` if it is a real contract.
2. Create an empty repository on github.com (no README), then:
```powershell
cd E:\ContraScan-AI-main
git init
git add .
git status
```
Check the `git status` list. There must be **no `.env`** in it. Then:
```powershell
git commit -m "Initial commit"
git branch -M main
git remote add origin https://github.com/<your-username>/ContraScan-AI.git
git push -u origin main
```

### B2. Create the database on TiDB Cloud (free)
> Aiven no longer offers a free MySQL plan on new accounts (cheapest is a paid tier). TiDB Cloud Starter is free and MySQL-compatible.

1. Sign up at **tidbcloud.com**, then **Create Resource**, choose **Starter (Free)**, AWS, and the region closest to you.
   If a spending limit is shown, keep it at **$0**.
2. Open the cluster, then **Connect**, with **Public** and **General**. Click **Generate Password** and note the
   **HOST**, **PORT** (`4000`), **USERNAME** (e.g. `3xYz12AbC.root`, with the prefix) and **PASSWORD**.
3. Open **SQL Editor** and run:
   ```sql
   CREATE DATABASE IF NOT EXISTS contractscan;
   USE contractscan;
   ```
   Then paste the whole of `backend/schema.sql` and run it. `SHOW TABLES;` must list `chat_messages`, `clauses` and `contracts`.

### B3. Deploy the backend on Render
1. Sign up at **render.com** with GitHub, then **New**, then **Web Service**, and pick your repo.
2. Settings:
   | Field | Value |
   |---|---|
   | Root Directory | `backend` |
   | Runtime | Python 3 |
   | Build Command | `pip install -r requirements.txt` |
   | Start Command | `uvicorn main:app --host 0.0.0.0 --port $PORT` |
   | Instance Type | Free |
3. **Environment**, then **Add Environment Variable**. Paste the **real values**, not the descriptions:
   | Key | Value |
   |---|---|
   | `PYTHON_VERSION` | `3.12.8` |
   | `GEMINI_API_KEY` | your key |
   | `GEMINI_MODEL` | `gemini-3.5-flash` |
   | `GEMINI_EMBEDDING_MODEL` | `gemini-embedding-001` |
   | `DB_HOST` | TiDB host, e.g. `gateway01.ap-southeast-1.prod.aws.tidbcloud.com` |
   | `DB_PORT` | `4000` |
   | `DB_USER` | TiDB username with prefix |
   | `DB_PASSWORD` | TiDB password |
   | `DB_NAME` | `contractscan` |
   | `DB_SSL` | `true` |
   | `ALLOWED_ORIGINS` | `http://localhost:5173` (you update this in B5) |
4. Click **Deploy**. When it is live, check `https://<your-service>.onrender.com/api/contracts`. It must return `[]`.

### B4. Deploy the frontend on Vercel
1. Sign up at **vercel.com** with GitHub, then **Add New**, then **Project**, and import the repo.
2. **Root Directory**: `frontend`. Framework preset: **Vite**. (Build `npm run build`, output `dist`, both auto-detected.)
3. **Environment Variables**: `VITE_API_URL` = `https://<your-service>.onrender.com/api`
4. Click **Deploy**. You get a URL like `https://contrascan-ai.vercel.app`.

### B5. Connect the two (CORS)
Back in Render, under **Environment**, set:
```
ALLOWED_ORIGINS=https://contrascan-ai.vercel.app,http://localhost:5173
```
Save. Render redeploys. Open the Vercel URL and upload a PDF.

---

## Things to know about the free hosting

- **Render free tier sleeps** after about 15 minutes with no traffic. The first request afterwards takes about 30–60 seconds. Open the site a minute before a demo.
- **Uploaded PDFs on Render are temporary.** The disk is wiped on restart. This is fine: the PDF is only needed while indexing, and the clauses, vectors and analysis are kept in MySQL.
- **The Gemini free tier has rate limits.** That is why indexing uses batches of 10 with a 0.5s pause.
- **The API key lives only in Render's environment variables.** The browser never sees it.
- **The MCP server is not hosted.** It runs on your computer, launched by Claude Desktop. To point it at the hosted database, put the TiDB values (and `DB_SSL=true`) in your local `backend/.env`.
- **There is no login.** Anyone with the URL can upload and read contracts. Don't upload confidential contracts to the public demo.

## Troubleshooting

| Symptom | Cause / fix |
|---|---|
| Browser console shows a "CORS" error | `ALLOWED_ORIGINS` on Render doesn't exactly match the Vercel URL (no trailing `/`) |
| Contract goes to **Failed** | Check Render **Logs**. Usually a wrong/missing `GEMINI_API_KEY` or a scanned (image-only) PDF |
| `Can't connect to MySQL server on '...'` | `DB_HOST` holds a placeholder or typo. Paste the real TiDB host. Check `DB_PORT=4000` and `DB_SSL=true` |
| `Access denied` (1045) | `DB_USER` must include its prefix (`xxxx.root`). Re-check `DB_PASSWORD` |
| `/api/contracts` returns 500 | Open Render **Logs**. The last `pymysql.err...` line names the problem |
| `cryptography package is required` | Run `pip install -r requirements.txt` again (it is listed there now) |
| Upload fails / frontend still calls localhost | `VITE_API_URL` was missing at build time. Add it in Vercel **Settings → Environment Variables**, then **Deployments → ⋯ → Redeploy** (untick build cache) |
