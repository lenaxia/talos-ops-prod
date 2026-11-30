#!/usr/bin/env bash
# rotate-oidc-secret.sh — one-click rotation of an Authelia OIDC client secret.
#
# What it does (for client <id>, e.g. "grafana"):
#   1. generates a fresh random secret + argon2id digest inside the running
#      authelia container (never touches argv/env of other processes)
#   2. updates BOTH sides in kubernetes/flux/vars/secret.sops.yaml:
#        SECRET_<ID>_OAUTH_CLIENT_SECRET         (plaintext — injected into
#                                                 the client app via flux
#                                                 substitution)
#        SECRET_<ID>_OAUTH_CLIENT_SECRET_HASHED  (digest — rendered into the
#                                                 authelia OIDC client config)
#   3. commits + pushes
#   4. reconciles: root cluster ks (applies cluster-secrets) -> authelia ks
#      -> the client app's ks
#   5. prints verification steps
#
# Usage: scripts/rotate-oidc-secret.sh <client-id> [--dry-run]
#
# The operator never sees the new secret — it only ever exists in the
# sops file and the running apps. A brief SSO window exists between the
# authelia and client reconciles; harmless for a single user.
set -euo pipefail

# sops CLI pin: /usr/local/bin/sops (3.13.3) dropped the --set/--unset flag
# form; the brew build keeps it. Resolve a binary that supports the flags.
SOPS_BIN="${SOPS_BIN:-}"
if [ -z "$SOPS_BIN" ]; then
  for _c in sops /home/linuxbrew/.linuxbrew/bin/sops /usr/local/bin/sops; do
    command -v "$_c" >/dev/null 2>&1 || continue
    "$_c" --help 2>&1 | grep -q -- '--set' && SOPS_BIN="$_c" && break
  done
fi
[ -n "$SOPS_BIN" ] || { echo "no sops with --set support found" >&2; exit 1; }


CID="${1:-}"
DRY_RUN=false
[ "${2:-}" = "--dry-run" ] && DRY_RUN=true
[ -n "$CID" ] || { echo "usage: $0 <client-id> [--dry-run]" >&2; exit 1; }

REPO="$(git rev-parse --show-toplevel)"
VARS="$REPO/kubernetes/flux/vars/secret.sops.yaml"
KUBECTL=(kubectl --kubeconfig "$REPO/kubeconfig")
# catalog may override the vars key prefix (e.g. llmsafespaces -> LLMSPACES)
UPPER=$(python3 - "$REPO/scripts/rotation-catalog.yaml" "oidc-$CID" <<'PYEOF2'
import sys, yaml
e = (yaml.safe_load(open(sys.argv[1])).get("secrets") or {}).get(sys.argv[2]) or {}
p = (e.get("params") or {})
cid = p.get("client-id", sys.argv[2].replace("oidc-",""))
print(p.get("vars-prefix", cid.upper().replace("-","_")), end="")
PYEOF2
)
PLAIN="SECRET_${UPPER}_OAUTH_CLIENT_SECRET"
HASH="SECRET_${UPPER}_OAUTH_CLIENT_SECRET_HASHED"
fail() { echo "rotate-oidc: $*" >&2; exit 1; }

# sops key for the vars file (talos scope) — sops-key (vault/tmpfs)
# or the local fallback, then direnv-style resolution.
if command -v sops-key >/dev/null 2>&1; then
  export SOPS_AGE_KEY_FILE="$(sops-key talos 2>/dev/null || echo "$HOME/.config/sops-age/talos.key")"
else
  export SOPS_AGE_KEY_FILE="${SOPS_AGE_KEY_FILE:-$HOME/.config/sops-age/talos.key}"
fi
[ -f "$SOPS_AGE_KEY_FILE" ] || fail "talos age key not found ($SOPS_AGE_KEY_FILE)"

# 1. validate the client exists (the digest side always lives in the vars
# file; the plaintext side depends on the mode — see BWS_KEY below)
KEYS=$(sops -d "$VARS" | grep -oE '^\s+[A-Z_0-9]+:' | tr -d ' :' | sort)
echo "$KEYS" | grep -qx "$HASH"   || fail "$HASH not in vars secret"

# 2. generate fresh secret + digest inside authelia
POD=$("${KUBECTL[@]}" get pods -n networking -l app.kubernetes.io/instance=authelia -o jsonpath='{.items[0].metadata.name}')
[ -n "$POD" ] || fail "no authelia pod found"
OUT=$("${KUBECTL[@]}" exec -n networking "$POD" -- authelia crypto hash generate argon2 --random --random.length 64 2>&1)
NEW_SECRET=$(printf '%s\n' "$OUT" | awk -F': ' '/^Random Password:/{print $2}')
NEW_HASH=$(printf '%s\n' "$OUT"   | awk -F': '  '/^Digest:/{print $2}')
[ -n "$NEW_SECRET" ] && [ -n "$NEW_HASH" ] || fail "could not parse authelia crypto output"
case "$NEW_HASH" in '$argon2id$'*) ;; *) fail "unexpected digest format: ${NEW_HASH:0:12}";; esac
echo "generated: 64-char alphanumeric secret + argon2id digest (not displayed)"

# ESO mode: if the catalog entry carries a bws-key, the client app reads the
# plaintext from Bitwarden Secrets Manager (ExternalSecret), so rotation
# pushes the plaintext there and updates only the digest in the vars file.
BWS_KEY=$(python3 - "$REPO/scripts/rotation-catalog.yaml" "oidc-$CID" <<'PYEOF'
import sys, yaml
e = (yaml.safe_load(open(sys.argv[1])).get("secrets") or {}).get(sys.argv[2]) or {}
print((e.get("params") or {}).get("bws-key", ""), end="")
PYEOF
)
if [ -z "$BWS_KEY" ]; then
  # sops mode: plaintext must exist in the vars file
  echo "$KEYS" | grep -qx "$PLAIN"  || fail "$PLAIN not in vars secret — is '$CID' a known client? (ESO mode needs a bws-key catalog param)"
fi

if $DRY_RUN; then
  if [ -n "$BWS_KEY" ]; then
    echo "DRY-RUN: would push plaintext to BWS '$BWS_KEY' and set $HASH in $VARS"
  else
    echo "DRY-RUN: would set $PLAIN and $HASH in $VARS"
  fi
  echo "digest prefix: ${NEW_HASH:0:40}..."
  exit 0
fi

# 3. set both values (path under repo root so sops creation rules match)
cd "$REPO"
if [ -n "$BWS_KEY" ]; then
  export BWS_ACCESS_TOKEN="${BWS_ACCESS_TOKEN:-$(cat "${HOME}"/.config/bws/*.token 2>/dev/null | head -1)}"
  [ -n "${BWS_ACCESS_TOKEN:-}" ] || fail "BWS token not found (BWS_ACCESS_TOKEN or ~/.config/bws/*.token)"
  PROJECT_ID=$(awk '/projectID:/{print $2}' kubernetes/apps/flux-system/external-secrets/config/cluster-secret-store.yaml | head -1)
  [ -n "$PROJECT_ID" ] || fail "projectID not found in cluster-secret-store.yaml"
  SEC_ID=$(bws secret list --output json | python3 -c "import json,sys; print(next((s['id'] for s in json.load(sys.stdin) if s['key']=='$BWS_KEY'),''))")
  if [ -n "$SEC_ID" ]; then
    bws secret edit "$SEC_ID" --key "$BWS_KEY" --value "$NEW_SECRET" --output none >/dev/null
  else
    # -- so a value with a leading dash is never parsed as a flag
    bws secret create --note "rotate: oidc-$CID" --output none -- "$BWS_KEY" "$NEW_SECRET" "$PROJECT_ID" >/dev/null
  fi
  echo "pushed plaintext to BWS '$BWS_KEY' (ESO syncs to the client app)"
  $SOPS_BIN --set "[\"stringData\"][\"$HASH\"] \"$NEW_HASH\"" "$VARS"
else
  $SOPS_BIN --set "[\"stringData\"][\"$PLAIN\"] \"$NEW_SECRET\"" "$VARS"
  $SOPS_BIN --set "[\"stringData\"][\"$HASH\"] \"$NEW_HASH\"" "$VARS"
fi

# 4. verify (structure only, no values)
if [ -n "$BWS_KEY" ]; then
  sops -d "$VARS" | python3 -c "
import sys, yaml
d = yaml.safe_load(sys.stdin)['stringData']
assert d['$HASH'].startswith('\$argon2id\$'), 'digest mismatch'
print('verified: digest updated in-place (plaintext side: BWS)')"
else
  sops -d "$VARS" | python3 -c "
import sys, yaml
d = yaml.safe_load(sys.stdin)['stringData']
assert d['$PLAIN'] == '$NEW_SECRET', 'plaintext mismatch'
assert d['$HASH'].startswith('\$argon2id\$'), 'digest mismatch'
print('verified: both keys updated in-place')"
fi
unset NEW_SECRET NEW_HASH

# 5. commit + push
git add "$VARS"
git commit -q -m "rotate(oidc): $CID client secret (scripts/rotate-oidc-secret.sh)"
git push -q origin "$(git rev-parse --abbrev-ref HEAD)"

# 6. reconcile chain: cluster (applies cluster-secrets) -> authelia -> client
# client ks: catalog param wins — grep can't see placeholders inside
# encrypted sops files (komga's application.yml class)
CLIENT_KS=$(python3 - "$REPO/scripts/rotation-catalog.yaml" "oidc-$CID" <<'PYEOF3'
import sys, yaml
e = (yaml.safe_load(open(sys.argv[1])).get("secrets") or {}).get(sys.argv[2]) or {}
print((e.get("params") or {}).get("ks", ""), end="")
PYEOF3
)
CLIENT_APP_DIR=""
if [ -z "$CLIENT_KS" ]; then
  CLIENT_APP_DIR=$(grep -rl "SECRET_${UPPER}_OAUTH_CLIENT_SECRET\b" kubernetes/apps/*/ --include='*.yaml' 2>/dev/null | grep -v authelia | head -1 | xargs dirname 2>/dev/null || true)
fi
APP_REL=${CLIENT_APP_DIR#"$REPO"/}
if [ -z "$CLIENT_KS" ]; then
  CLIENT_KS=$("${KUBECTL[@]}" get ks -n flux-system -o json 2>/dev/null | python3 -c "
import json, sys
rel = '$APP_REL'
for k in json.load(sys.stdin)['items']:
    if rel and rel in (k['spec'].get('path') or ''):
        print(k['metadata']['name']); break")
fi

echo "reconciling: cluster-secrets -> authelia -> ${CLIENT_KS:-<client ks not found, reconcile manually>}"
timeout 120 flux --kubeconfig "$REPO/kubeconfig" reconcile ks cluster -n flux-system --with-source >/dev/null
timeout 120 flux --kubeconfig "$REPO/kubeconfig" reconcile ks cluster-networking-authelia -n flux-system >/dev/null
if [ -n "$CLIENT_KS" ]; then
  timeout 120 flux --kubeconfig "$REPO/kubeconfig" reconcile ks "$CLIENT_KS" -n flux-system >/dev/null
fi

# 7. status
sleep 20
"${KUBECTL[@]}" get hr -n networking authelia -o jsonpath='authelia hr: {.status.conditions[?(@.type=="Ready")].status}{"\n"}' 2>/dev/null
if [ -n "$CLIENT_KS" ]; then
  CLIENT_NS=$(printf '%s' "$APP_REL" | cut -d/ -f3)
"${KUBECTL[@]}" get pods -n "$CLIENT_NS" -o jsonpath='{range .items[*]}{.metadata.name}{" ready="}{.status.containerStatuses[0].ready}{"\n"}{end}' 2>/dev/null | tail -3
fi
echo
echo "DONE. Verify by logging into the $CID app via SSO (old sessions may need re-login)."
echo "If login fails: check authelia logs for client-secret errors, and that the client ks reconciled."
