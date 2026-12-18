# Run from the project's root directory.
set -a
source .env
set +a
export PGHOST=127.0.0.1 PGPORT=55433 PGDATABASE=civic PGUSER=civic PGPASSWORD="$DB_PASSWORD"
export AI_PROVIDER=ollama OLLAMA_BASE_URL=http://127.0.0.1:11434
