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
elif h == "bws":
    cmd = [f"{reldir}/rotate-bws.sh", p["bws-key"], str(p.get("length", 48))]
    if dry: print(f"DRY-RUN: would run: {' '.join(cmd)}"); sys.exit(0)
elif h == "litellm":
    cmd = [f"{reldir}/rotate-litellm-key.sh", "rotate", p["key"], "--test"]
    if p.get("deliver"): cmd += ["--deliver", p["deliver"]]
    if p.get("days") is not None: cmd += ["--days", str(p["days"])]
    if p.get("delete-old", False): cmd += ["--delete-old"]
    if dry: print(f"DRY-RUN: would run: {' '.join(cmd)}"); sys.exit(0)
elif h == "manual":
    print(f"manual procedure — see docs/secret-rotation-runbook.md ({p.get('ref','')})"); sys.exit(0)
else:
    print(f"rotate-secret: unknown handler '{h}'", file=sys.stderr); sys.exit(1)
os.execv(cmd[0], cmd)
EOF
}

audit() {
  python3 - "$CATALOG" "$REPO" <<'EOF2'
import sys, yaml, re
catalog, repo = sys.argv[1], sys.argv[2]
entries = yaml.safe_load(open(catalog))["secrets"]
oidc = {e["params"]["client-id"] for e in entries.values() if e["handler"] == "oidc"}
hr = open(f"{repo}/kubernetes/apps/networking/authelia/app/helm-release.yaml").read()
# OIDC clients moved to the BWS-backed authelia-oidc-clients secret (valuesFrom);
# the live ESO-synced copy is the source of truth — fall back to the helm-release
# grep for pre-cutover checkouts
import subprocess
live = set()
try:
    out = subprocess.run(["kubectl", "-n", "networking", "get", "secret", "authelia-oidc-clients",
                          "-o", "jsonpath={.data.clients\\.yaml}"], capture_output=True, text=True, timeout=30)
    if out.returncode == 0 and out.stdout:
        import base64
        clients = base64.b64decode(out.stdout).decode()
        live = set(re.findall(r"client_id: ([a-z0-9-]+)", clients))
except Exception:
    pass
if not live:
    live = set(re.findall(r"client_id: ([a-z0-9-]+)", hr))
    if live:
        print("WARN: authelia-oidc-clients secret unreachable — audited against helm-release (inline clients are stale since the BWS cutover)")
random_entries = {e["params"]["file"] for e in entries.values() if e["handler"] == "random"}
litellm_targets = {e["params"]["deliver"][5:].split(":")[0]
                   for e in entries.values() if e["handler"] == "litellm" and "deliver" in e["params"]
                   and e["params"]["deliver"].startswith("sops:")}
litellm_bws = {e["params"]["deliver"][4:]
               for e in entries.values() if e["handler"] == "litellm" and "deliver" in e["params"]
               and e["params"]["deliver"].startswith("bws:")}
litellm_k8s = {e["params"]["deliver"][4:]
               for e in entries.values() if e["handler"] == "litellm" and "deliver" in e["params"]
               and e["params"]["deliver"].startswith("k8s:")}
bad = []
for cid in sorted(live - oidc): bad.append(f"  authelia client '{cid}' has NO catalog entry")
for cid in sorted(oidc - live): bad.append(f"  catalog entry oidc-{cid} matches no authelia client")
for f in sorted(random_entries):
    try: open(f"{repo}/{f}").close()
    except FileNotFoundError: bad.append(f"  random entry file missing: {f}")
for f in sorted(litellm_targets):
    try: open(f"{repo}/{f}").close()
    except FileNotFoundError: bad.append(f"  litellm entry deliver file missing: {f}")
if litellm_bws:
    import subprocess, os
    tok = os.environ.get("BWS_ACCESS_TOKEN") or next((open(f).read().strip() for f in __import__('glob').glob(os.path.expanduser('~/.config/bws/*.token'))), "")
    if tok:
        out = subprocess.run(["bws", "secret", "list", "--output", "json"], capture_output=True, text=True,
                             env={**os.environ, "BWS_ACCESS_TOKEN": tok}, timeout=60)
        if out.returncode == 0 and out.stdout:
            import json as _json
            have = {x["key"] for x in _json.loads(out.stdout)}
            for k in sorted(litellm_bws - have): bad.append(f"  litellm entry bws deliver missing: {k}")
            # duplicate guardrail: the PushSecret matches by (key, note,
            # project) — a note mismatch makes every push CREATE a copy.
            # >1 secret under a litellm key name = note drift (2026-12-02)
            from collections import Counter as _c
            for k, n in _c(x["key"] for x in _json.loads(out.stdout) if x["key"] in litellm_bws).items():
                if n > 1: bad.append(f"  BWS DUPLICATE under '{k}' ({n}) — note drift, PushSecret will keep forking; align the note with rotator/pushsecret.yaml")
        else:
            print("WARN: bws secret list failed — skipping bws deliver checks")
    else:
        print("WARN: no BWS token — skipping bws deliver checks")
for tgt in sorted(litellm_k8s):
    ns_name, _, field = tgt.partition(":")
    ns, _, name = ns_name.partition("/")
    if not field: bad.append(f"  litellm k8s deliver malformed (need ns/name:field): {tgt}")
    else:
        out = subprocess.run(["kubectl", "get", "secret", "-n", ns, name], capture_output=True, text=True, timeout=30)
        if out.returncode != 0: bad.append(f"  litellm k8s deliver secret missing: {tgt}")
if bad:
    print("DRIFT (fix scripts/rotation-catalog.yaml):"); print("\n".join(bad)); sys.exit(1)
print(f"catalog in sync: {len(oidc)} oidc entries match authelia clients; {len(random_entries)} random entries resolve; {len(litellm_targets)} litellm sops + {len(litellm_bws)} bws + {len(litellm_k8s)} k8s targets resolve")
EOF2
}

case "${1:-}" in
  --audit)
    audit ;;
  --list)
    python3 - "$CATALOG" <<'EOF'
import sys, yaml
for name, e in yaml.safe_load(open(sys.argv[1]))["secrets"].items():
    p = e.get("params", {})
    extra = p.get("client-id") or p.get("key") or p.get("bws-key") or p.get("ref") or ""
    print(f"  {name:28s} {e['handler']:7s} {extra}")
EOF
    ;;
  "")
    echo "usage: $0 <identifier> [--dry-run] | --list" >&2; exit 1 ;;
  *)
    dispatch ;;
esac
