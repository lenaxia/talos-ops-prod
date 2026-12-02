# LiteLLM key rotation runbook

Applies to the litellm proxy (`home/litellm`, chart via app-template, image
`ghcr.io/berriai/litellm`). Covers **virtual keys** — the per-consumer keys
litellm issues (`sk-…`). The **provider keys behind litellm** (OpenAI, ZAI,
Google, Slack, Firefly…) rotate at their providers and live in BWS — see
`docs/secret-rotation-runbook.md`; not covered here.

## Tooling (use this first)

`scripts/rotate-litellm-key.sh` automates everything below: inventory,
metadata-copying dual-key rotation (temp alias + rename-back), sops/k8s
delivery, auth-check, and old-key retirement. Catalog wiring:

```bash
scripts/rotate-litellm-key.sh list                 # named keys + expiry/budget/spend
scripts/rotate-litellm-key.sh show mamahuhu        # full metadata (hash masked)
scripts/rotate-secret.sh litellm-key-mamahuhu      # catalog-driven: generate + deliver to sops
scripts/rotate-litellm-key.sh test sops:kubernetes/apps/home/mamahuhu/app/secret.sops.yaml:litellm-api-key
scripts/rotate-litellm-key.sh rotate mamahuhu --days 30 --test   # ad-hoc, prints the key once
scripts/rotate-litellm-key.sh delete mamahuhu      # finish: retire old, rename new back
scripts/rotate-litellm-key.sh sync mamahuhu        # re-sweep late-flushed usage logs
```

## Usage-metric persistence (rotation keeps the key's identity)

A rotation replaces the key *value* but must not lose its *identity*. The
tool guarantees this in three layers:

- **Per-request history follows the key.** At rotation completion every
  `LiteLLM_SpendLogs` row of the old key hash is re-attributed to the new
  hash — views and UI analytics (`Last30dKeysBySpend`,
  `MonthlyGlobalSpendPerKey`, …) read that table, so the full cost history
  stays tied to the key across any number of rotations.
- **The live spend counter is synced from the logs sum** (the authoritative
  total — the row counter is litellm's async aggregate and lags; a fresh
  request can be in the logs before the counter moves).
- **The audit trail is permanent**: `/key/delete` moves the old row
  (spend, alias, metadata, `deleted_at`/`deleted_by`) into the
  `LiteLLM_DeletedVerificationToken` tombstone, and the new key's metadata
  records `rotated_from` / `rotated_at` lineage — walkable chain of custody.

**Async-lag caveat:** litellm flushes SpendLogs on a delay (observed:
minutes). Requests made just before retirement can land under the old hash
*after* the completion-time sweep. The `sync <key>` subcommand re-sweeps
the rotation chain idempotently — run it a few minutes after finishing a
busy key's rotation (or any time; it is a no-op when clean).
scripts/rotate-litellm-key.sh delete mamahuhu      # finish: retire old, rename new back
```

Catalog identifiers with repo delivery targets: `litellm-key-mamahuhu`,
`litellm-key-librechat`, `litellm-key-open-webui`. Keys consumed outside
this repo (`llmsafespaces-org`, `LLMSafeSpaces K8s MCP`, `Terraform`,
`Home Assistant`, github CI keys…) rotate with `--deliver print` or
`--deliver k8s:<ns>/<secret>:<field>`.

The manual curl/psql flow below is the reference/fallback — the tool
implements it, including the alias uniqueness trap (§ gotchas).

## Key classes and storage

| class | stored where | plaintext recoverable? |
|---|---|---|
| virtual keys (consumer `sk-…`) | litellm Postgres, `LiteLLM_VerificationToken.token` = **sha256(key)** — hash only | **NO** — shown once by `/key/generate` |
| master key | `LITELLM_MASTER_KEY` in the litellm sops secret (vault-backed) | yes (sops) — treat as tier-0, rotate = sops edit + litellm restart |
| provider keys | BWS/ESO | provider-side |

Because virtual keys are stored hash-only, **a lost key cannot be recovered —
it can only be replaced** (§ rotation below). Never write a guessed/hash value
into the `token` column: litellm compares `sha256(presented)` against it, so a
stored hash-of-hash authenticates nothing (2026-12-01 incident: a rotation
tool wrote a 64-hex hash as the "new key" — dead on arrival).

## Prereqs

```bash
export SOPS_AGE_KEY_FILE="$(sops-key apps)"
MASTER=$(sops -d kubernetes/apps/home/localai/litellm/secret.sops.yaml \
  | yq '.stringData.LITELLM_MASTER_KEY')        # never echo this
kubectl port-forward -n home svc/litellm 14000:4000 &
BASE=http://127.0.0.1:14000
```

## Inventory (what keys exist)

```bash
kubectl exec -n databases defaultpg-1 -c postgres -- \
  psql -U postgres -d litellm -c \
  "SELECT key_alias, key_name, expires, created_at, updated_at \
   FROM \"LiteLLM_VerificationToken\" ORDER BY updated_at DESC"
```

`token` in this table is the sha256 **hash** — grep it only for identity
matching (delete/lookup), never as a usable key.

## Standard rotation (zero downtime, dual-key)

1. **Read the old entry's settings** to mirror them (models, team_id,
   tpm/rpm limits):
   ```bash
   psql -U postgres -d litellm -c "SELECT key_alias, models, team_id, \
     tpm_limit, rpm_limit, expires FROM \"LiteLLM_VerificationToken\" \
     WHERE key_alias = '<alias>'"
   ```
2. **Generate the replacement** mirroring those settings:
   ```bash
   curl -s -X POST $BASE/key/generate -H "Authorization: Bearer $MASTER" \
     -H 'Content-Type: application/json' -d '{
       "key_alias": "<alias>",
       "key_name":  "<alias>",
       "models":    <same array, or omit for all-team>,
       "duration": null
     }' | jq '{key, expires, models}'
   ```
   - `duration: null` → **no expiry**. Prefer calendar-driven rotation over
     expiry bombs: a rotation that silently inherits a past `expires` (as the
     2026-12-01 llmsafespaces-org in-place rotation did) produces a key that
     authenticates never.
   - The returned `key` (`sk-…`) is **shown once** — deliver it straight to
     the consumer store (Bitwarden entry or the consumer secret). Do not leave
     it in shell history: wrap in `V=$(curl … | jq -r .key)`.
3. **Update the consumer** (secret/config) with the new `sk-…` key and reload
   it. Consumer map (current aliases → consumers): `mamahuhu` → mamahuhu
   secret `litellm-api-key`; `llmsafespaces-org` → llmsafespaces app config;
   `LLMSafeSpaces K8s MCP` → k8s-mcp integration; `Terraform` → terraform
   runs; `ha-assistant` → home-assistant.
4. **Test the new key**:
   ```bash
   curl -s $BASE/v1/models -H "Authorization: Bearer $NEW" | jq '.data | length'
   curl -s $BASE/v1/chat/completions -H "Authorization: Bearer $NEW" \
     -H 'Content-Type: application/json' \
     -d '{"model":"<one-of-the-models>","messages":[{"role":"user","content":"say OK"}],"max_tokens":10}'
   ```
5. **Retire the old key** (get its hash from the inventory query — the DB
   `token` column IS the hash):
   ```bash
   curl -s -X POST $BASE/key/delete -H "Authorization: Bearer $MASTER" \
     -H 'Content-Type: application/json' -d '{"keys": ["<old-hash>"]}'
   ```
6. **Verify the old key is dead**: a completion with the old `sk-` value must
   return `401 token_not_found_in_db`.

## Direct-DB path (last resort / metadata fixes)

`psql -U postgres -d litellm` (on `defaultpg-1`) can edit **metadata only**:
`expires`, `key_alias`, `key_name`, limits. Safe example — clearing a stale
expiry that would reject an otherwise-valid key:

```sql
UPDATE "LiteLLM_VerificationToken" SET expires = NULL
 WHERE key_alias = '<alias>' RETURNING key_alias, expires;
```

After ANY direct DB change: `kubectl -n home rollout restart deploy/litellm`
— litellm caches verification tokens in redis, and stale cached entries
(especially a past `expires`) survive until the restart. Never write the
`token` column. A lost `sk-` value is never recoverable from the DB — replace
via § standard rotation.

## Gotchas (learned 2026-12-01/02)

- The 2026-12-01 rotation attempt stored a raw 64-hex **hash** as the "new
  key" — litellm rejected it (`expected to start with 'sk-'`), and with the
  `sk-` prefix it failed the hash lookup. Hashes are not keys.
- In-place rotations inherit the old `expires` — always clear or extend.
- Direct DB expiry fixes need the litellm restart (redis cache), and the
  first post-restart key test is the real test.
- Virtual keys can be generated short (`sk-` + 22 chars) — length is not a
  validity signal; the completion test is.
- **`key_alias` must be unique across all keys** — `/key/generate` 400s with
  `Unique key aliases across all keys are required` while the old key still
  holds the alias. The zero-downtime flow therefore generates under a
  `<alias>-rotating` temp alias, then renames back with
  `POST /key/update {"key": <stored-hash>, "key_alias": <alias>}` after the
  old key is retired. `rotate-litellm-key.sh` does this automatically.
- `duration` is a **string** (`"30d"`, `"1h"`) — an integer seconds value
  fails validation.
- `/key/delete` and `/key/update` both accept the **stored hash** as the key
  identifier — this is how you retire a lost key (its `sk-` value is gone,
  the hash is not).
