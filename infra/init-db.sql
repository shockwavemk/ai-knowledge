-- init-db.sql
-- Enable pgvector and create documents table
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS documents (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  path text NOT NULL,
  chunk_index int NOT NULL,
  content text NOT NULL,
  embedding vector(384),
  embedding_quality text,
  created_at timestamptz DEFAULT now(),
  updated_at timestamptz DEFAULT now(),
  UNIQUE (path, chunk_index)
);

-- Note: create ivfflat index after bulk load for best performance
-- CREATE INDEX IF NOT EXISTS idx_documents_embedding ON documents USING ivfflat (embedding) WITH (lists = 100);
