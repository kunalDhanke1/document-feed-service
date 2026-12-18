CREATE TABLE companies (
  id BIGSERIAL PRIMARY KEY,
  name TEXT NOT NULL UNIQUE
);
CREATE TABLE feed_identities (
  id BIGSERIAL PRIMARY KEY,
  company_id BIGINT NOT NULL REFERENCES companies(id),
  label TEXT NOT NULL,
  role TEXT NOT NULL CHECK (role IN ('ingest','reader')),
  token_hash CHAR(64) NOT NULL UNIQUE,
  active BOOLEAN NOT NULL DEFAULT TRUE,
  UNIQUE(company_id,label)
);
CREATE TABLE events (
  id BIGSERIAL PRIMARY KEY,
  company_id BIGINT NOT NULL REFERENCES companies(id),
  event_id TEXT NOT NULL,
  document_id TEXT NOT NULL,
  revision INTEGER NOT NULL CHECK (revision > 0),
  operation TEXT NOT NULL CHECK (operation IN ('upsert','withdraw')),
  supplier TEXT,
  visibility TEXT CHECK (visibility IN ('operations','finance')),
  excerpt TEXT,
  payload JSONB NOT NULL,
  status TEXT NOT NULL CHECK (status IN ('applied','stale','duplicate_revision')),
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE(company_id,event_id)
);
CREATE TABLE revision_claims (
  company_id BIGINT NOT NULL REFERENCES companies(id),
  document_id TEXT NOT NULL,
  revision INTEGER NOT NULL CHECK (revision > 0),
  operation TEXT NOT NULL CHECK (operation IN ('upsert','withdraw')),
  supplier TEXT,
  visibility TEXT CHECK (visibility IN ('operations','finance')),
  excerpt TEXT,
  PRIMARY KEY(company_id,document_id,revision)
);
CREATE TABLE documents (
  company_id BIGINT NOT NULL REFERENCES companies(id),
  document_id TEXT NOT NULL,
  revision INTEGER NOT NULL CHECK (revision > 0),
  operation TEXT NOT NULL CHECK (operation IN ('upsert','withdraw')),
  supplier TEXT,
  visibility TEXT CHECK (visibility IN ('operations','finance')),
  excerpt TEXT,
  is_withdrawn BOOLEAN NOT NULL,
  source_event_id TEXT NOT NULL,
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  PRIMARY KEY(company_id,document_id)
);
CREATE INDEX documents_supplier_idx ON documents(company_id,supplier);
