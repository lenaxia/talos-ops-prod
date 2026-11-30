#!/usr/bin/env bash
# rotate-bws.sh — one-sided random rotation of an ESO/BWS-managed secret.
# Called by rotate-secret.sh (catalog: handler=bws) or directly:
#   rotate-bws.sh <bws-key> [length]
# Generates a random alphanumeric value, pushes it to the Bitwarden Secrets
# Manager project backing the ClusterSecretStore `bws`, and prints only the
# length and a hash prefix. The plaintext value is never echoed, logged, or
# written to disk. ESO refreshes the in-cluster Secret within its
# refreshInterval (30m); Reloader restarts annotated consumers.
set -euo pipefail

KEY="${1:-}" LEN="${2:-48}"
[ -n "$KEY" ] || { echo "usage: $0 <bws-key> [length]" >&2; exit 1; }

export BWS_ACCESS_TOKEN="${BWS_ACCESS_TOKEN:-}"
if [ -z "$BWS_ACCESS_TOKEN" ]; then
  TOKEN_FILE="$(ls "${HOME}"/.config/bws/*.token 2>/dev/null | head -1 || true)"
  [ -n "$TOKEN_FILE" ] || { echo "no BWS_ACCESS_TOKEN or ~/.config/bws/*.token" >&2; exit 1; }
  BWS_ACCESS_TOKEN="$(cat "$TOKEN_FILE")"
  export BWS_ACCESS_TOKEN
fi

SECRET_ID="$(bws secret list --output json |
  python3 -c "
import json, sys
matches = [s['id'] for s in json.load(sys.stdin) if s['key'] == '$KEY']
print(matches[0] if len(matches) == 1 else ('' if not matches else 'AMBIGUOUS'), end='')")"
[ -n "$SECRET_ID" ] || { echo "BWS secret '$KEY' not found (or ambiguous) — create it first, see secret-rotation-runbook.md" >&2; exit 1; }
[ "$SECRET_ID" != "AMBIGUOUS" ] || { echo "multiple BWS secrets named '$KEY'" >&2; exit 1; }

NEW=$(python3 -c "import secrets, string; print(''.join(secrets.choice(string.ascii_letters + string.digits) for _ in range($LEN)))")
[ "${#NEW}" = "$LEN" ] || { echo "failed to generate random value" >&2; exit 1; }

# -o none: the edit response would otherwise echo the new value to stdout
bws secret edit "$SECRET_ID" --key "$KEY" --value "$NEW" --output none >/dev/null
FP="$(printf '%s' "$NEW" | sha256sum | cut -c1-12)"
unset NEW

echo "rotated BWS secret '$KEY' (len=$LEN, fp=$FP) — ESO syncs within 30m, Reloader restarts consumers"
