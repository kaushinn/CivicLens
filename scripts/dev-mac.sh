#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
if [ ! -x .venv-native/bin/python ] || [ ! -f static/leaflet/leaflet.js ]; then
  echo "Run bash scripts/setup-mac.sh once in this project's terminal."; exit 1
fi
source scripts/native-env.sh
local_db
set -a
source "$NATIVE_HOME/config"
set +a
port=8081
if lsof -nP -iTCP:$port -sTCP:LISTEN >/dev/null; then echo "Port $port is in use. Stop the previous CivicLens development session."; exit 1; fi
children=()
stop_children(){ for child in "${children[@]:-}"; do if [ -n "$child" ]; then kill "$child" 2>/dev/null || true; fi; done; }
trap stop_children EXIT
trap 'exit 130' INT TERM
if ! curl -fsS --max-time 2 "$OLLAMA_BASE_URL/api/version" >/dev/null 2>&1; then
  ollama serve > "$NATIVE_HOME/ollama.log" 2>&1 &
  children+=("$!")
fi
node_modules/.bin/esbuild src/main.jsx --bundle --sourcemap --watch=forever --outfile=static/app.js &
children+=("$!")
.venv-native/bin/python worker.py &
children+=("$!")
echo "Login: admin. Initial native password is in $NATIVE_HOME/config."
echo "CivicLens: http://localhost:$port (Ctrl+C to stop)"
.venv-native/bin/python -m flask --app server:app run --host=127.0.0.1 --port="$port" --reload
