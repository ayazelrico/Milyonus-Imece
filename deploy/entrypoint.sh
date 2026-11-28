#!/bin/sh
# Production image entrypoint. Dev auth is refused so a copied env file cannot
# turn off the secret and cookie checks.
set -e
if [ "${MILYONUS_WEB_DEV_AUTH:-0}" = "1" ]; then
  echo "milyonus: refusing to start because MILYONUS_WEB_DEV_AUTH=1 is set in the production image." >&2
  exit 78
fi
exec milyonus "$@"
