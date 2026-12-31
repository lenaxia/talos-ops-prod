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
#   rotate-litellm-key.sh sync <key>                 re-sweep late-flushed
#                                                      usage logs after a rotation
#   rotate-litellm-key.sh test sops:<path>:<field>   auth-check a stored key
#   rotate-litellm-key.sh test k8s:<ns>/<secret>:<field> [--model M]
#   rotate-litellm-key.sh test bws:<bws-key>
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
#   --deliver bws:<bws-key>
#                       push to Bitwarden Secrets Manager; ESO syncs the
#                       in-cluster Secret, Reloader restarts consumers
#   --deliver appfile:<ns>/<pod>/<container>/<file>
#                       app-owned file consumer (Home Assistant class):
#                       replaces the value fingerprint-matched to the old
#                       key, then restart the workload yourself
#   --deliver gh:<owner>/<repo>:<secret-name>
#                       push to a GitHub Actions repo secret via the gh CLI
#                       (CI keys, github/lenaxia/* class — S5). Verification
#                       is the secret's updatedAt timestamp; there is no
#                       read-back (GitHub stores it encrypted).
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
#
# Usage-metric persistence (rotation keeps the key's identity):
#   - per-request history: LiteLLM_SpendLogs rows are re-attributed from
#     the old key hash to the new one at rotation completion — views/UI
#     analytics read that table, so the full cost history follows the key
#   - live spend counter: carried onto the new key via /key/update (plus
#     a top-up for traffic accrued during the dual-key window, from the
#     tombstone if the old key was already retired)
#   - audit: the old row is preserved forever in the
#     LiteLLM_DeletedVerificationToken tombstone; the new key's metadata
#     records rotated_from / rotated_at / rotation_spend_carry lineage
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

db_exec() { # db_exec <sql> — single-value/statement psql round-trip
  local pod; pod="$(pg_pod)"; [ -n "$pod" ] || pod="$PG_CLUSTER-1"
  kubectl exec -n "$PG_NS" "$pod" -c postgres -- \
    psql -U postgres -d litellm -tAc "$1" 2>/dev/null
}

db_rows() { # db_rows [where-clause] — one row_to_json per line
  db_exec "SELECT row_to_json(t) FROM (SELECT token, key_name, key_alias, expires, max_budget, spend,
        models, aliases, config, team_id, user_id, permissions, tpm_limit, rpm_limit,
        max_parallel_requests, metadata, budget_duration, organization_id, blocked, created_at
      FROM \"LiteLLM_VerificationToken\") t WHERE ${1:-true} ORDER BY key_name"
}

# reattribute_spend_logs <old-hash> <new-hash> — tie the full request-level
# usage/cost history to the surviving key identity. LiteLLM_SpendLogs keys
# every request by the token hash; views and UI analytics (Last30dKeysBySpend,
# MonthlyGlobalSpendPerKey, …) read that table, so re-pointing the rows makes
# the rotated key's history follow the key. Runs after the old key is retired
# (no new writes to the old hash); repeats to catch async-buffer stragglers.
# The old row itself stays frozen in the LiteLLM_DeletedVerificationToken
# tombstone as the audit record of the pre-rotation mapping.
reattribute_spend_logs() {
  local old="${1:-}" new="${2:-}"
  [ -n "$old" ] && [ -n "$new" ] || return 0
  local total=0 out n pass
  for pass in 1 2 3; do
    out=$(db_exec "UPDATE \"LiteLLM_SpendLogs\" SET api_key = '$(sql_quote "$new")' WHERE api_key = '$(sql_quote "$old")'") || true
    n=$(printf '%s' "$out" | grep -oE '[0-9]+' || true); n="${n:-0}"
    total=$((total + n))
    [ "$n" -eq 0 ] && break
    sleep 3   # async log writers may still flush old-hash rows; sweep again
  done
  echo "usage history: re-attributed $total SpendLogs rows to the new key hash (old row kept in tombstone)"
  # the live counter is litellm's async aggregate and lags the logs (a fresh
  # request can be in the logs before the row counter moves) — the logs are
  # the source of truth, so sync the counter to their sum
  local logsum
  logsum=$(db_exec "SELECT coalesce(sum(spend), 0) FROM \"LiteLLM_SpendLogs\" WHERE api_key = '$(sql_quote "$new")'") || true
  logsum="${logsum:-0}"
  if [ "$(python3 -c "print(1 if $logsum > 0 else 0)")" = "1" ]; then
    if set_spend "$new" "$logsum"; then
      echo "spend counter synced to logs total ($logsum)"
    else
      echo "WARN: counter sync failed — set spend=$logsum on the key manually (history is safe)" >&2
    fi
  fi
}

sql_quote() { printf '%s' "$1" | sed "s/'/''/g"; }

# lookup_key <name-or-prefix> — sets KEY_JSON (single row); returns 1 when
# not found (dies on ambiguity). resolve_key = lookup_key + die.
lookup_key() {
  local q="$1" n
  KEY_JSON=$(db_rows "key_name = '$(sql_quote "$q")' OR key_alias = '$(sql_quote "$q")'")
  n=$(printf '%s\n' "${KEY_JSON:-}" | grep -c .)
  [ "$n" -gt 1 ] && die "'$q' matches $n keys by name/alias — be more specific"
  if [ "$n" -eq 1 ]; then return 0; fi
  KEY_JSON=$(db_rows "token LIKE '$(sql_quote "$q")%'")
  n=$(printf '%s\n' "${KEY_JSON:-}" | grep -c .)
  [ "$n" -gt 1 ] && die "hash prefix '$q' matches $n keys — use more characters"
  [ "$n" -eq 1 ] || return 1
}

resolve_key() {
  lookup_key "$1" || die "no key matches '$1' (see: list)"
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

build_payload() { # uses ROW_JSON, DURATION, BUDGET_OVERRIDE, MODELS_OVERRIDE, NEW_ALIAS, ROTATED_FROM, ROTATED_AT, SPEND_CARRY
  PAYLOAD=$(jq -c -n \
    --argjson row "$ROW_JSON" \
    --arg duration "$DURATION" \
    --arg budget "$BUDGET_OVERRIDE" \
    --arg models "$MODELS_OVERRIDE" \
    --arg alias "$NEW_ALIAS" \
    --arg rotated_from "$ROTATED_FROM" \
    --arg rotated_at "$ROTATED_AT" \
    --argjson spend_carry "$SPEND_CARRY" '
    ($row | {key_alias, models, aliases, config, team_id, user_id, permissions,
              tpm_limit, rpm_limit, max_parallel_requests, metadata,
              max_budget, budget_duration, organization_id}
      | with_entries(select(.value != null)))
    | .key_alias = $alias
    # rotation provenance: durable lineage inside litellm — copied into the
    # LiteLLM_DeletedVerificationToken tombstone if this key is ever deleted,
    # and the spend baseline lets the finisher top up dual-key-window accrual
    | .metadata = ((.metadata // {}) + {rotated_from: $rotated_from, rotated_at: $rotated_at, rotation_spend_carry: $spend_carry})
    | if $budget  != "" then .max_budget = ($budget|tonumber)   else . end
    | if $models  != "" then .models    = ($models|split(","))  else . end
    | if $duration != "" then .duration = $duration             else . end')
}

# set_spend <hash> <value> — /key/update writes the key's spend counter
set_spend() {
  api POST /key/update "{\"key\":\"$1\",\"spend\":$2}" >/dev/null
}

# rename_key <hash> <new-alias> — /key/update accepts the stored hash
rename_key() {
  api POST /key/update "{\"key\":\"$1\",\"key_alias\":\"$2\"}" >/dev/null
}

deliver_sops() { # deliver_sops <path> <field> <value>
  local file="$REPO/$1" field="$2" value="$3"
  [ -f "$file" ] || die "sops file not found: $1"
  # sops Secret manifests in this repo encrypt stringData; a data:/base64
  # parent would need encoded values — unsupported, add such fields manually
  SOPS_AGE_KEY_FILE="$SOPS_KEYFILE" "$SOPS" -d "$file" 2>/dev/null \
    | yq -e '.stringData != null' >/dev/null \
    || die "no stringData map in $1 (data:-encoded files unsupported)"
  SOPS_AGE_KEY_FILE="$SOPS_KEYFILE" "$SOPS" --set \
    "[\"stringData\"][\"$field\"] \"$value\"" "$file" \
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
  if [ "$ns/$name" = "flux-system/litellm-rotator-handoff" ]; then
    echo "NEXT: kubectl -n home annotate externalsecret <es-name> reconcile.external-secrets.io/triggeredAt=\"$(date +%s)\""
    echo "      ESO syncs the target Secret, Reloader restarts the consumer; then finish with: $0 delete <key-alias>"
  else
    echo "NEXT: restart the consumer (kubectl -n $ns rollout restart deploy/<app>) — not Flux-managed, nothing syncs it"
  fi
}

bws_token() {
  export BWS_ACCESS_TOKEN="${BWS_ACCESS_TOKEN:-}"
  if [ -z "$BWS_ACCESS_TOKEN" ]; then
    local f
    f="$(ls "${HOME}"/.config/bws/*.token 2>/dev/null | head -1 || true)"
    [ -n "$f" ] || die "no BWS_ACCESS_TOKEN or ~/.config/bws/*.token"
    BWS_ACCESS_TOKEN="$(cat "$f")"
    export BWS_ACCESS_TOKEN
  fi
}

bws_secret_id() { # bws_secret_id <key> — echoes the BWS secret id
  bws_token
  local id
  id=$(bws secret list --output json 2>/dev/null |
    jq -r --arg k "$1" '[.[] | select(.key == $k) | .id] | (if length == 1 then .[0] else "" end)')
  [ -n "$id" ] || die "BWS secret '$1' not found (create it first, see secret-rotation-runbook.md)"
  printf '%s' "$id"
}

deliver_bws() { # deliver_bws <bws-key> <value> — one-sided push; ESO syncs
  local key="$1" value="$2" id fp
  bws_token   # before the $() subshells — their exports don't propagate up
  id=$(bws_secret_id "$key")
  bws secret edit "$id" --key "$key" --value "$value" --output none >/dev/null     || die "bws secret edit failed on '$key'"
  fp=$(printf '%s' "$value" | sha256sum | cut -c1-12)
  echo "delivered to bws:$key (fp=$fp, len=${#value})"
  echo "NEXT: ESO syncs the consumer Secret within refreshInterval (30m) — speed it up with:"
  echo "  kubectl -n <ns> annotate externalsecret <name> reconcile.external-secrets.io/triggeredAt=\"$(date +%s)\""
  echo "  then Reloader restarts the consumer; finish with: $0 delete <key-alias>"
}

deliver_appfile() { # deliver_appfile <ns>/<pod>/<container>/<file> <old-hash> <new-value>
  # app-file consumers (Home Assistant class): the key lives inside an
  # app-owned file (UI-configured), not a k8s Secret. Replace the value
  # matching the old key's hash, restart via rollout, verify.
  local spec="$1" old_hash="$2" value="$3" ns pod container file k
  ns="${spec%%/*}"; spec="${spec#*/}"; pod="${spec%%/*}"; spec="${spec#*/}"
  container="${spec%%/*}"; file="${spec#*/}"
  # find the old value in the file by fingerprint (hash-only matching)
  local old="" K
  for K in $(kubectl -n "$ns" exec "$pod" -c "$container" -- sh -c "grep -oE 'sk-[A-Za-z0-9_-]+' '$file'" 2>/dev/null); do
    if [ "$(printf '%s' "$K" | sha256sum | cut -c1-64)" = "$old_hash" ]; then old="$K"; break; fi
  done
  [ -n "$old" ] || die "old key value not found in $ns/$pod:$file (hash $old_hash)"
  # replace via stdin — values never appear in exec argv
  { printf '%s\n' "$old"; printf '%s\n' "$value"; } |
    kubectl exec -i -n "$ns" "$pod" -c "$container" -- sh -c \
      'read OLD; read NEW; sed -i "s/$OLD/$NEW/" "'"$file"'"' >/dev/null 2>&1 \
      || die "sed failed in $ns/$pod:$file"
  local fp; fp=$(printf '%s' "$value" | sha256sum | cut -c1-12)
  echo "delivered to appfile:$ns/$pod:$file (replaced fp-matched key; new fp=$fp)"
  echo "NEXT: kubectl -n $ns rollout restart <workload> and verify the app works;"
  echo "      then finish with: $0 delete <key-alias>"
}

deliver_gh() { # deliver_gh <owner>/<repo> <secret-name> <value>
  # GitHub Actions repo secret (CI keys — github/lenaxia/* class). gh handles
  # the libsodium sealed-box encryption against the repo's public key; the
  # value goes in via stdin only (never argv). No read-back is possible —
  # verification is the updatedAt timestamp gh reports.
  local repo="$1" sname="$2" value="$3"
  command -v gh >/dev/null 2>&1 || die "gh CLI not found (delivery target: gh:$repo/$sname)"
  gh auth status >/dev/null 2>&1 || die "gh not authenticated (gh auth login / GH_TOKEN)"
  printf '%s' "$value" | gh secret set "$sname" -R "$repo" \
    || die "gh secret set failed on $repo:$sname"
  local fp; fp=$(printf '%s' "$value" | sha256sum | cut -c1-12)
  echo "delivered to gh:$repo:$sname (fp=$fp, len=${#value})"
  echo "NEXT: confirm the updatedAt timestamp: gh secret list -R $repo;"
  echo "      CI picks the key up on its next run; finish with: $0 delete <key-alias>"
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

  local old_alias old_hash old_expires old_spend
  old_alias=$(printf '%s' "$ROW_JSON" | jq -r '.key_alias // .key_name')
  old_hash=$(printf '%s' "$ROW_JSON" | jq -r .token)
  old_expires=$(printf '%s' "$ROW_JSON" | jq -r '.expires // empty')
  old_spend=$(printf '%s' "$ROW_JSON" | jq -r '.spend // 0')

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
  ROTATED_FROM="$old_hash"
  ROTATED_AT="$(date -u +%F)"
  SPEND_CARRY="$old_spend"
  DURATION="$duration" BUDGET_OVERRIDE="$budget" MODELS_OVERRIDE="$models" build_payload

  echo "rotating '$old_alias' (hash $(mask_token "$old_hash")…, ${#old_hash} chars, spend counter=$old_spend (async — may lag the logs))"
  [ "$duration" = "" ] && echo "new expiry: never" || echo "new expiry: $duration"
  echo "usage continuity: log history re-attribution + counter sync happen at rotation completion"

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
    sops:*)
      local dspec="${deliver#sops:}"
      deliver_sops "${dspec%%:*}" "${dspec##*:}" "$newkey" ;;
    k8s:*)  local spec="${deliver#k8s:}"; deliver_k8s "${spec%%:*}" "${spec##*:}" "$newkey" ;;
    bws:*)  deliver_bws "${deliver#bws:}" "$newkey" ;;
    appfile:*)
      local aspec="${deliver#appfile:}"
      deliver_appfile "$aspec" "$old_hash" "$newkey" ;;
    gh:*)
      local gspec="${deliver#gh:}"
      deliver_gh "${gspec%%:*}" "${gspec##*:}" "$newkey" ;;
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
      reattribute_spend_logs "$old_hash" "$new_hash"
    else
      echo "WARN: old-key delete failed — retire later with: $0 delete $(mask_token "$old_hash")" >&2
    fi
  else
    echo "old key still VALID (dual-key window), new key carries alias '$NEW_ALIAS' until cutover."
    echo "finish with:  $0 delete ${old_alias}"
    echo "  (retires the old key, re-attributes its full usage history onto"
    echo "   the new key, syncs the counter, and renames the new one back)"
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
  if ! lookup_key "$key"; then
    if [ -n "$pending" ]; then
      local phash old_hash
      phash=$(printf '%s' "$pending" | jq -r .token)
      old_hash=$(printf '%s' "$pending" | jq -r '.metadata.rotated_from // empty')
      pf_start
      rename_key "$phash" "$key" && echo "finished pending rotation: renamed '$key-rotating' back to '$key'"
      # re-attribute the old key's full log history (and sync the counter
      # from the logs sum — the authoritative total)
      [ -n "$old_hash" ] && reattribute_spend_logs "$old_hash" "$phash"
      return 0
    fi
    die "no key matches '$key' (see: list)"
  fi
  local alias hash
  alias=$(printf '%s' "$KEY_JSON" | jq -r '.key_alias // .key_name')
  hash=$(printf '%s' "$KEY_JSON" | jq -r .token)
  $yes || { read -r -p "retire '$alias' ($(mask_token "$hash")…)? [y/N] " a; [ "$a" = "y" ] || exit 1; }
  pf_start
  api POST /key/delete "{\"keys\":[\"$hash\"]}" >/dev/null \
    && echo "retired '$alias' (row preserved in the LiteLLM_DeletedVerificationToken tombstone)" \
    || die "delete failed for '$alias'"
  if [ -n "${pending:-}" ]; then
    local phash old_hash
    phash=$(printf '%s' "$pending" | jq -r .token)
    old_hash=$(printf '%s' "$pending" | jq -r '.metadata.rotated_from // empty')
    if rename_key "$phash" "$key"; then
      echo "pending rotation finished: renamed '$key-rotating' back to '$key'"
    else
      echo "WARN: rename of '$key-rotating' failed (fix: /key/update)" >&2
    fi
    [ -n "$old_hash" ] && reattribute_spend_logs "$old_hash" "$phash"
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
    bws:*)
      bws_token
      bws secret get "$(bws_secret_id "${1#bws:}")" --output json 2>/dev/null | jq -r '.value // ""' ;;
    *) die "test source must be sops:<path>:<field> or k8s:<ns>/<secret>:<field>" ;;
  esac
}

cmd_sync() {
  # litellm flushes SpendLogs asynchronously — requests made just before
  # retirement can land under the old hash AFTER the completion-time
  # re-attribution. Re-sweep any time: walks the rotation chain backwards
  # (current key -> rotated_from -> tombstone rows) and moves any
  # straggler log rows onto the current key, then syncs the counter from
  # the logs sum. Idempotent.
  local key="${1:-}"
  [ -n "$key" ] || die "usage: sync <key> — re-sweep usage history after a rotation"
  resolve_key "$key"
  local cur_hash row from h i
  cur_hash=$(printf '%s' "$KEY_JSON" | jq -r .token)
  echo "syncing usage history for '$key' ($(mask_token "$cur_hash")…)"
  local preds=()
  h="$cur_hash"
  for i in 1 2 3 4 5; do
    if [ "$h" = "$cur_hash" ]; then row="$KEY_JSON"
    else
      row=$(db_exec "SELECT row_to_json(t) FROM (SELECT token, metadata FROM \"LiteLLM_DeletedVerificationToken\") t WHERE token = '$(sql_quote "$h")'")
    fi
    [ -n "${row:-}" ] || break
    from=$(printf '%s' "$row" | jq -r '.metadata.rotated_from // empty')
    [ -n "$from" ] || break
    preds+=("$from")
    h="$from"
  done
  if [ "${#preds[@]}" -eq 0 ]; then
    echo "no rotation lineage on this key — nothing to sweep"
    return 0
  fi
  echo "chain: ${#preds[@]} predecessor key(s)"
  pf_start
  local ph n=0
  for ph in "${preds[@]}"; do
    reattribute_spend_logs "$ph" "$cur_hash"
  done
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
  sync)  cmd_sync "$@" ;;
  *) grep -m40 '^#' "$0" | sed 's/^# \{0,1\}//' ;;
esac
