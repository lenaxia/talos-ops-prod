#!/usr/bin/env bash
#
# Align the Home Assistant Postgres role with the credential Git owns.
#
# Why this exists: kubernetes/apps/home/home-assistant/app/secret.sops.yaml is
# SOPS/Flux-owned, so Git is the source of truth for HASS_POSTGRES_URL. The
# database role can silently drift out of step with it — a role rotation that
# was never verified by a real authentication attempt is exactly what INV-5
# forbids — and the drift stays invisible while the pod keeps running with the
# env it started with. It only surfaces on the next restart, when the recorder
# fails with "password authentication failed for user hass" and Home Assistant
# never finishes booting.
#
# Handling rules honoured here (INV-2): the password is read from the live
# Secret and piped straight into psql inside the CNPG primary. It is never
# echoed, never written to disk, never left in a process command line, and
# never shown on failure. Only its length and yes/no outcomes are printed.
#
# Usage:
#   scripts/align-hass-db-password.sh                    # align + verify
#   ALIGN_RESTART_POD=1 scripts/align-hass-db-password.sh   # also restart HA
#
# Find the CNPG primary with:
#   kubectl -n databases get pods -l cnpg.io/cluster=defaultpg -L cnpg.io/instanceRole
set -euo pipefail

NAMESPACE="${NAMESPACE:-home}"
SECRET="${SECRET:-home-assistant-secret}"
DSN_KEY="${DSN_KEY:-HASS_POSTGRES_URL}"
DB_NAMESPACE="${DB_NAMESPACE:-databases}"
DB_POD="${DB_POD:-defaultpg-1}"
ROLE="${ROLE:-hass}"
HA_POD="${HA_POD:-home-assistant-0}"
ALIGN_RESTART_POD="${ALIGN_RESTART_POD:-0}"

echo "==> reading ${SECRET}/${DSN_KEY} from namespace ${NAMESPACE}"
password="$(
  kubectl -n "${NAMESPACE}" get secret "${SECRET}" \
    -o "jsonpath={.data.${DSN_KEY}}" |
    base64 -d |
    sed -E 's#^[a-zA-Z+]+://[^:]*:([^@]*)@.*$#\1#'
)"

if [[ -z "${password}" ]]; then
  echo "!! could not parse a password out of ${DSN_KEY}; is the key name right?" >&2
  exit 1
fi
echo "    parsed password length: ${#password} (value withheld)"

# Refuse to interpolate anything that could break out of the SQL literal or
# the shell. Generated credentials in this cluster are alphanumeric.
if [[ ! "${password}" =~ ^[A-Za-z0-9._-]+$ ]]; then
  echo "!! the DSN password contains characters outside [A-Za-z0-9._-]; refusing" \
       "to interpolate it. Set the role password by hand instead:" >&2
  echo "   kubectl -n ${DB_NAMESPACE} exec -it ${DB_POD} -- psql -U postgres -d postgres" >&2
  echo "   then: ALTER ROLE ${ROLE} WITH LOGIN PASSWORD '<value from ${SECRET}>';" >&2
  exit 1
fi

echo "==> ALTER ROLE ${ROLE} on ${DB_NAMESPACE}/${DB_POD}"
sql="ALTER ROLE \"${ROLE}\" WITH LOGIN PASSWORD '${password}';"
unset password
printf '%s\n' "${sql}" |
  kubectl -n "${DB_NAMESPACE}" exec -i "${DB_POD}" -- \
    psql -U postgres -d postgres -v ON_ERROR_STOP=1 -q
unset sql

echo "==> verifying by real authentication from ${HA_POD} (result only)"
kubectl -n "${NAMESPACE}" exec -i "${HA_POD}" -c main -- python - <<'PY'
import os

import psycopg2

dsn = os.environ["HASS_POSTGRES_URL"]
try:
    with psycopg2.connect(dsn, connect_timeout=10) as conn:
        with conn.cursor() as cur:
            cur.execute("select current_user")
            user = cur.fetchone()[0]
    print(f"    AUTH OK as {user}")
except Exception as exc:  # noqa: BLE001 - report the class, never the DSN
    print(f"    AUTH STILL FAILING: {type(exc).__name__}: {str(exc).splitlines()[0][:120]}")
    raise SystemExit(1)
PY

if [[ "${ALIGN_RESTART_POD}" == "1" ]]; then
  echo "==> restarting ${HA_POD} so the recorder pool re-authenticates"
  kubectl -n "${NAMESPACE}" delete pod "${HA_POD}" --wait=false
  echo "    watch with: kubectl -n ${NAMESPACE} get pod ${HA_POD} -w"
else
  echo "note: HA keeps its existing (failing) pool until the pod restarts."
  echo "      Re-run with ALIGN_RESTART_POD=1, or: kubectl -n ${NAMESPACE} delete pod ${HA_POD}"
fi

echo "done."
