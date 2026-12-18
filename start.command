#!/bin/sh
set -eu
cd "$(dirname "$0")"
if ! docker info >/dev/null 2>&1; then
  open -a Docker || true
  echo "Waiting for Docker Desktop. Open Docker from Applications if prompted."
  count=0
  until docker info >/dev/null 2>&1; do
    count=$((count+1))
    if [ "$count" -ge 40 ]; then echo "Start Docker Desktop, then reopen this launcher."; exit 1; fi
    sleep 3
  done
fi
if [ ! -f .env ]; then
  umask 077
  { echo "DB_PASSWORD=$(openssl rand -hex 24)"; echo "SECRET_KEY=$(openssl rand -hex 32)"; echo "OFFICER_PASSWORD=$(openssl rand -hex 8)"; } > .env
fi
docker compose up -d
for attempt in $(seq 1 60); do
  if curl -fsS http://127.0.0.1:8080/api/health >/dev/null 2>&1; then
    echo "CivicLens is ready at http://localhost:8080"
    sed -n 's/^OFFICER_PASSWORD=/Initial admin password: /p' .env
    open http://localhost:8080/municipal
    exit 0
  fi
  sleep 2
done
docker compose logs --tail=30 app
exit 1
