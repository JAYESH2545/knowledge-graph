# knowledge-graph

## Local AI configuration

All chat and embedding inference runs through Ollama on this computer. The backend
accepts only a loopback HTTP address for `OLLAMA_BASE_URL`; it does not call cloud AI
providers or use API keys. Backend requests bypass system HTTP proxies and require the
configured model to already be installed locally; there is no cloud fallback. The
frontend also blocks non-loopback backend URLs. Defaults are `qwen2.5:3b` for chat and
`nomic-embed-text` for embeddings (768 dimensions). Keep PostgreSQL `DATABASE_URL`
pointing to the local database in `.env`. Do not overwrite an existing `.env` when
using `.env.example`.

Install Ollama from <https://ollama.com/download> (or run
`winget install --exact --id Ollama.Ollama`), then download the models once:

```powershell
ollama pull qwen2.5:3b
ollama pull nomic-embed-text
```

Ollama listens on `127.0.0.1:11434` by default. Keep it bound to loopback; the backend
rejects non-local `OLLAMA_BASE_URL` values. After the models are downloaded, inference
and document processing use the local runtime and do not require internet access.
The model files are stored under `%USERPROFILE%\.ollama\models` by default. Pulling
models requires an initial internet connection; it does not send documents or prompts.

The defaults are sized for this development machine (32 GB RAM and an NVIDIA RTX 5060
Laptop GPU with 8151 MiB VRAM): `qwen2.5:3b` (about 1.9 GB) for chat and
`nomic-embed-text` (about 274 MB, 768 dimensions) for embeddings. Ollama stores the
downloads under `%USERPROFILE%\.ollama\models`. The selected model must fit available
system memory; if Ollama reports insufficient memory, close other applications or
choose a smaller local chat model.

## Configure and check local AI

Set `OLLAMA_BASE_URL`, `OLLAMA_CHAT_MODEL`, `OLLAMA_EMBEDDING_MODEL`,
`OLLAMA_EMBEDDING_DIMENSION`, and `OLLAMA_REQUEST_TIMEOUT_SECONDS` in the active
worktree's `.env`. The same embedding model is used for document and query vectors.
Changing it does not make old vectors compatible: keep their metadata and use the
document library's retry action to re-embed them before they become searchable. No
OpenAI key or other AI-provider credential is used.

Check `GET http://127.0.0.1:8000/health` for backend health and
`GET http://127.0.0.1:8000/ai/status` for local AI readiness. The latter reports
`ready: true` only when Ollama responds and both configured models are installed.

## Troubleshooting

- **Ollama unavailable:** start Ollama and check `Invoke-RestMethod
  http://127.0.0.1:11434/api/tags`. Keep it bound to loopback.
- **Model missing:** run `ollama pull qwen2.5:3b` and
  `ollama pull nomic-embed-text`, or pull the model names configured in `.env`;
  restart the backend after changing configuration.
- **Insufficient memory:** close other GPU/memory-heavy applications or configure a
  smaller local chat model. The backend reports this without exposing Ollama's raw
  runner details.
- **Timed out or busy:** wait for the current local inference to finish or increase
  `OLLAMA_REQUEST_TIMEOUT_SECONDS` for slower hardware.
- **Embeddings rejected:** verify the configured dimension matches the selected
  embedding model, then retry processing. Incompatible vectors are excluded from
  retrieval until re-embedded.

If the embedding model is changed, update `OLLAMA_EMBEDDING_DIMENSION` as needed and
reprocess documents. Existing vectors remain stored with their original per-passage
model and dimension metadata; retrieval excludes incompatible vector spaces. A
document is marked searchable only when its completed embeddings match the configured
local model and dimensions. Reprocessing reuses unchanged chunks and regenerates only
incompatible embeddings.

Document uploads are deduplicated by SHA-256 of the original bytes within each
development profile. A repeated upload returns the existing document and does not
reprocess it; failed documents can be retried explicitly. Normalized passage hashes
deduplicate repeated chunks only within their source document, retaining occurrence
metadata and independent provenance for other documents.

The database stores embedding arrays as PostgreSQL JSON because the current server does
not provide the pgvector extension. Retrieval computes cosine similarity over completed
passages belonging to the active development profile.

## Run locally (PowerShell)

From the repository root, apply migrations. If Ollama is not already running on
`127.0.0.1:11434`, start it with cloud features disabled and bound to loopback:

```powershell
$env:PYTHONPATH = Join-Path (Get-Location).Path "src"
python -m pip install -e .
python -m alembic upgrade head
$env:OLLAMA_NO_CLOUD = "1"
$env:OLLAMA_HOST = "127.0.0.1:11434"
ollama serve
```

Do not start a second Ollama server if one already owns port 11434. A desktop-managed
Ollama process does not inherit these environment variables; configure its cloud
features off or stop it and start `ollama serve` with the variables above.

In another PowerShell window:

```powershell
$env:PYTHONPATH = Join-Path (Get-Location).Path "src"
python -m alembic upgrade head
python -m uvicorn memory_ai.main:app --host 127.0.0.1 --port 8000 --reload
```

In another PowerShell window:

```powershell
Set-Location frontend
npm install
npm run dev -- --host 127.0.0.1
```

The frontend dev script uses Vite's strict-port mode: if port 5173 is occupied, it exits
instead of silently starting another instance on 5174.

The Settings page reports Ollama connectivity and whether both configured models are
installed. Use `GET /ai/status` for the same local-only runtime status.

The document library accepts TXT, PDF, and DOCX uploads up to 10 MiB. It validates file
types, sizes, and chunk settings before sending; failed processing can be retried from
the library. Conversation history and source citations are loaded from PostgreSQL.

## Run checks

From the repository root:

```powershell
python -m pytest -q
python -m alembic current
python -m alembic check
Set-Location frontend
npm run test
npm run build
```

The opt-in live local-model integration test uses the installed Ollama models (not
mocks):

```powershell
$env:PYTHONPATH = Join-Path (Get-Location).Path "src"
$env:RUN_LOCAL_OLLAMA_TESTS = "1"
python -m pytest -q tests/integration/test_local_ollama_live.py
Remove-Item Env:RUN_LOCAL_OLLAMA_TESTS
```