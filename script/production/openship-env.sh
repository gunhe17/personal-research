#!/bin/sh
set -eu

PROJECT="${1:?usage: sh script/production/openship-env.sh <openship project id>}"

ROOT="$(git rev-parse --show-toplevel)"

ENV="$(sh "$ROOT/script/env-generate.sh" production)"

# #
# push

push() {
  secret="$1"
  set --
  while IFS= read -r line; do
    case "$line" in
      "" | "#"* ) continue ;;
    esac
    [ -n "${line#*=}" ] || continue
    case "${line%%=*}" in
      *PASSWORD* | *KEY* | *TOKEN* ) [ "$secret" = yes ] || continue ;;
      * ) [ "$secret" = no ] || continue ;;
    esac
    set -- "$@" --set "$line"
  done < "$ENV"
  [ "$#" -gt 0 ] || return 0
  if [ "$secret" = yes ]; then
    set -- "$@" --secret
  fi
  openship project env set "$PROJECT" --environment production "$@"
}

push no
push yes

echo "$ENV"
