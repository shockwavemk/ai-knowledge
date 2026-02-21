# Ideas / Notes — ai-knowledge

Datum: 2026-02-21

Ziel: Lightweight, Git-synchronized Markdown Knowledge Base with RAG (Postgres + pgvector) hosted on a Raspberry Pi and consumed by agents on Mac and Pi (OpenClaw, VS Code agents) via HTTP.

Kernprinzipien
- Single source of truth: a Git repository (ai-knowledge/) that contains only Markdown files as the canonical knowledge.
- Pi as canonical indexer & DB host: Raspberry Pi runs Postgres + pgvector in Docker and exposes a small RAG HTTP service (/sync, /query).
- Agents (OpenClaw, VS Code) interact via HTTP (or MCP wrapper) to fetch top-K chunks for RAG prompting.
- Synchronization via Git: edit locally, commit & push; Pi pulls and runs indexing/upsert to keep DB consistent.

Repo layout (suggested)
- memory/            # Markdown notes (daily, topics, people)
- infra/             # docker-compose + init-db.sql
- service/           # minimal RAG service (FastAPI)
- scripts/           # chunking, embedding, upsert helpers
- hooks/             # optional git hooks (post-commit, post-merge)
- README.md
- IDEAS.md

RAG Service API (minimal)
- POST /sync
  - Trigger parsing of mounted repo, chunking, embedding, and upsert to Postgres.
  - Can run at startup, via cron, or when explicitly called (e.g., after git pull).
- POST /query
  - Body: {"query": "...", "top_k": 5}
  - Returns: top-K chunks with metadata (path, chunk_index, score, content)

Postgres schema (example)
- Table: documents
  - id uuid PRIMARY KEY
  - path text
  - chunk_index int
  - content text
  - embedding vector(N)
  - created_at timestamptz
- Index: ivfflat on embedding for ANN search (lists tuned to num_vectors)

Embedding strategies
- Local small model (privacy/offline): sentence-transformers/all-MiniLM-L6-v2 (384 dims)
  - Pros: offline, low cost, consistent
  - Cons: slower on Pi; consider ONNX / quantization
- Mac-as-embedder: Mac computes embeddings and upserts to Pi DB
  - Pros: faster indexing, Pi only DB
  - Cons: requires coordination / push workflow
- Remote (OpenAI): fastest, simple, but needs API key and costs

Sync & Indexing patterns
- Recommended: Centralized indexing on Pi
  - Workflow: dev edits -> commit/push -> Pi pulls (cron or webhook) -> runs /sync -> upserts embeddings
  - Simpler, avoids race conditions
- Alternative: Decentralized indexing (both machines upsert) with idempotent upserts keyed by (path, chunk_index)
  - Requires careful conflict handling

Operations & Security
- Use SSH for Git between machines
- Pi: use SSD for Postgres volume, not SD card
- Postgres auth + firewall; bind DB to localhost or use SSH tunnels for remote access
- Backups: regular pg_dump and push db dumps to a safe backup location

Next steps (low-effort PoC)
1. Create docker-compose.yml for Postgres + pgvector on Pi (infra/)
2. Create init-db.sql to enable vector extension and create documents table + index
3. Create a minimal FastAPI service (service/) with /sync and /query
   - Use sentence-transformers on Mac initially; allow switching to remote API via .env
4. Add scripts/chunk_and_embed.py to chunk markdown and produce embeddings + upsert
5. Add cron or post-pull hook on Pi to run git pull && curl -X POST http://localhost:8000/sync

Notes from conversation
- User prefers simplicity, sync only via git + Docker Postgres on Pi.
- Pi is good as DB host; embedding on Pi depends on model + Pi model. Mac-as-embedder is a recommended option for speed.

