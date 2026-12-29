# Intelligent Document Assistant – Hybrid RAG with Re-ranking using Qdrant

Upload documents, then ask questions about them. The assistant retrieves relevant passages with **hybrid search** (dense semantic vectors + sparse keyword/BM25 vectors) from **persistent local Qdrant storage**, **re-ranks** the candidates with a cross-encoder, and generates a grounded answer with **Google Gemini**.

> **Status: Phases 1–12 implemented.** The application includes authenticated PDF management, dense/BM25/hybrid retrieval, RRF, cross-encoder reranking, grounded Gemini answers, and user-isolated chat/history features. Optional external services must be configured locally.

## Tech stack (all free / open source tiers)

| Concern | Tool |
|---|---|
| UI | Streamlit |
| LLM | Google Gemini (`google-genai`) |
| Vector DB | Qdrant (persistent local storage) |
| Dense embeddings | Hugging Face `sentence-transformers/all-MiniLM-L6-v2` |
| Sparse (keyword) | `fastembed` BM25 (`Qdrant/bm25`) |
| Re-ranker | Hugging Face `cross-encoder/ms-marco-MiniLM-L-6-v2` |
| Metadata / chat history | SQLite |

## Project structure

```
intelligent-document-assistant/
├── app.py                     # Streamlit entry point + page router (auth gate)
├── views/                     # Streamlit pages
│   ├── auth_page.py           #   login / register (logged-out only)
│   ├── welcome.py             #   Phase 3 dashboard (protected)
│   ├── profile.py             #   profile updates (protected)
│   ├── settings.py            #   preferences and logout (protected)
│   └── system_status.py       #   config/connection checks (protected)
├── requirements.txt
├── .env                       # your secrets (git-ignored)
├── .env.example               # template, safe to commit
├── .gitignore
├── .streamlit/config.toml     # Streamlit settings
├── .vscode/settings.json      # VS Code interpreter/test settings
├── config/                    # all configuration
│   ├── settings.py            #   loads .env into typed Settings
│   ├── gemini_config.py
│   ├── qdrant_config.py
│   ├── huggingface_config.py
│   └── database_config.py
├── src/
│   ├── ingestion/             # load + chunk documents      (Phase 2)
│   ├── vectorstore/           # persistent local Qdrant client
│   ├── retrieval/             # hybrid search               (Phase 3)
│   ├── reranking/             # cross-encoder re-ranking    (Phase 4)
│   ├── generation/            # Gemini answers              (Phase 5)
│   ├── auth/                  # validators, bcrypt hashing, service, session
│   ├── database/              # SQLite connection, schema, user repository
│   └── utils/                 # logging
├── data/{uploads,processed,db}/
├── logs/
├── scripts/check_setup.py     # verifies packages, config, SQLite
└── tests/
```

## Setup (Windows, VS Code)

Requires **Python 3.10 – 3.13** (check with `python --version`) and VS Code with the Python extension.

Copy `.env.example` to `.env`, set `GEMINI_API_KEY` from Google AI Studio, and configure model settings as needed. Never commit `.env`, `data/db`, `data/qdrant`, uploaded documents, or private logs.

Open the project folder in VS Code (`File > Open Folder`), then open a terminal (`` Ctrl+` ``).

```powershell
# 1. Create the virtual environment
python -m venv .venv

# 2. Activate it (PowerShell)
.venv\Scripts\Activate.ps1
#    If you see "running scripts is disabled", run this once, then retry:
#    Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
#    Command Prompt (cmd) users: .venv\Scripts\activate.bat

# 3. Install dependencies (first install downloads PyTorch, so it takes a few minutes)
python -m pip install --upgrade pip
pip install -r requirements.txt

# 4. Create your .env (skip if it already exists) and add your keys
copy .env.example .env

# 5. Verify the setup
python scripts/check_setup.py
pytest

# 6. Run the app
streamlit run app.py
```

The app opens at http://localhost:8501. In VS Code, pick the interpreter with `Ctrl+Shift+P` → **Python: Select Interpreter** → `.venv`.

## Authentication (Phase 2)

- **Registration:** full name, email, password + confirmation. Passwords need 8+ characters with upper-case, lower-case, a number and a special character (max 72 bytes, a bcrypt limit). Emails are validated and stored lower-case; duplicates are rejected.
- **Passwords:** hashed with bcrypt (random salt, cost set by `BCRYPT_ROUNDS`). Plain-text passwords are never stored or logged.
- **Login:** email + password. The error message is the same for unknown email and wrong password. After `MAX_FAILED_LOGINS` failures an email is locked for `LOCKOUT_MINUTES`.
- **Sessions:** kept server-side in Streamlit's `session_state` with a random session id, issued fresh on every login. Sessions end on logout, after `SESSION_TIMEOUT_MINUTES` of inactivity, or if the account is deleted. Refreshing the browser tab starts a new session, so you log in again.
- **Protected pages:** logged-out visitors only get the login page; every protected page also calls `require_auth()`.

Run the tests (unit tests plus simulated registration/login/logout/session flows): `pytest`

## Dashboard (Phase 3)

- Protected sidebar navigation for the dashboard, profile, settings and system status.
- Dashboard cards for user-specific document and conversation totals, with recent-item and empty states.
- Quick upload stores uploaded files and document metadata only; PDF processing and RAG are not implemented in this phase.
- Profile updates are persisted to SQLite.
- Document and chat queries are scoped by the authenticated user's ID.

## PDF processing (Phase 4)

- Upload PDFs from the dashboard Quick upload panel.
- Text is extracted page by page and chunks can be configured by size and overlap.
- Document name, page number, chunk ID, chunk index and extracted text are stored in SQLite.
- Invalid, empty and image-only PDFs receive user-facing validation errors.
- Only PDF text extraction/chunking is implemented; embeddings and retrieval are not run in this phase.

## Getting your keys

1. **Gemini:** create a free key at https://aistudio.google.com/app/apikey → `GEMINI_API_KEY`.
2. **Qdrant Local:** no URL or API key is required. Data persists in `data/qdrant` by default; optionally set `QDRANT_PATH`.
3. **Hugging Face (optional):** public models need no token. For higher rate limits, create one at https://huggingface.co/settings/tokens → `HF_TOKEN`.

After editing `.env`, restart Streamlit, then use the **Test** buttons on the page to confirm each connection.

## Security

`.env` is git-ignored. Never commit real keys; commit only `.env.example`.

## Roadmap

1. Project setup ✅
2. Database & authentication ✅
3. Document ingestion, chunking, embeddings, Qdrant indexing
4. Hybrid retrieval (dense + sparse fusion)
5. Cross-encoder re-ranking
6. Gemini answer generation + chat UI with citations
