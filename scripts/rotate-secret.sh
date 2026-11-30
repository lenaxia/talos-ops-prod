#!/usr/bin/env bash
# rotate-secret.sh — catalog-driven secret rotation dispatcher.
#
#   rotate-secret.sh <identifier> [--dry-run]   rotate one secret
#   rotate-secret.sh --list                     list catalog entries
#
# The catalog (scripts/rotation-catalog.yaml) maps identifiers to
# handlers; handlers are scripts in this directory. When BWS lands,
# vault secret notes carry pointers: "rotate: <identifier>".
set -euo pipefail

REPO="$(git rev-parse --show-toplevel)"
CATALOG="$REPO/scripts/rotation-catalog.yaml"
DRY_RUN=false
ID="${1:-}"
[ "${2:-}" = "--dry-run" ] && DRY_RUN=true

dispatch() {
  python3 - "$CATALOG" "$ID" "$DRY_RUN" <<'EOF'
import sys, yaml, subprocess, os
catalog, ident, dry = sys.argv[1], sys.argv[2], sys.argv[3] == "true"
entry = yaml.safe_load(open(catalog))["secrets"].get(ident)
if not entry:
    print(f"rotate-secret: unknown identifier '{ident}' (see --list)", file=sys.stderr); sys.exit(1)
h, p = entry["handler"], entry.get("params", {})
reldir = os.path.dirname(os.path.abspath(catalog))
if h == "oidc":
    cmd = [f"{reldir}/rotate-oidc-secret.sh", p["client-id"]] + (["--dry-run"] if dry else [])
elif h == "random":
    cmd = [f"{reldir}/rotate-random.sh", p["file"], p["key"], p["ks"], str(p.get("length", 48))]
    if dry: print(f"DRY-RUN: would run: {' '.join(cmd)}"); sys.exit(0)
elif h == "manual":
    print(f"manual procedure — see docs/secret-rotation-runbook.md ({p.get('ref','')})"); sys.exit(0)
else:
    print(f"rotate-secret: unknown handler '{h}'", file=sys.stderr); sys.exit(1)
os.execv(cmd[0], cmd)
EOF
}

case "${1:-}" in
  --list)
    python3 - "$CATALOG" <<'EOF'
import sys, yaml
for name, e in yaml.safe_load(open(sys.argv[1]))["secrets"].items():
    p = e.get("params", {})
    extra = p.get("client-id") or p.get("key") or p.get("ref") or ""
    print(f"  {name:28s} {e['handler']:7s} {extra}")
EOF
    ;;
  "")
    echo "usage: $0 <identifier> [--dry-run] | --list" >&2; exit 1 ;;
  *)
    dispatch ;;
esac
