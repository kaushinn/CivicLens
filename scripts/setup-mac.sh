#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
for tool in brew node npm; do command -v "$tool" >/dev/null || { echo "$tool is required."; exit 1; }; done
brew list --versions postgresql@17 >/dev/null || brew install postgresql@17
brew list --versions python@3.13 >/dev/null || brew install python@3.13
if ! command -v ollama >/dev/null; then brew install ollama; fi
source scripts/native-env.sh
local_db
"$(brew --prefix python@3.13)/bin/python3.13" -m venv .venv-native
.venv-native/bin/python -m pip install -r requirements.txt
npm install --no-audit --no-fund
mkdir -p static/leaflet
cp -R node_modules/leaflet/dist/. static/leaflet/
npm run build
if [ ! -f "$NATIVE_HOME/config" ]; then
  (umask 077
   { echo "SECRET_KEY=$(openssl rand -hex 32)"; echo "OFFICER_PASSWORD=$(openssl rand -hex 10)"; } > "$NATIVE_HOME/config")
fi
echo "Native setup complete. Press F5 in VS Code to start CivicLens."
echo "For the first native AI download, run 'ollama pull gemma3:4b' in another terminal after starting the app."
