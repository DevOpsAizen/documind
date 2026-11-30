# DocuMind

DocuMind is a document question-answering workspace. Upload PDFs, ask a question, and inspect the passages and original pages that support each answer. It uses retrieval-augmented generation (RAG) rather than asking an LLM to answer from memory.

## Features

- Browse or drag and drop multiple PDFs. See file-by-file upload progress and a separate indexing state.
- Detect duplicate files by SHA-256, even when renamed. Get actionable errors for oversized, corrupt, encrypted, and image-only PDFs.
- Search across your indexed PDFs. Answers include verified quotes and links to the original pages; questions without sufficient evidence receive an explicit refusal.
- Keep the visible conversation within the current browser tab, including across refreshes. New Chat and Clear Chat reset the conversation without changing the PDF library.
- Preview and remove individual PDFs. Documents, metadata, and vectors persist across backend restarts.
- Use the responsive workspace on a desktop, tablet, or phone. Press **Enter** to send or **Shift + Enter** for a new line.

## Technology Stack

| Layer | Technology |
| --- | --- |
| Frontend | React, Vite, Tailwind CSS, Axios, Lucide React |
| Backend | Python 3.11+, FastAPI, Uvicorn, Pydantic |
| Extraction and chunking | PyMuPDF, LangChain `RecursiveCharacterTextSplitter` |
| Embeddings and search | Hugging Face Sentence Transformers (`sentence-transformers/all-MiniLM-L6-v2`), ChromaDB cosine search |
| Generation | Groq via LangChain `ChatGroq`, with a configurable model |
| Persistence | Local PDF files, SQLite document catalog, persistent Chroma collection |
| Testing | pytest, FastAPI TestClient, Ruff, ESLint |

## Architecture

```mermaid
flowchart LR
    UI[React workspace] --> API[FastAPI]
    API --> PDF[Validate and extract PDF pages]
    PDF --> Split[Split within each page]
    Split --> MiniLM[Local MiniLM encoder]
    MiniLM --> Chroma[(Chroma cosine index)]
    PDF --> Files[(Original PDFs)]
    API --> Catalog[(SQLite catalog)]
    API --> Embed[Embed question with MiniLM]
    Embed --> Chroma
    Chroma --> Groq[Groq: question and selected excerpts]
    Groq --> Cite[Verify quoted evidence]
    Cite --> UI
```

**Indexing.** PyMuPDF extracts selectable text and keeps the original 1-based page numbers, including when blank pages are skipped. LangChain splits each page into roughly 800-character chunks with 150 characters of overlap. Chunks carry stable IDs (`document_id:page_number:chunk_number`), filenames, and page numbers. MiniLM generates normalized 384-dimensional embeddings. Identical text within an embedding batch is encoded once. The catalog only publishes a document after the original PDF and all vectors have been saved. Interrupted writes and deletions are cleaned up on restart.

**Answering.** DocuMind encodes the question with the same MiniLM model, retrieves up to five passages from published PDFs, and filters distant matches. Generic overview suggestions use the top excerpts without the distance cutoff; summaries are still limited to those excerpts. Groq receives the question, selected excerpts, and grounding instructions. The backend checks each cited ID and verifies that its quote appears verbatim in the corresponding passage, ignoring whitespace differences. It does not display unsupported answers without valid evidence. Citation links end in `#page=N` for browsers with an inline PDF viewer.

| Path | Contents |
| --- | --- |
| `backend/app/api/` | Upload, library, preview, chat, and health routes |
| `backend/app/services/` | PDF parsing, chunking, embeddings, storage, and generation |
| `backend/app/config.py`, `backend/app/schemas.py` | Environment settings and API schemas |
| `backend/tests/` | PDF fixtures, service tests, and end-to-end API tests |
| `frontend/src/components/`, `frontend/src/hooks/` | Workspace UI, document jobs, and session chat state |
| `frontend/src/services/api.js` | Axios client and PDF preview URLs |

## Windows PowerShell Setup

Install [Python 3.11 or newer](https://www.python.org/downloads/) and [Node.js](https://nodejs.org/) 20.19+ in the 20.x series or 22.12+. The commands below use Python 3.13; use `py -0p` to list your installed versions and substitute `py -3.11` or another supported version if needed. The venv's Python is called directly, so no PowerShell execution policy change is needed.

**Terminal 1: Backend**

Run from the project root:

```powershell
py -3.13 -m venv backend\.venv
.\backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
if (-not (Test-Path backend\.env)) { Copy-Item backend\.env.example backend\.env }
notepad backend\.env
```

Create a key in the [Groq Console](https://console.groq.com/keys) and set `GROQ_API_KEY` in `backend/.env`. `GROQ_MODEL` defaults to `openai/gpt-oss-20b`; use a [model available to your Groq project](https://console.groq.com/docs/models) that supports JSON Object Mode. Keep this key on the backend; never put it in a `VITE_` variable. Without a key, PDFs can still be uploaded and indexed, but answers that require Groq will return a setup error.

Continue in the same terminal:

```powershell
Set-Location backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

The first upload downloads and caches the MiniLM model from Hugging Face. It may take longer than later uploads. If the embedding model cannot load, check Hugging Face connectivity and available disk space, then retry.

**Terminal 2: Frontend**

Open a second PowerShell terminal in the project root:

```powershell
Set-Location frontend
npm ci
npm run dev -- --host 127.0.0.1 --strictPort
```

Open [DocuMind](http://127.0.0.1:5173), upload a PDF with selectable text, and ask a question about a fact you can check in the original. The Vite development and preview servers proxy `/api` to FastAPI at `127.0.0.1:8000`. The interactive FastAPI reference is at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

### Configuration

Settings are loaded from `backend/.env` and may be overridden with environment variables. Relative data paths are resolved from `backend/`, regardless of the launch directory.

| Setting | Default | Purpose |
| --- | --- | --- |
| `GROQ_API_KEY` | Unset | Server-side Groq credential |
| `GROQ_MODEL` | `openai/gpt-oss-20b` | JSON-capable Groq chat model |
| `CHROMA_PERSIST_DIRECTORY` | `./storage/chroma` | Persistent vector data |
| `DOCUMENT_DB_PATH` | `./storage/documents.sqlite3` | SQLite document catalog |
| `UPLOAD_DIRECTORY` | `./uploads` | Original PDFs named by content hash |
| `MAX_UPLOAD_MB` | `20` | MiB per PDF |
| `MAX_FILES_PER_UPLOAD` | `8` | Files per API batch / UI selection |
| `MAX_PDF_PAGES`, `MAX_PDF_TEXT_CHARS` | `500`, `2000000` | Limits on PDF processing |
| `CHUNK_SIZE`, `CHUNK_OVERLAP` | `800`, `150` | Characters per chunk and overlap; overlap must be smaller than size |
| `RETRIEVAL_TOP_K`, `MAX_COSINE_DISTANCE` | `5`, `0.78` | Search limit and relevance cutoff (smaller distance is more similar) |
| `CORS_ORIGINS` | Localhost and 127.0.0.1 on ports 5173 and 4173 | JSON array of allowed frontend origins |

For separate frontend hosting, either proxy `/api` to FastAPI or set `VITE_API_BASE_URL` to the backend origin in `frontend/.env` before building and allow the frontend origin in `CORS_ORIGINS`. Keep the catalog, index, and original PDFs together when backing up the application; stop the backend before taking the backup. Changes to chunking apply to future uploads; remove and re-upload an existing PDF to reindex it.

## API Reference

| Method and path | Input | Result |
| --- | --- | --- |
| `POST /api/documents/upload` | Multipart form. Repeat the `files` field for each PDF. | `201` with `{documents, errors}` on success; `207` for mixed outcomes. Uniform failures return their HTTP status with individual file errors. |
| `GET /api/documents` | None | `200` with document IDs, names, page/chunk counts, sizes, and upload timestamps. |
| `GET /api/documents/{document_id}/file` | Document ID; optional `Range` header | Inline PDF (`200` or `206`); `404` if unavailable. Append `#page=N` in the browser. |
| `DELETE /api/documents/{document_id}` | Document ID | `204` after removing that document, its vectors, and its original file; `404` for an unknown ID. |
| `POST /api/chat` | JSON `{ "question": "..." }`, 1 to 2,000 characters | `200` with `answer` and `sources`. Each source contains `document_id`, `document_name`, `page_number`, `chunk_id`, and `snippet`. Insufficient context returns an explicit answer and an empty source list. |
| `GET /api/health` | Optional `?probe=true` | `200` with backend readiness, storage, encoder state, Groq status, and upload limits. With `probe=true`, checks the configured model via Groq's Models API (cached for 60 seconds); does not run a completion. |

API errors use `{ "code": "...", "detail": "..." }`. Per-file upload errors also carry `filename` and `status` inside the upload response. Common failures include `409` for duplicates or chat with no PDFs, `413` for exceeded limits, `415` for non-PDF files, `422` for unusable PDF contents or request validation, `429` for provider throttling, `502` for provider failures or malformed output, `503` for unavailable storage/AI configuration, and `504` for provider timeouts.

Example PowerShell calls (replace `C:\path\to\report.pdf` with a real file):

```powershell
$api = 'http://127.0.0.1:8000/api'
Invoke-RestMethod "$api/health?probe=true"
curl.exe -F 'files=@C:\path\to\report.pdf' "$api/documents/upload"
Invoke-RestMethod "$api/documents"
$body = @{ question = 'What are the main findings?' } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "$api/chat" -ContentType 'application/json' -Body $body
```

## Verification

Backend checks (PowerShell in `backend/`):

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\ruff.exe check app tests
```

Tests use real PyMuPDF, LangChain splitting, temporary Chroma and SQLite storage, and FastAPI. The encoder and Groq calls are mocked in the automated suite, so it needs no model download or Groq key. The encoder integration was additionally verified with the actual MiniLM model.

Frontend checks (PowerShell in `frontend/`):

```powershell
npm run lint
npm run build
npm run preview -- --host 127.0.0.1 --strictPort
```

The preview runs at [http://127.0.0.1:4173](http://127.0.0.1:4173). Keep FastAPI running during browser checks.

## Screenshots

| View | Placeholder |
| --- | --- |
| Desktop welcome and upload workspace | Add a screenshot of the empty workspace. |
| Grounded answer with page citations | Add a screenshot of a cited answer with two PDFs indexed. |
| Mobile document drawer | Add a screenshot of the upload and library controls on a phone-sized viewport. |

## Limits and Future Improvements

DocuMind is a single-user, local workspace. Keep the backend on loopback and use one Uvicorn worker with the embedded stores. Add authentication, user-specific collections, quota enforcement, and secure storage before exposing it to other users. The original PDFs and embeddings stay on disk locally; each completion sends the question, selected text, filenames, and page numbers to Groq. Do not upload sensitive material unless this processing is acceptable. Session chat history is stored in the browser tab and is not sent with subsequent questions.

Future improvements include optional OCR, per-document search filters, streaming generation, richer follow-up questions, and a retrieval evaluation dataset to tune search and reranking.

DocuMind source is licensed under the [MIT License](LICENSE). Dependencies retain their respective licenses; review [PyMuPDF's AGPL/commercial terms](https://pymupdf.readthedocs.io/en/latest/about.html#license-and-copyright) before redistributing or deploying the integrated application.
