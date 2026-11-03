#!/bin/sh
set -eu

ENVIRONMENT="${1:?usage: sh script/env-generate.sh <develop|production>}"

ROOT="$(git rev-parse --show-toplevel)"

EXAMPLE="$ROOT/.env/.env.$ENVIRONMENT.example"
ENV="$ROOT/.env/.env.$ENVIRONMENT"

# #
# generate

if [ ! -f "$ENV" ]; then
  cp "$EXAMPLE" "$ENV"
  chmod 600 "$ENV"
fi

while grep -q '__RANDOM__' "$ENV"; do
  sed -i.bak "1,/__RANDOM__/s/__RANDOM__/$(openssl rand -hex 24)/" "$ENV"
done

while grep -q '__FERNET__' "$ENV"; do
  sed -i.bak "1,/__FERNET__/s/__FERNET__/$(openssl rand -base64 32 | tr '+/' '-_')/" "$ENV"
done

rm -f "$ENV.bak"

echo "$ENV"
