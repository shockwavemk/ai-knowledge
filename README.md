# ai-knowledge

A lightweight, Git-synchronized Markdown Knowledge Base with a RAG service (Postgres + pgvector) for personal AI agents.

This repository is scaffolded to run as a central knowledge store on a Raspberry Pi and be consumed by agents on multiple machines (OpenClaw, VS Code agents) via an HTTP RAG service.

Structure (starter):
- memory/            # Markdown notes (daily, topics)
- infra/             # docker-compose and DB init
- service/           # minimal RAG service (FastAPI)
- scripts/           # chunking and embedding helper scripts
- README.md

Next steps:
1. Fill memory/ with your Markdown notes.
2. Configure embeddings (local or remote) in service/.env.
3. Deploy: On Raspberry Pi, run docker-compose up -d under infra/.
4. Configure Pi to pull the Git repo and run /sync on changes (cron or post-receive hook).
