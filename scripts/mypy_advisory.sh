#!/usr/bin/env bash
# Contrôle strict (pyproject.toml) mais sortie toujours 0 : indicatif, ne bloque pas.
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
.venv/bin/mypy sido_bot "$@"
exit 0
