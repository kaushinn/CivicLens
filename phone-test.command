#!/bin/bash
set -eu
cd "$(dirname "$0")"
if [ ! -f compose.yaml ]; then cd "$HOME/Desktop/CivicLens"; fi
app=$(docker compose ps -q app)
if [ -z "$app" ]; then echo "Open start.command in CivicLens first."; exit 1; fi
device=$(networksetup -listallhardwareports | awk '/Hardware Port: (Wi-Fi|AirPort)/ {getline; print $2; exit}')
ip=$(ipconfig getifaddr "${device:-en0}") || { echo "Connect your Mac to Wi-Fi and try again."; exit 1; }
network=$(docker inspect -f '{{range $k,$v := .NetworkSettings.Networks}}{{println $k}}{{end}}' "$app" | head -n1)
source "$PWD/scripts/phone-cert.sh"
cat > nginx.conf <<'CONF'
events {}
http {
  server {
    listen 8443 ssl;
    ssl_certificate /tls/server.crt;
    ssl_certificate_key /tls/server.key;
    client_max_body_size 10m;
    location = / { return 302 /citizen; }
    location = /citizen { proxy_pass http://app:8080; }
    location /static/ { proxy_pass http://app:8080; }
    location = /api/reports { limit_except POST { deny all; } proxy_pass http://app:8080; }
    location /api/track/ { limit_except GET { deny all; } proxy_pass http://app:8080; }
    location = /api/places { limit_except GET { deny all; } proxy_pass http://app:8080; }
    location = /api/health { proxy_pass http://app:8080; }
    location / { return 404; }
  }
}
CONF
name="civiclens-phone-test"
if docker container inspect "$name" >/dev/null 2>&1; then
  owner=$(docker inspect -f '{{index .Config.Labels "civiclens.phone.project"}}' "$name")
  if [ "$owner" != "$network" ]; then echo "Another project uses $name."; exit 1; fi
  docker rm -f "$name" >/dev/null
fi
docker run -d --name "$name" --label "civiclens.phone.project=$network" --network "$network" -p "$ip:8443:8443" -v "$state:/tls:ro" nginx:stable-alpine nginx -c /tls/nginx.conf -g 'daemon off;'
url="https://$ip:8443"
curl --noproxy '*' --cacert ca.pem -fsS --retry 8 --retry-connrefused --retry-delay 1 "$url/api/health" >/dev/null
echo "Phone address: $url/citizen"
echo "Send CivicLens-phone.cer to your phone and install it. Keep both devices on the same Wi-Fi."
echo "To stop phone access: docker stop $name"
open -R "$state/CivicLens-phone.cer"
