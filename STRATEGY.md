# Strategy: Git‑synchronized Markdown Knowledge Base with RAG, Sync, and Automation

Datum: 2026-02-21

Ziel

Ein nachvollziehbares, erweiterbares System, das Markdown‑Dateien in mehreren lokalen Git‑Ordnern als Single Source of Truth nutzt. Ein Raspberry Pi hostet Postgres+pgvector und einen kleinen RAG‑Service (FastAPI). Agenten (OpenClaw, VS Code agents, CLI) konsumieren Wissen via HTTP. Aufgaben/Projekte/Personen/Rezepte werden als .md mit YAML frontmatter gepflegt. Aufgaben können per Chat oder aus Bildern angelegt werden. Aufgaben synchronisieren optional mit GitHub Issues und werden in Google Kalendern geplant. Der Assistent bewertet pro Person Dringlichkeit und Wichtigkeit mittels indizierter Vektoren + Metadaten.

Anforderungen (high level)
- Mehrere lokale Git‑Ordner/Repos mit Markdown‑Inhalten indexierbar.
- Markdown konvention mit YAML frontmatter für Typen (task, project, person, recipe, note).
- Pi als canonical indexer + Postgres(pgvector) host; agents query /query endpoint.
- Two‑stage embedding pipeline: local (Pi, small model) baseline; optional Mac high‑quality embeddings.
- Image→task pipeline: OCR → LLM extraction → preview → create .md → commit → index.
- Bi‑directional sync with GitHub Issues (mapping table) and calendar creation for Google Calendar (mapping table, tokens stored securely).
- Planner: schedule recipes into weekly meal plans per person preferences and constraints.
- Prioritization engine: score tasks per person by similarity, priority, recency, due date proximity and assignment.
- Security: tokens (GitHub/Google) kept outside repo; API endpoints protected by token; Postgres bound to localhost.

Data model & file conventions

- File layout example:
  - memory/
    - tasks/
    - projects/
    - people/
    - recipes/ (or separate repo mounted)
    - plans/
  - infra/
  - service/
  - scripts/

- Markdown files use YAML frontmatter with these recommended fields (extendable):
  - type: task|project|person|recipe|note
  - title: string
  - status: todo|in-progress|done|waiting
  - priority: high|medium|low
  - assigned: [names]
  - tags: [tag1, tag2, ns:tag]
  - due: YYYY-MM-DD (optional)
  - created: ISO datetime
  - source: user|image|import|github
  - metadata (recipe-specific): servings, prep_time, ingredients[], cuisine, allergens[]

- Unique identification: path + chunk_index (and file checksum stored in DB files table) used for upserts.

Database schema (core additions)

- documents (existing): id, source_id, path, chunk_index, content, embedding vector(N), embedding_quality, metadata jsonb, created_at, updated_at, UNIQUE(source_id,path,chunk_index)
- files: source_id, path, sha1, last_indexed_at
- index_jobs: id, source_id, path, status (pending,running,done,failed), last_commit, retry_count
- issues_map: source_id, path, github_issue_number, last_synced_commit
- calendar_map: source_id, path, google_event_id

Sources & multi‑repo config

- infra/sources.yml or service/config/sources.yml lists each repo/folder to index:
  - id: ai-knowledge
    path: /home/familie/git/ai-knowledge
    type: markdown
    include: ["memory/**"]
  - id: recipes
    path: /home/familie/git/recipes
    type: recipes
    include: ["recipes/**"]

- The service mounts / has read access to each configured path. For remote repos, the Pi can pull/clone into a local path.

Chunking & embedding rules

- Default chunking: semantic splits by headings/paragraphs; chunk size target ~500 tokens with overlap.
- Recipe parser: extract title, ingredients (as structured list), steps chunked, cook_time, tags. Ingredients and steps may each produce multiple chunks.
- Embedding dims: baseline 384 (all‑MiniLM) for Pi; high‑quality models used on Mac/OpenAI use different dims — store embedding_model in metadata and embedding_quality label.
- Upsert semantics: INSERT ... ON CONFLICT (source_id, path, chunk_index) DO UPDATE SET embedding = EXCLUDED.embedding, content = EXCLUDED.content, metadata=EXCLUDED.metadata, embedding_quality=EXCLUDED.embedding_quality, updated_at = now()

Indexing pipeline & jobs

- On sync (git pull or manual): detect changed files via sha1 comparison, insert file jobs into index_jobs.
- Worker picks pending jobs, marks running, runs chunking & embedding (local or delegated), upserts to documents, mark done.
- Mac worker (optional): detects files needing high-quality embeddings and POSTs to Pi /upsert or calls Pi's admin endpoint to replace embeddings.

Image→task pipeline

- Steps:
  1) OCR via pytesseract (or cloud) → raw text + bounding boxes optionally.
  2) Extraction: LLM prompt or heuristics to parse tasks: produce array of {title, description, due, assigned, tags}.
  3) User confirmation: assistant shows parsed tasks and asks user to confirm or edit.
  4) On confirm: create .md files under memory/tasks/, git add/commit/push (or stage and ask for final approval), enqueue index job.

GitHub Issues sync

- Mapping table issues_map tracks MD path ↔ issue number ↔ last_synced_commit.
- On new MD without mapping: create issue with labels from tags and body from content; save mapping.
- On MD changes: update issue body/labels if MD changed since last_sync.
- On GitHub issue edits/close: webhook pushes to Pi → Pi pulls → update MD or open a PR if conflicting edits.
- Conflict policy configurable: last-write-wins or prefer manual review via PR.

Google Calendar integration

- For tasks with due or scheduled times and assigned persons with calendar_id, create events and reminders.
- Mapping calendar_map stores md_path ↔ google_event_id.
- Tokens stored outside repo (service/.secrets or OS keyring), with per‑person OAuth or service account + delegated access.
- Use Google Calendar API: freebusy check, propose slots, create event with reminders.

Prioritization & scoring

- Score(task, person) = similarity(query/person_profile, task_embedding) * priority_weight * assignment_boost * due_proximity_boost * recency_boost * status_penalty
- Parameter defaults:
  - priority_weight: high=1.5, medium=1.0, low=0.8
  - assignment_boost: assigned_to_person ? 1.3 : 1.0
  - due_proximity_boost: if due date exists: map days_until_due to multiplier (e.g., exp(-days/7) scaled)
  - recency_boost: small increase for newly created items
  - status_penalty: waiting -> 0.7
- Use per-person filter (assigned or person tag) to produce daily/weekly top lists.

Planner & recipe weekly scheduling (example)

- Endpoint: POST /plan/week { people: [...], start_date: YYYY-MM-DD, days: 7, constraints: {...}, preferences: {...} }
- Planner flow:
  1) Filter recipes by constraints (allergens, prep_time, tags).
  2) Score recipes per person by embedding similarity to person profile + preference tags.
  3) Solve a simple scheduling problem (greedy with diversity constraint) to allocate recipes across days and meals.
  4) Produce plan MD in memory/plans/week-YYYY-MM-DD.md and optionally create calendar events and shopping list.

Security & privacy

- Store API tokens (GitHub, Google) outside the repo with restricted filesystem permissions (600) and reference via env vars.
- Protect service admin endpoints with API_TOKEN and require TLS or LAN‑only exposure.
- Limit DB network exposure; prefer localhost only and SSH tunnels for remote access.
- Only add trusted users to docker/group and sudoers.

Workflow & UX

- Modes: Manual (confirm before create), Semi‑auto (auto create MD, ask before calendar/issue), Auto (fully automated - use carefully).
- For image→task, default to Manual (assistant proposes tasks, waits for confirmation).
- Provide a small admin UI or CLI to review pending jobs (index_jobs), pending tasks to approve, and sync logs.

Implementation roadmap (prioritized)

Phase 0 — infra (existing)
- Postgres + pgvector (Docker) on Pi
- Basic FastAPI skeleton: /sync, /query

Phase 1 — ingestion & file conventions (IMPLEMENT FIRST)
- Write MD templates and frontmatter spec in repo (templates/)
- Add infra/sources.yml to list indexable folders
- Add DB migration SQL to add source_id, metadata jsonb, files and sync tables
- Implement scripts/create_task.py (JSON→MD + git commit helper)
- Implement scripts/image_parse.py (OCR + LLM prompt skeleton + preview)

Phase 2 — indexing pipeline & APIs

- Implement index_jobs worker, /enqueue, /upsert endpoints
- Enhance chunk_and_embed to support per-source parsing and metadata extraction
- Add files table and incremental indexing by sha1

Phase 3 — Sync + external integrations

- GitHub Issues sync: issues_map, /sync_github and webhook handler
- Google Calendar integration: calendar_map and per-person token handling + /sync_calendar

Phase 4 — prioritization, planner & UI

- Implement scoring engine and /tasks/for_person endpoint
- Implement /plan/week planner using recipe metadata + embeddings
- Small admin UI to review queued tasks, pending image parses, and sync actions

Phase 5 — enhancements

- Mac high‑quality embedder worker pattern
- ONNX/quantization on Pi for better local embeddings
- Shopping list generation and integration with shopping apps

Files I will create on feature/rag-service branch (next)
- infra/sources.yml (example)
- infra/db_migrations.sql (add files, issues_map, calendar_map, source_id columns)
- templates/task.md.tpl, templates/recipe.md.tpl
- scripts/create_task.py, scripts/image_parse.py (PoC)
- service/app/planner.py (skeleton)
- README sections describing token setup and workflow

Testing & CI

- Add docker-based test runner (infra/docker-compose.test.yml) — already present.
- Unit tests for chunking, parser, and planner skeleton.
- CI integration later (GitHub Actions) to run tests on push/PR.

Open questions / decisions needed

- Embedding strategy: local-only (privacy) vs Mac fast + Pi DB (hybrid). Recommendation: start hybrid: Pi baseline, Mac high-quality later.
- Calendar auth: per-person OAuth vs service account. Recommendation: per-person OAuth unless you manage a Google Workspace domain.
- Issue sync conflict resolution policy: default last-write-wins with manual PR for ambiguous edits.



Source: conversation and design notes (2026-02-21)
