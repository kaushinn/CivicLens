#!/bin/sh
set -eu
cd "$(dirname "$0")"
docker compose run --rm --no-deps app python -m unittest discover -s tests -v
