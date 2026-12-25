# Quick setup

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

**Credential safety:** the keys previously posted in chat should be revoked and
replaced before use. Never put API keys in GitHub files or source code.
