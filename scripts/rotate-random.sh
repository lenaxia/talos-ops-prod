#!/usr/bin/env bash
# rotate-random.sh — one-sided sops secret rotation (random value).
# Called by rotate-secret.sh (catalog: handler=random) or directly:
#   rotate-random.sh <sops-file> <stringData-key> <flux-ks> [length]
# Generates a random alphanumeric value, $SOPS_BIN --set's it, pushes, and
# reconciles the owning Kustomization. Pods restart via Stakater Reloader
# (envFrom consumers) or helm upgrade (substituted values).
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


FILE="${1:-}" KEY="${2:-}" KS="${3:-}" LEN="${4:-48}"
[ -n "$FILE" ] && [ -n "$KEY" ] && [ -n "$KS" ] || {
  echo "usage: $0 <sops-file> <stringData-key> <flux-ks> [length]" >&2; exit 1; }

REPO="$(git rev-parse --show-toplevel)"
cd "$REPO"

# pick the sops key the way direnv does (vault/tmpfs via sops-key,
# local fallback; the file's path selects the scope at encrypt time)
if command -v sops-key >/dev/null 2>&1; then
  export SOPS_AGE_KEY_FILE="$(sops-key all 2>/dev/null || echo "$SOPS_AGE_KEY_FILE")"
fi

# scope key resolution for decrypt/edit: try local keys, then all-scope cache
NEW=$(python3 -c "import secrets, string; print(''.join(secrets.choice(string.ascii_letters + string.digits) for _ in range($LEN)))")
[ "${#NEW}" = "$LEN" ] || { echo "failed to generate random value" >&2; exit 1; }

$SOPS_BIN --set "[\"stringData\"][\"$KEY\"] \"$NEW\"" "$FILE"
unset NEW

sops -d "$FILE" | python3 -c "
import sys, yaml
d = yaml.safe_load(sys.stdin)['stringData']
assert '$KEY' in d and len(d['$KEY']) >= 8, 'key missing after set'
print('verified: $KEY updated')" 2>/dev/null

git add "$FILE"
git commit -q -m "rotate: $KEY (scripts/rotate-random.sh)"
git push -q origin "$(git rev-parse --abbrev-ref HEAD)"

echo "reconciling $KS"
timeout 120 flux --kubeconfig "$REPO/kubeconfig" reconcile ks "$KS" -n flux-system --with-source >/dev/null
echo "DONE — $KEY rotated in ${FILE#./} (Reloader/helm picks it up)"
