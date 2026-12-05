# ContraScan AI — Setup & Hosting Guide

Two parts: **Part A** runs everything on your own computer (do this first).
**Part B** puts it online for free: MySQL on **Aiven**, backend on **Render**, frontend on **Vercel**.

```
Browser ──► Vercel (React frontend) ──► Render (FastAPI backend) ──► Aiven (MySQL)
                                                  │
                                                  └──► Google Gemini API
Claude Desktop ──► mcp_server.py (runs on YOUR computer) ──► Aiven / local MySQL
```

---

## Part A — Run it locally

### A1. Install the tools (once)
- **Python 3.11 or 3.12**: python.org (tick "Add Python to PATH")
- **Node.js 20+ (LTS)**: nodejs.org
- **MySQL 8**: dev.mysql.com/downloads/installer (remember the root password)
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
In `.env`, set `GEMINI_API_KEY` and `DB_PASSWORD`. Leave `DB_SSL_CA` empty for local MySQL.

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

### B2. Create the MySQL database on Aiven
1. Sign up at **aiven.io**, then **Create service**, choose **MySQL** and the **Free plan**.
2. When it is running, open the service **Overview** and note: **Host, Port, User (avnadmin), Password, Database (defaultdb)**.
3. Download the **CA certificate** (`ca.pem`) from the same page.
4. Load the schema from your computer (MySQL client from A1):
```powershell
Get-Content E:\ContraScan-AI-main\backend\schema.sql | mysql --host=<HOST> --port=<PORT> --user=avnadmin -p --ssl-ca=C:\path\to\ca.pem defaultdb
```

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
3. **Environment**, then **Add Environment Variable**:
   | Key | Value |
   |---|---|
   | `PYTHON_VERSION` | `3.12.8` |
   | `GEMINI_API_KEY` | your key |
   | `GEMINI_MODEL` | `gemini-3.5-flash` |
   | `GEMINI_EMBEDDING_MODEL` | `gemini-embedding-001` |
   | `DB_HOST` / `DB_PORT` | from Aiven |
   | `DB_USER` | `avnadmin` |
   | `DB_PASSWORD` | from Aiven |
   | `DB_NAME` | `defaultdb` |
   | `DB_SSL_CA` | `/etc/secrets/ca.pem` |
   | `ALLOWED_ORIGINS` | `http://localhost:5173` (you update this in B5) |
4. **Environment**, then **Secret Files**, then **Add**: filename `ca.pem`, and paste the contents of Aiven's `ca.pem`.
5. Click **Deploy**. When it is live, open `https://<your-service>.onrender.com/docs` to check it.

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
- **The MCP server is not hosted.** It runs on your computer, launched by Claude Desktop. To point it at the hosted database, put the Aiven values (and `DB_SSL_CA=C:\path\to\ca.pem`) in your local `backend/.env`.
- **There is no login.** Anyone with the URL can upload and read contracts. Don't upload confidential contracts to the public demo.

## Troubleshooting

| Symptom | Cause / fix |
|---|---|
| Browser console shows a "CORS" error | `ALLOWED_ORIGINS` on Render doesn't exactly match the Vercel URL (no trailing `/`) |
| Contract goes to **Failed** | Check Render **Logs**. Usually a wrong/missing `GEMINI_API_KEY` or a scanned (image-only) PDF |
| `Can't connect to MySQL` / SSL error | Check `DB_HOST`/`DB_PORT`, and that the Secret File is named exactly `ca.pem` |
| `cryptography package is required` | Run `pip install -r requirements.txt` again (it is listed there now) |
| Frontend still calls localhost | `VITE_API_URL` was added after building. Redeploy on Vercel |
