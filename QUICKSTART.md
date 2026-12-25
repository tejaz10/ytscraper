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

## Host the full website online (Render example)

The API and web page can run together as one Python web service. A hosted Qdrant
cluster is recommended because hosting services may replace local files during
deploys or restarts.

1. Create a Qdrant Cloud cluster and API key. Use its **full HTTPS cluster URL**,
   not a shortened or partial endpoint.
2. From PowerShell in the project folder, load the bundled vectors into that
   cluster. Use your new Qdrant credentials; this command sends the vectors to
   the cluster:

   ```powershell
   $env:QDRANT_URL = "https://YOUR-FULL-CLUSTER-ENDPOINT"
   $env:QDRANT_API_KEY = "YOUR_NEW_QDRANT_KEY"
   uv run ytrag load
   Remove-Item Env:QDRANT_URL, Env:QDRANT_API_KEY
   ```

3. On [Render](https://render.com/), create a **Web Service** from your GitHub
   repository. Use the repository root as the service root directory.
4. Configure:

   - **Build command:** `pip install uv && uv sync --frozen`
   - **Start command:** `uv run uvicorn api.main:app --host 0.0.0.0 --port $PORT`
   - **Environment variables** (Render dashboard, never in the repo):
     - `QDRANT_URL` — the full cluster URL from step 1
     - `QDRANT_API_KEY` — the new Qdrant key
     - `GROQ_API_KEY` — a new/rotated Groq key (or use `GEMINI_API_KEY`)
     - `YTRAG_EMBED_MODEL` — `all-MiniLM-L6-v2`
5. Deploy. Wait for the model to finish loading, then open
   `https://YOUR-SERVICE.onrender.com/health` and confirm it returns
   `"status":"ok"`. Open the service root URL to use the website.

Choose a host instance with enough memory for Python, PyTorch, and the embedding
model (2 GB RAM or more is a safer starting point). Free instances can sleep,
have limited memory, or restart; the first request after a restart may be slow.
Hosting plans and limits can change, so check the provider's current pricing.

**Credential safety:** the keys previously posted in chat should be revoked and
replaced before use. Never put API keys in GitHub files, browser JavaScript, or
public frontend environment variables.
