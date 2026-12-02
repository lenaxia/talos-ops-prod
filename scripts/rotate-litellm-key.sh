#!/usr/bin/env bash
# rotate-litellm-key.sh — rotate LiteLLM virtual keys via the proxy admin API.
#
# The LiteLLM OSS UI cannot rotate virtual keys, and the DB stores only
# sha256 hashes — a lost key cannot be recovered, only replaced. This tool
# automates the dual-key flow from docs/litellm-key-rotation-runbook.md:
# copy the old key's metadata into /key/generate, deliver the new value to
# its consumer, then retire the old token with /key/delete.
#
#   rotate-litellm-key.sh list [--all] [--expired]   inventory (read-only)
#   rotate-litellm-key.sh show <key>                 full metadata (masked)
#   rotate-litellm-key.sh rotate <key> [options]     generate replacement
#   rotate-litellm-key.sh delete <key> [--yes]       retire a key
#   rotate-litellm-key.sh test sops:<path>:<field>   auth-check a stored key
#   rotate-litellm-key.sh test k8s:<ns>/<secret>:<field> [--model M]
#
# <key> matches the key_name OR key_alias column (e.g. `mamahuhu`,
# `llmsafespaces-org`), or a unique prefix of the stored token hash.
#
# rotate options:
#   --days N            new expiry in days (0 = no expiry);
#                       default: copy the old key's remaining lifetime
#   --budget N          override max_budget (copy if omitted)
#   --models "a,b,c"    override model allowlist (copy if omitted)
#   --deliver print     print the new sk- value once (default)
#   --deliver sops:<path>:<field>
#                       re-encrypt the value into a sops secret file
#                       (Flux applies on push; commit + push afterwards)
#   --deliver k8s:<ns>/<secret>:<field>
#                       patch a live, non-Flux secret (restart consumer)
#   --test              auth-check the new key via /v1/models (free)
#   --full-test MODEL   also run a 1-token completion through MODEL
#   --delete-old        retire the old key immediately; default leaves it
#                       valid for the dual-key cutover window and prints
#                       its hash id for a later `delete`
#   --dry-run           show the planned payload, no changes
#
# Secret hygiene: the master key is decrypted into a shell variable and
# never echoed; the new sk- value is only printed (print mode) or written
# to its delivery target; stored hashes are masked to a prefix.
set -euo pipefail

REPO="$(git rev-parse --show-toplevel)"
SOPS=/home/linuxbrew/.linuxbrew/bin/sops
SOPS_KEYFILE=/dev/shm/sops/apps.key
LITELLM_SECRET="kubernetes/apps/home/localai/litellm/secret.sops.yaml"
PG_NS=databases PG_CLUSTER=defaultpg
BASE_PORT=14000

die() { echo "rotate-litellm-key: $*" >&2; exit 1; }

# ---------- cluster plumbing -------------------------------------------------

MASTER_KEY=""
PF_PID=""

master_key() {
  [ -n "$MASTER_KEY" ] && return
  [ -f "$SOPS_KEYFILE" ] || die "sops key $SOPS_KEYFILE missing (run: sops-key apps)"
  MASTER_KEY="$(SOPS_AGE_KEY_FILE="$SOPS_KEYFILE" "$SOPS" -d "$REPO/$LITELLM_SECRET" 2>/dev/null \
    | yq -r '.stringData.LITELLM_MASTER_KEY // .data.LITELLM_MASTER_KEY // ""')"
  [ "${#MASTER_KEY}" -gt 10 ] || die "failed to decrypt LITELLM_MASTER_KEY"
}

pf_stop() { [ -n "$PF_PID" ] && kill "$PF_PID" 2>/dev/null || true; PF_PID=""; }
trap pf_stop EXIT

# Sets BASE to a working http://127.0.0.1:PORT with litellm behind it.
pf_start() {
  master_key
  local port="$BASE_PORT" i
  for i in 1 2 3 4 5; do
    if curl -sf -o /dev/null "http://127.0.0.1:$port/health/liveliness" 2>/dev/null; then
      BASE="http://127.0.0.1:$port"; return 0
    fi
    if lsof -ti :"$port" >/dev/null 2>&1; then port=$((14000 + RANDOM % 500)); continue; fi
    kubectl port-forward -n home svc/litellm "$port:4000" >/dev/null 2>&1 &
    PF_PID=$!
    for i in $(seq 1 20); do
      if curl -sf -o /dev/null "http://127.0.0.1:$port/health/liveliness" 2>/dev/null; then
        BASE="http://127.0.0.1:$port"; return 0
      fi
      sleep 0.5
    done
    pf_stop; port=$((14000 + RANDOM % 500))
  done
  die "could not reach litellm via port-forward"
}

api() { # api <method> <path> [json-body]
  master_key
  local method="$1" path="$2" body="${3:-}"
  if [ -n "$body" ]; then
    curl -sf -X "$method" -H "Authorization: Bearer $MASTER_KEY" \
      -H 'Content-Type: application/json' -d "$body" "$BASE$path"
  else
    curl -sf -X "$method" -H "Authorization: Bearer $MASTER_KEY" "$BASE$path"
  fi
}

pg_pod() {
  kubectl get pods -n "$PG_NS" -l "cnpg.io/cluster=$PG_CLUSTER,role=primary" \
    -o jsonpath='{.items[0].metadata.name}' 2>/dev/null || true
}

db_rows() { # db_rows [where-clause] — one row_to_json per line
  local where="${1:-true}"
  local pod; pod="$(pg_pod)"; [ -n "$pod" ] || pod="$PG_CLUSTER-1"
  kubectl exec -n "$PG_NS" "$pod" -c postgres -- \
    psql -U postgres -d litellm -tAc \
    "SELECT row_to_json(t) FROM (SELECT token, key_name, key_alias, expires, max_budget, spend,
        models, aliases, config, team_id, user_id, permissions, tpm_limit, rpm_limit,
        max_parallel_requests, metadata, budget_duration, organization_id, blocked, created_at
      FROM \"LiteLLM_VerificationToken\") t WHERE $where ORDER BY key_name" 2>/dev/null
}

sql_quote() { printf '%s' "$1" | sed "s/'/''/g"; }

# resolve_key <name-or-prefix> — sets KEY_JSON (single row)
resolve_key() {
  local q="$1" n
  n=$(db_rows "key_name = '$(sql_quote "$q")' OR key_alias = '$(sql_quote "$q")'" | wc -l)
  if [ "$n" -eq 1 ]; then
    KEY_JSON=$(db_rows "key_name = '$(sql_quote "$q")' OR key_alias = '$(sql_quote "$q")'")
    return
  fi
  [ "$n" -gt 1 ] && die "'$q' matches $n keys by name/alias — be more specific"
  KEY_JSON=$(db_rows "token LIKE '$(sql_quote "$q")%'")
  [ -n "$KEY_JSON" ] || die "no key matches '$q' (see: list)"
  local cnt; cnt=$(printf '%s\n' "$KEY_JSON" | grep -c .)
  [ "$cnt" -eq 1 ] || die "hash prefix '$q' matches $cnt keys — use more characters"
}

mask_token() { printf '%s' "$1" | cut -c1-12; }

# ---------- subcommands --------------------------------------------------------

cmd_list() {
  local all=false expired=false
  for a in "$@"; do
    case "$a" in
      --all) all=true ;;
      --expired) expired=true ;;
      *) die "list: unknown option $a" ;;
    esac
  done
  local where="true"
  # named keys = carry a key_alias (service/CI/personal identities);
  # anonymous rows (key_alias NULL) are legacy sk- display noise
  $all || where="key_alias IS NOT NULL"
  $expired && where="$where AND (expires IS NOT NULL AND expires < now())"
  printf '%-28s %-22s %-11s %8s %10s %s\n' KEY-NAME ALIAS EXPIRES BUDGET SPEND STATUS
  db_rows "$where" | while IFS= read -r row; do
    [ -n "$row" ] || continue
    printf '%s\n' "$row" | jq -r --arg now "$(date -u +%FT%TZ)" '
      [ .key_name, (.key_alias // "-"),
        (if .expires == null then "never" else .expires[0:10] end),
        (if .max_budget == null then "-" else (.max_budget|tostring) end),
        (if .spend == null then "0" else (.spend*100|round/100|tostring) end),
        (if .blocked then "BLOCKED"
         elif .expires != null and (.expires < $now) then "EXPIRED"
         else "" end) ] | @tsv' \
    | awk -F'\t' '{printf "%-28s %-22s %-11s %8s %10s %s\n", $1, $2, $3, $4, $5, $6}'
  done
}

cmd_show() {
  [ -n "${1:-}" ] || die "usage: show <key>"
  resolve_key "$1"
  printf '%s\n' "$KEY_JSON" | jq --arg mask "$(mask_token "$(printf '%s' "$KEY_JSON" | jq -r .token)")" '
    del(.token) + {token: ($mask + "… (" + ((.token|length)|tostring) + " chars, hash)")}'
}

build_payload() { # uses ROW_JSON, DURATION, BUDGET_OVERRIDE, MODELS_OVERRIDE, NEW_ALIAS
  PAYLOAD=$(jq -c -n \
    --argjson row "$ROW_JSON" \
    --arg duration "$DURATION" \
    --arg budget "$BUDGET_OVERRIDE" \
    --arg models "$MODELS_OVERRIDE" \
    --arg alias "$NEW_ALIAS" '
    ($row | {key_alias, models, aliases, config, team_id, user_id, permissions,
              tpm_limit, rpm_limit, max_parallel_requests, metadata,
              max_budget, budget_duration, organization_id}
      | with_entries(select(.value != null)))
    | .key_alias = $alias
    | if $budget  != "" then .max_budget = ($budget|tonumber)   else . end
    | if $models  != "" then .models    = ($models|split(","))  else . end
    | if $duration != "" then .duration = $duration             else . end')
}

# rename_key <hash> <new-alias> — /key/update accepts the stored hash
rename_key() {
  api POST /key/update "{\"key\":\"$1\",\"key_alias\":\"$2\"}" >/dev/null
}

deliver_sops() { # deliver_sops <path> <field> <value>
  local file="$REPO/$1" field="$2" value="$3"
  [ -f "$file" ] || die "sops file not found: $1"
  local parent
  parent=$(SOPS_AGE_KEY_FILE="$SOPS_KEYFILE" "$SOPS" -d "$file" 2>/dev/null \
    | yq -r "if .stringData != null then \"stringData\" else \"data\" end")
  [ -n "$parent" ] || die "cannot decrypt $1 (sops-key apps?)"
  SOPS_AGE_KEY_FILE="$SOPS_KEYFILE" "$SOPS" --set \
    "[\"$parent\"][\"$field\"] \"$value\"" "$file" \
    || die "sops --set failed on $1"
  local fp; fp=$(printf '%s' "$value" | sha256sum | cut -c1-12)
  echo "delivered to sops:$1:$field (fp=$fp, len=${#value})"
  echo "NEXT: git add $1 && git commit && git push — Flux applies, Reloader restarts the consumer"
}

deliver_k8s() { # deliver_k8s <ns/secret> <field> <value>
  local ns_name="$1" field="$2" value="$3"
  local ns="${ns_name%%/*}" name="${ns_name#*/}"
  kubectl get secret -n "$ns" "$name" >/dev/null 2>&1 || die "secret $ns/$name not found"
  kubectl patch secret -n "$ns" "$name" --type merge \
    -p "$(jq -cn --arg f "$field" --arg v "$value" '{stringData: {($f): $v}}')" \
    || die "kubectl patch failed on $ns/$name"
  local fp; fp=$(printf '%s' "$value" | sha256sum | cut -c1-12)
  echo "delivered to k8s:$ns/$name:$field (fp=$fp, len=${#value})"
  echo "NEXT: restart the consumer (kubectl -n $ns rollout restart deploy/<app>) — not Flux-managed, nothing syncs it"
}

print_key_once() { # print_key_once <value> <key-id>
  echo "────────────────────────────────────────────────────────────────"
  echo " NEW LITELLM KEY (shown ONCE — not stored anywhere by this tool)"
  echo " $1"
  echo " key_id: $2"
  echo " If lost: it is unrecoverable (DB keeps only its hash) — rotate again."
  echo "────────────────────────────────────────────────────────────────"
}

auth_test() { # auth_test <value> [model]
  local value="$1" model="${2:-}" n
  n=$(curl -s -o /dev/null -w '%{http_code}' -H "Authorization: Bearer $value" "$BASE/v1/models")
  [ "$n" = "200" ] || { echo "auth-check FAILED (HTTP $n)" >&2; return 1; }
  local count; count=$(curl -s -H "Authorization: Bearer $value" "$BASE/v1/models" | jq '.data | length')
  echo "auth-check ok (/v1/models: $count models visible)"
  if [ -n "$model" ]; then
    curl -s -X POST -H "Authorization: Bearer $value" -H 'Content-Type: application/json' \
      -d "{\"model\":\"$model\",\"messages\":[{\"role\":\"user\",\"content\":\"ping\"}],\"max_tokens\":1}" \
      "$BASE/v1/chat/completions" | jq -r '"completion ok (" + (.model // "?") + ")"'
  fi
}

cmd_rotate() {
  local key="${1:-}"; shift || true
  [ -n "$key" ] || die "usage: rotate <key> [options]"
  local days="" budget="" models="" deliver="print" test=false full_model="" delete_old=false dry=false
  while [ $# -gt 0 ]; do
    case "$1" in
      --days) days="$2"; shift 2 ;;
      --budget) budget="$2"; shift 2 ;;
      --models) models="$2"; shift 2 ;;
      --deliver) deliver="$2"; shift 2 ;;
      --test) test=true; shift ;;
      --full-test) test=true; full_model="$2"; shift 2 ;;
      --delete-old) delete_old=true; shift ;;
      --dry-run) dry=true; shift ;;
      *) die "rotate: unknown option $1" ;;
    esac
  done
  resolve_key "$key"
  ROW_JSON="$KEY_JSON"

  local old_alias old_hash old_expires
  old_alias=$(printf '%s' "$ROW_JSON" | jq -r '.key_alias // .key_name')
  old_hash=$(printf '%s' "$ROW_JSON" | jq -r .token)
  old_expires=$(printf '%s' "$ROW_JSON" | jq -r '.expires // empty')

  # new key lifetime
  local duration=""
  if [ -n "$days" ] && [ "$days" = "0" ]; then duration=""
  elif [ -n "$days" ]; then duration="${days}d"
  elif [ -z "$old_expires" ]; then duration=""
  else
    local left
    left=$(( ($(date -d "${old_expires%.*}" +%s) - $(date +%s)) / 86400 + 1 ))
    [ "$left" -gt 0 ] || die "old key already expired — pass --days N (or --days 0 for no expiry)"
    duration="${left}d"
  fi

  # litellm requires unique key_alias: while the old key still holds it,
  # generate under a temp alias, then rename back after the old key dies
  NEW_ALIAS="${old_alias}-rotating"
  DURATION="$duration" BUDGET_OVERRIDE="$budget" MODELS_OVERRIDE="$models" build_payload

  echo "rotating '$old_alias' (hash $(mask_token "$old_hash")…, ${#old_hash} chars)"
  [ "$duration" = "" ] && echo "new expiry: never" || echo "new expiry: $duration"

  if $dry; then
    echo "DRY-RUN payload for /key/generate:"
    printf '%s\n' "$PAYLOAD" | jq .
    echo "DRY-RUN: would deliver via: $deliver"
    $delete_old && echo "DRY-RUN: would then delete old key $(mask_token "$old_hash")…"
    return 0
  fi

  pf_start
  local resp newkey keyid new_hash
  resp=$(api POST /key/generate "$PAYLOAD") || die "/key/generate failed"
  newkey=$(printf '%s' "$resp" | jq -r '.key')
  keyid=$(printf '%s' "$resp" | jq -r '.token_id // .key_id // "?"')
  [ "${#newkey}" -gt 10 ] || { printf '%s' "$resp" | jq . >&2; die "generate response missing .key"; }
  # litellm stores sha256(key) as the DB token — resolve the new row by its
  # temp alias so we can rename it once the old key is retired
  new_hash=$(db_rows "key_alias = '$(sql_quote "$NEW_ALIAS")'" | jq -r .token)
  [ "${#new_hash}" -eq 64 ] || new_hash=""

  case "$deliver" in
    print) print_key_once "$newkey" "$keyid" ;;
    sops:*) deliver_sops "${deliver#sops:%%:*}" "${deliver##*:}" "$newkey" ;;
    k8s:*)  local spec="${deliver#k8s:}"; deliver_k8s "${spec%%:*}" "${spec##*:}" "$newkey" ;;
    *) die "unknown --deliver target '$deliver'" ;;
  esac

  $test && auth_test "$newkey" "$full_model"

  if $delete_old; then
    if api POST /key/delete "{\"keys\":[\"$old_hash\"]}" >/dev/null; then
      echo "old key retired ($(mask_token "$old_hash")…)"
      if rename_key "$new_hash" "$old_alias"; then
        echo "new key renamed back to '$old_alias'"
      else
        echo "WARN: rename failed — new key keeps alias '$NEW_ALIAS' (fix: /key/update)" >&2
      fi
    else
      echo "WARN: old-key delete failed — retire later with: $0 delete $(mask_token "$old_hash")" >&2
    fi
  else
    echo "old key still VALID (dual-key window), new key carries alias '$NEW_ALIAS' until cutover."
    echo "finish with:  $0 delete ${old_alias}"
    echo "  (retires the old key and renames the new one back to '${old_alias}')"
  fi
}

cmd_delete() {
  local key="${1:-}" ; shift || true
  local yes=false
  [ "${1:-}" = "--yes" ] && yes=true
  [ -n "$key" ] || die "usage: delete <key> [--yes]"

  # finish a pending rotation: old key already gone but the replacement
  # still carries the '<alias>-rotating' temp alias
  local pending
  pending=$(db_rows "key_alias = '$(sql_quote "$key")-rotating'")
  if ! KEY_JSON=$(db_rows "key_name = '$(sql_quote "$key")' OR key_alias = '$(sql_quote "$key")'") || [ -z "${KEY_JSON:-}" ]; then
    if [ -n "$pending" ]; then
      local phash; phash=$(printf '%s' "$pending" | jq -r .token)
      pf_start
      rename_key "$phash" "$key" && echo "finished pending rotation: renamed '$key-rotating' back to '$key'"
      return 0
    fi
    die "no key matches '$key' (see: list)"
  fi
  resolve_key "$key"
  local alias hash
  alias=$(printf '%s' "$KEY_JSON" | jq -r '.key_alias // .key_name')
  hash=$(printf '%s' "$KEY_JSON" | jq -r .token)
  $yes || { read -r -p "retire '$alias' ($(mask_token "$hash")…)? [y/N] " a; [ "$a" = "y" ] || exit 1; }
  pf_start
  api POST /key/delete "{\"keys\":[\"$hash\"]}" >/dev/null \
    && echo "retired '$alias'" \
    || die "delete failed for '$alias'"
  if [ -n "${pending:-}" ]; then
    local phash; phash=$(printf '%s' "$pending" | jq -r .token)
    if rename_key "$phash" "$key"; then
      echo "pending rotation finished: renamed '$key-rotating' back to '$key'"
    else
      echo "WARN: rename of '$key-rotating' failed (fix: /key/update)" >&2
    fi
  fi
}

fetch_delivered_key() { # fetch_delivered_key <spec> — echoes value
  case "$1" in
    sops:*)
      local spec file field
      spec="${1#sops:}"; file="${spec%%:*}"; field="${spec##*:}"
      [ -f "$REPO/$file" ] || die "sops file not found: $file"
      SOPS_AGE_KEY_FILE="$SOPS_KEYFILE" "$SOPS" -d "$REPO/$file" 2>/dev/null \
        | yq -r ".stringData[\"$field\"] // .data[\"$field\"] // \"\"" ;;
    k8s:*)
      local spec ns_name field ns name
      spec="${1#k8s:}"; ns_name="${spec%%:*}"; field="${spec##*:}"
      ns="${ns_name%%/*}"; name="${ns_name#*/}"
      kubectl get secret -n "$ns" "$name" -o "jsonpath={.data.$field}" 2>/dev/null | base64 -d ;;
    *) die "test source must be sops:<path>:<field> or k8s:<ns>/<secret>:<field>" ;;
  esac
}

cmd_test() {
  local spec="${1:-}" model="${3:-}"
  [ "${2:-}" = "--model" ] || model="${2:-}"
  [ -n "$spec" ] || die "usage: test sops:<path>:<field> | k8s:<ns>/<secret>:<field> [--model M]"
  local value; value="$(fetch_delivered_key "$spec")"
  [ "${#value}" -gt 10 ] || die "no/short value found at $spec"
  echo "key found at $spec (len=${#value}, fp=$(printf '%s' "$value" | sha256sum | cut -c1-12))"
  pf_start
  auth_test "$value" "$model"
}

cmd="${1:-}"; [ -n "$cmd" ] && shift || true
case "$cmd" in
  list)  cmd_list "$@" ;;
  show)  cmd_show "$@" ;;
  rotate) cmd_rotate "$@" ;;
  delete) cmd_delete "$@" ;;
  test)  cmd_test "$@" ;;
  *) grep -m40 '^#' "$0" | sed 's/^# \{0,1\}//' ;;
esac
