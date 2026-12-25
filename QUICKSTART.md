# Quick setup and online hosting

## Run locally on Windows

Install Python 3.11 and [uv](https://docs.astral.sh/uv/getting-started/installation/),
then open PowerShell in the cloned `ytscraper` folder:

```powershell
uv sync
Copy-Item .env.example .env
```

Open `.env` and add a **new/rotated** provider key, for example
`GROQ_API_KEY=your_new_key`. Do not commit `.env` or paste keys into source code.
Load the bundled search index and start the app:

```powershell
uv run ytrag load
uv run ytrag serve
```

Open <http://127.0.0.1:8000>. Search works with the bundled index; a Groq or Gemini
key is needed for generated explanations. Local Qdrant is used by default, so no
Qdrant account is needed for local use.

## Host the full website online for free (Render)

Render's free Web Service plan is **512 MB RAM** and sleeps after 15 minutes
without traffic. The app's Python/PyTorch embedding model may exceed that memory
limit; if the service repeatedly restarts or fails health checks, this project
needs a host with more memory (which may not be free). Confirm the selected plan
is **Free** before deploying; don't add a payment method or upgrade for this test.

1. Revoke any API keys previously pasted into chat. Search works without an LLM
   key; summaries need a **newly rotated** Groq or Gemini key.
2. In Render, choose **New → Web Service → Public Git Repository** and enter
   `https://github.com/tejaz10/ytscraper`.
3. Configure the service:

   - **Name:** `ytscraper`
   - **Runtime:** Python 3
   - **Branch:** `main`
   - **Build command:** `pip install uv && uv sync --frozen --no-dev`
   - **Start command:** `uv run ytrag load && uv run uvicorn api.main:app --host 0.0.0.0 --port $PORT`
   - **Instance type:** **Free**
   - **Environment variable:** `YTRAG_EMBED_MODEL` = `all-MiniLM-L6-v2`

4. Do not set `QDRANT_URL` or `QDRANT_API_KEY`: the start command imports the
   bundled vectors into local Qdrant. Render's free filesystem is temporary, so
   this reload happens on each start.
5. To enable summaries, add `GROQ_API_KEY` or `GEMINI_API_KEY` in Render's
   **Environment** settings as a secret. Never put a key in GitHub or the
   browser. Search works without either key.
6. Wait for deployment, then check `https://YOUR-SERVICE.onrender.com/health`
   for `"status":"ok"` and open the service URL.

Free Render services can sleep, restart, and lose local files. The first
startup/restart can take a few minutes while the index and embedding model load.
Free service hours and bandwidth are limited; check the current dashboard usage.

**Credential safety:** the keys previously posted in chat should be revoked and
replaced before use. Never put API keys in GitHub files, browser JavaScript, or
public frontend environment variables.
