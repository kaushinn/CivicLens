#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
project="$PWD"
[[ -x .venv-native/bin/gunicorn && -f .env ]] || { echo "First run bash scripts/setup-demo.sh"; exit 1; }
source scripts/hybrid-env.sh
if [[ ! -x .venv-native/visual-features || scripts/visual-features.swift -nt .venv-native/visual-features ]]; then
  if ! xcrun swiftc -O scripts/visual-features.swift -o .venv-native/visual-features; then
    echo "Apple Vision unavailable. Nearby cases will use image appearance ranking."
  fi
fi
docker compose -f compose.yaml -f compose.dev.yaml up -d --wait db
device=$(networksetup -listallhardwareports | awk '/Hardware Port: (Wi-Fi|AirPort)/ {getline; print $2; exit}')
ip=$(ipconfig getifaddr "${device:-en0}") || { echo "Connect your Mac to Wi-Fi first."; exit 1; }
source "$project/scripts/phone-cert.sh"
certdir="$PWD"
cd "$project"
for port in 8081 8444; do
  if lsof -nP -iTCP:$port -sTCP:LISTEN >/dev/null; then echo "Port $port is in use. Stop the previous development session first."; exit 1; fi
done
children=()
stop(){ for child in "${children[@]:-}"; do if [[ -n "$child" ]]; then kill "$child" 2>/dev/null || true; fi; done; }
trap stop EXIT
trap 'exit 130' INT TERM
if ! curl -fsS --max-time 2 "$OLLAMA_BASE_URL/api/version" >/dev/null 2>&1; then
  ollama serve & children+=("$!")
fi
node_modules/.bin/esbuild src/main.jsx --bundle --sourcemap --watch=forever --outfile=static/app.js & children+=("$!")
.venv-native/bin/python worker.py & children+=("$!")
.venv-native/bin/gunicorn --certfile "$certdir/server.crt" --keyfile "$certdir/server.key" --bind "$ip:8444" --threads 4 phone_app:citizen_app & children+=("$!")
.venv-native/bin/python -m flask --app server:app run --port=8081 --host=127.0.0.1 --reload & children+=("$!")
for attempt in {1..30}; do
  if curl --noproxy '*' -fsS http://127.0.0.1:8081/api/health >/dev/null 2>&1 && curl --noproxy '*' --cacert "$certdir/ca.pem" -fsS "https://$ip:8444/citizen" >/dev/null 2>&1; then
    echo "Mac officer dashboard: http://localhost:8081/municipal"
    echo "Phone citizen portal: https://$ip:8444/citizen"
    echo "For a new phone, install and trust $certdir/CivicLens-phone.cer"
    open http://localhost:8081/municipal
    wait
    exit
  fi
  sleep 1
done
echo "Startup failed. See the service messages above."; exit 1
