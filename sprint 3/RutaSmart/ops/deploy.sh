#!/usr/bin/env bash
set -euo pipefail

environment="${1:-}"
if [[ "$environment" != "staging" && "$environment" != "production" ]]; then
  echo "Uso: ./ops/deploy.sh staging|production" >&2
  exit 2
fi

env_file=".env.$environment"
if [[ ! -f "$env_file" ]]; then
  echo "Copia $env_file.example a $env_file y configura secretos únicos." >&2
  exit 2
fi

docker compose --project-name "rutasmart-$environment" --env-file "$env_file" up --build -d
