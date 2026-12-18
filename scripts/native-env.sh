# Sourced by the macOS development scripts after they enter the project root.
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
export PGHOST="$HOME/Library/Application Support/CivicLensNative/socket"
export PGPORT=55432 PGUSER=civic PGDATABASE=civic
NATIVE_HOME="${PGHOST%/socket}"
PG_BIN="$(brew --prefix postgresql@17)/bin"
export AI_PROVIDER=ollama OLLAMA_BASE_URL=http://127.0.0.1:11434
local_db() {
  mkdir -p "$PGHOST"
  chmod 700 "$NATIVE_HOME" "$PGHOST"
  if [ ! -f "$NATIVE_HOME/db/PG_VERSION" ]; then
    "$PG_BIN/initdb" -D "$NATIVE_HOME/db" -U "$PGUSER" -A trust --encoding=UTF8 >/dev/null
  fi
  if ! "$PG_BIN/pg_ctl" -D "$NATIVE_HOME/db" status >/dev/null; then
    "$PG_BIN/pg_ctl" -D "$NATIVE_HOME/db" -l "$NATIVE_HOME/postgres.log" -w start \
      -o "-p $PGPORT -c listen_addresses='' -k '$PGHOST' -c unix_socket_permissions=0700"
  fi
  if ! "$PG_BIN/psql" -d postgres -tAc "SELECT 1 FROM pg_database WHERE datname='civic'" | grep -qx 1; then
    "$PG_BIN/createdb" civic
  fi
}
