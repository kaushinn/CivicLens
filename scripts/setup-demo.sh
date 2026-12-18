#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
docker info >/dev/null
if [[ ! -f .env ]]; then
  if docker volume inspect "$(basename "$PWD" | tr '[:upper:]' '[:lower:]')_reports" >/dev/null 2>&1; then
    echo "Open the original CivicLens project with its .env to reuse the existing database."; exit 1
  fi
  (umask 077; { echo "DB_PASSWORD=$(openssl rand -hex 24)"; echo "SECRET_KEY=$(openssl rand -hex 32)"; echo "OFFICER_PASSWORD=$(openssl rand -hex 10)"; } > .env)
fi
brew list --versions python@3.13 >/dev/null || brew install python@3.13
command -v ollama >/dev/null || brew install ollama
"$(brew --prefix python@3.13)/bin/python3.13" -m venv .venv-native
.venv-native/bin/python -m pip install -r requirements.txt
npm install --no-audit --no-fund
mkdir -p static/leaflet
cp -R node_modules/leaflet/dist/. static/leaflet/
npm run build
docker compose stop app worker ollama
docker compose -f compose.yaml -f compose.dev.yaml up -d --wait db
echo "Ready. Run bash scripts/run-demo.sh in your VS Code terminal."
