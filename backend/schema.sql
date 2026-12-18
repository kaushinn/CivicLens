CREATE TABLE IF NOT EXISTS reports (
        id text PRIMARY KEY, created timestamptz DEFAULT now(), category text NOT NULL,
        note text, impact text, priority text, status text DEFAULT 'Submitted',
        description text, analysis text, lat float8, lon float8, capture_lat float8,
        capture_lon float8, capture_time text, photo bytea NOT NULL);
ALTER TABLE reports
        ADD COLUMN IF NOT EXISTS suggested_priority text,
        ADD COLUMN IF NOT EXISTS priority_reason text,
        ADD COLUMN IF NOT EXISTS analysis_pending boolean NOT NULL DEFAULT false,
        ADD COLUMN IF NOT EXISTS officer_reviewed boolean NOT NULL DEFAULT false;
CREATE TABLE IF NOT EXISTS departments (id serial PRIMARY KEY, name text UNIQUE NOT NULL);
CREATE TABLE IF NOT EXISTS staff (
  id serial PRIMARY KEY, username text UNIQUE NOT NULL, password_hash text NOT NULL,
  role text NOT NULL CHECK(role IN ('admin','officer')), department_id integer REFERENCES departments,
  active boolean NOT NULL DEFAULT true, session_version integer NOT NULL DEFAULT 1);
ALTER TABLE reports
  ADD COLUMN IF NOT EXISTS request_key uuid UNIQUE,
  ADD COLUMN IF NOT EXISTS capture_accuracy float8,
  ADD COLUMN IF NOT EXISTS department_id integer REFERENCES departments,
  ADD COLUMN IF NOT EXISTS assignee integer REFERENCES staff,
  ADD COLUMN IF NOT EXISTS resolved_at timestamptz,
  ADD COLUMN IF NOT EXISTS resolution text,
  ADD COLUMN IF NOT EXISTS completion_photo bytea,
  ADD COLUMN IF NOT EXISTS demo boolean NOT NULL DEFAULT false,
  ADD COLUMN IF NOT EXISTS version integer NOT NULL DEFAULT 0;
CREATE TABLE IF NOT EXISTS events (
  id bigserial PRIMARY KEY, report_id text NOT NULL REFERENCES reports(id),
  at timestamptz NOT NULL DEFAULT now(), actor integer REFERENCES staff,
  public boolean NOT NULL, kind text NOT NULL, body text NOT NULL);
CREATE INDEX IF NOT EXISTS events_by_report ON events(report_id,at);
CREATE TABLE IF NOT EXISTS linked_reports (
  first_id text REFERENCES reports(id), second_id text REFERENCES reports(id),
  PRIMARY KEY(first_id,second_id), CHECK(first_id<second_id));
ALTER TABLE reports
  ADD COLUMN IF NOT EXISTS reporter_name text,
  ADD COLUMN IF NOT EXISTS reporter_phone text,
  ADD COLUMN IF NOT EXISTS reporter_email text;

ALTER TABLE reports
  ADD COLUMN IF NOT EXISTS suggested_team text,
  ADD COLUMN IF NOT EXISTS team_reason text,
  ADD COLUMN IF NOT EXISTS followup text,
  ADD COLUMN IF NOT EXISTS citizen_answer text,
  ADD COLUMN IF NOT EXISTS visual_key text,
  ADD COLUMN IF NOT EXISTS public_pair boolean NOT NULL DEFAULT false,
  ADD COLUMN IF NOT EXISTS repair_review text,
  ADD COLUMN IF NOT EXISTS repair_pending boolean NOT NULL DEFAULT false;

CREATE TABLE IF NOT EXISTS staff_ai_requests (
  id bigserial PRIMARY KEY,
  report_id text NOT NULL REFERENCES reports ON DELETE CASCADE,
  actor integer NOT NULL REFERENCES staff,
  kind text NOT NULL CHECK (kind IN ('draft','match')),
  instruction text NOT NULL,
  related_id text REFERENCES reports ON DELETE CASCADE,
  result text,
  created timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS pending_staff_ai ON staff_ai_requests(id) WHERE result IS NULL;
ALTER TABLE reports
  ADD COLUMN IF NOT EXISTS embedding bytea,
  ADD COLUMN IF NOT EXISTS embedding_retry timestamptz;
ALTER TABLE reports ADD COLUMN IF NOT EXISTS visual_terms text;
