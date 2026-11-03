#!/bin/sh
set -eu

ROOT="$(git rev-parse --show-toplevel)"

ENV="$(sh "$ROOT/script/env-generate.sh" production)"
DOCKER="$ROOT/.docker/docker-compose.production.yml"

docker compose \
  --env-file "$ENV" \
  -f "$DOCKER" \
  build --no-cache
