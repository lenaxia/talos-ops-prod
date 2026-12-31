# LiteLLM key rotation runbook

Applies to the litellm proxy (`home/litellm`, chart via app-template, image
`ghcr.io/berriai/litellm`). Covers **virtual keys** — the per-consumer keys
litellm issues (`sk-…`). The **provider keys behind litellm** (OpenAI, ZAI,
Google, Slack, Firefly…) rotate at their providers and live in BWS — see
`docs/secret-rotation-runbook.md`; not covered here.

All scenarios use `scripts/rotate-litellm-key.sh` (aliased `rlk` below for
brevity). Prereqs: workstation `sops-key apps` works (age key in
`/dev/shm/sops/apps.key`) and admin `kubectl`.

## Pick your scenario

| # | situation | delivery | old key during cutover | section |
|---|---|---|---|---|
| S1 | routine rotation, repo-managed catalog key (mamahuhu, librechat, open-webui) | handoff Secret, ESO+Reloader (no git) | stays valid (zero downtime) | [S1](#s1--routine-rotation-catalog-key-recommended) |
| S2 | in-cluster consumer NOT in this repo (llmsafespaces, k8s-mcp) | live k8s secret patch | stays valid | [S2](#s2--in-cluster-consumer-outside-this-repo) |
| S3 | external consumer (Terraform, Home Assistant, github CI, personal tools) | printed once, you deliver by hand | stays valid | [S3](#s3--external-consumer-manual-delivery) |
| S4 | **compromised key** — old key must die now | any (usually print) | **killed immediately** (brief auth gap) | [S4](#s4--compromised-key-kill-first) |
| S5 | **expired key re-issue** (old key already dead — the Nov-27 CI sweep class) | usually print (CI stores) | already dead; `--delete-old` | [S5](#s5--expired-key-re-issue) |
| S6 | decommission: kill a key, no replacement | — | killed | [S6](#s6--decommission) |

**Most common in practice:** S5 by volume — the short-lived budget-capped
CI/personal keys (all `github/lenaxia/*`, `roocode`, `serena-*`, …) expire
on purpose and need re-issue (`list --expired` shows the backlog; 20+ keys
expired 2026-11-27). S1 is the routine hygiene path for the three service
keys — the only fully hands-off flow.

## S1 — routine rotation, catalog key (recommended)

Catalog keys: `litellm-key-mamahuhu`, `litellm-key-librechat`,
`litellm-key-open-webui`. Delivery is the **handoff Secret**
(`flux-system/litellm-rotator-handoff`, the rotation source of truth —
plan 11): the ExternalSecrets read it through the local kubernetes
SecretStore `local-litellm`, Reloader restarts consumers on change.
**No git commit, no Flux sync** — the whole rotation is cluster-local and
takes seconds. Zero downtime: the old key stays valid until the consumer
restarts on the new one.

```bash
# 1. generate + deliver into the handoff Secret (prints only a fingerprint)
scripts/rotate-secret.sh litellm-key-mamahuhu
#    ad-hoc equivalent with options:
#    scripts/rotate-litellm-key.sh rotate mamahuhu --days 90 \
#      --deliver k8s:flux-system/litellm-rotator-handoff:mamahuhu --test

# 2. force the ESO pull (seconds; Reloader then rolls the consumer)
kubectl -n home annotate externalsecret mamahuhu-litellm   reconcile.external-secrets.io/triggeredAt="$(date +%s)" --overwrite

# 3. verify the live in-cluster secret carries the new key
scripts/rotate-litellm-key.sh test k8s:home/mamahuhu:litellm-api-key
kubectl -n home rollout status deploy/mamahuhu        # Reloader did it

# 4. finish: retire old key, re-attribute its full usage history,
#    sync the counter, rename the new key back to 'mamahuhu'
scripts/rotate-litellm-key.sh delete mamahuhu

# 5. ~10 min later (busy keys): sweep late-flushed log rows
scripts/rotate-litellm-key.sh sync mamahuhu
```

Between steps 1 and 4 the rotation is in its **dual-key window**: old key
live in the pod, new key valid and alias-parked under
`mamahuhu-rotating`. Nothing breaks if you stop mid-flow — the consumer
keeps working on the old key; resume with step 4 any time.

**This entire flow runs itself**: the `litellm-key-rotator` CronJob
(flux-system, monthly, 2nd 04:00) performs S1 for all three keys with
verified cutover and usage-metric preservation, alerts on failure
(`LitellmKeyRotationJobFailed` / `LitellmKeyRotationOverdue`). Manual
runs: `kubectl -n flux-system create job --from=cronjob/litellm-key-rotator <name>`;
the state ConfigMap (`litellm-key-rotator-state`) enforces the 30-day
interval — use the job's script flags (`--force`, `--key <alias>`,
`--dry-run`) to override.

**Rotator internals (2026-12-31 hardening):** the job image is
`ghcr.io/lenaxia/k8s-psql` (kubectl matching the cluster minor + psql +
gh; build in `lenaxia/containers`). DB access is network SQL to
`defaultpg-rw` as the **litellm app user** (`DATABASE_URL` from
`home/litellm`, the same secret the master key comes from) with TLS
verified against `databases/cnpg-ca-secret` — the `databases` pods/exec
Role is gone (exec as superuser into any DB pod was the standing risk).
Same flow for the openwebui hook (its own `DATABASE_URL`).

## S1.5 — in-cluster GH fleet (CI keys, monthly, automated)

The same CronJob also rotates the `github/lenaxia/*` CI keys (S5 class)
and pushes each new `sk-` value straight into the repo's Actions secret
via `gh secret set`. Credential: a dedicated **GitHub App** (Secrets:
read/write + Metadata: read), installed on the nine CI-key repos, PEM +
ids in `flux-system/litellm-key-rotator-github-app`; the job mints a
1-hour installation token per run (RS256 JWT). While that secret is a
placeholder the fleet is skipped with a warning — the S1 rotations are
unaffected.

**One-time setup (operator):**
1. github.com → Settings → Developer settings → GitHub Apps → New GitHub
   App: name `litellm-key-rotator`, no callback/webhook, permissions
   **Secrets: Read and write** + Metadata: Read (repository).
2. Install on the nine repos in `GFLEET` (rotator/script.yaml).
3. Note the App ID (app settings), the installation ID (the URL of the
   installed app's page), and download the `.pem`.
4. Fill the placeholders:
   `sops kubernetes/apps/home/localai/litellm/rotator/secret.sops.yaml`,
   commit + push.
5. Observe: `kubectl -n flux-system create job --from=cronjob/litellm-key-rotator litellm-key-rotator-manual`
   — each gh key line should end `OK (gh delivery: …)`; verify a repo
   secret's `updatedAt` (`gh secret list -R lenaxia/<repo>`).

**Caveat:** Actions secrets cannot be read back, so the cutover proof for
this fleet is delivery-timestamp + the new key's auth-check BEFORE the
old one is retired. A workflow that read the old secret seconds before
the push can 401 once — negligible for sparse CI keys.

## S2 — in-cluster consumer outside this repo

Consumer holds its key in a live (Helm-managed, non-Flux) secret — e.g.
llmsafespaces. Nothing syncs it, so delivery patches the secret directly
and **you** restart the consumer.

```bash
scripts/rotate-litellm-key.sh rotate llmsafespaces-org --test \
  --deliver k8s:llmsafespaces/<secret-name>:<field>
kubectl -n llmsafespaces rollout restart deploy/<app>
scripts/rotate-litellm-key.sh test k8s:llnsafespaces/<secret-name>:<field>   # typo-check carefully
scripts/rotate-litellm-key.sh delete llmsafespaces-org
scripts/rotate-litellm-key.sh sync llmsafespaces-org
```

## S3 — external consumer, manual delivery

Terraform, Home Assistant, github Actions secrets, vscode tools. The new
`sk-…` is printed **exactly once** — deliver it to the consumer's store
immediately; it is unrecoverable afterwards (DB keeps only its hash).

```bash
scripts/rotate-litellm-key.sh rotate Terraform --test     # prints the key once
# ...deliver by hand (GH repo secret / HA config / etc.)...
scripts/rotate-litellm-key.sh delete Terraform             # after consumer confirmed on new key
scripts/rotate-litellm-key.sh sync Terraform
```

Lost the printed value before delivering? Nothing to recover — clean up
(`delete Terraform-rotating`) and rotate again.

## S4 — compromised key, kill first

The old key must stop working **immediately**; accept that the consumer
401s until it gets the new value.

```bash
scripts/rotate-litellm-key.sh rotate <key> --delete-old --test
# old key is dead NOW; deliver the new value to the consumer as fast as
# possible (S1/S2/S3 delivery mechanics apply)
```

Just need it dead with no replacement: `scripts/rotate-litellm-key.sh delete <key> --yes`.

## S5 — expired key re-issue

The tool refuses to inherit a past expiry (2026-12-01 incident class), so
an explicit lifetime is required. The old key is already dead →
`--delete-old` is safe and keeps the alias clean in one shot.

```bash
scripts/rotate-litellm-key.sh list --expired       # the backlog
scripts/rotate-litellm-key.sh rotate <alias> --days 90 --delete-old --test
# deliver the new key to the consumer (CI: update the repo/organizational
# secret), then — no finisher needed, --delete-old already ran it:
scripts/rotate-litellm-key.sh sync <alias>
```

**CI keys (`github/lenaxia/*`, added 2026-12-31):** one-click via the
catalog — each repo's Actions secret is `OPENAI_API_KEY` and delivery goes
through the gh CLI (`--deliver gh:<owner>/<repo>:OPENAI_API_KEY`, sealed-box
encryption handled by gh; value piped via stdin, never argv):

```bash
scripts/rotate-secret.sh litellm-key-gh-ai-workflows   # generate → deliver → auth-check → retire → re-attribute
gh secret list -R lenaxia/ai-workflows                 # verify the updatedAt timestamp
scripts/rotate-litellm-key.sh sync github/lenaxia/ai-workflows   # optional late-flush sweep
```

Verification is timestamp-only — GitHub Actions secrets cannot be read
back, so there is no `test gh:` equivalent (the `--test` auth-check still
validates the NEW key against litellm before the old one is retired).

## S6 — decommission

```bash
scripts/rotate-litellm-key.sh delete <key> --yes
```

Usage history is NOT re-attributed (nothing to tie it to) — it stays in
`LiteLLM_SpendLogs` under the dead hash with the tombstone row resolving
the alias. Remove the consumer's reference to the key as well.

## What the tool does in every rotation

- **Metadata copy**: models, budgets, limits, team/user, metadata
  (aliases, config, permissions) are mirrored onto the new key; expiry
  defaults to the old key's remaining lifetime (`--days N` overrides,
  `--days 0` = never).
- **Temp alias + rename-back**: litellm enforces unique `key_alias`, so
  the new key is generated as `<alias>-rotating` and renamed via
  `/key/update` once the old key is retired. A pending rotation is
  self-describing: `delete <alias>` finds the `-rotating` key and finishes
  the flow (retire + re-attribute + rename) even if the old key was
  already gone.
- **Usage-metric persistence** (see next section): log re-attribution,
  counter sync, tombstone, lineage metadata.
- **Secret hygiene**: master key never echoed; new key printed only in
  `print` delivery mode; stored hashes masked to 12 chars everywhere.

## Usage-metric persistence (rotation keeps the key's identity)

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
  records `rotated_from` / `rotated_at` lineage — walkable chain of
  custody (`sync` walks it, up to 5 hops).

**Async-lag caveat:** litellm flushes SpendLogs on a delay (observed:
minutes). Requests made just before retirement can land under the old hash
*after* the completion-time sweep. The `sync <key>` subcommand re-sweeps
the rotation chain idempotently — run it ~10 minutes after finishing a
busy key's rotation (it is a no-op when clean).

## Verification cheatsheet

```bash
rlk list [--all] [--expired]                 # inventory (named keys by default)
rlk show <key>                               # metadata + lineage (hash masked)
rlk test sops:<repo-path>:<field>            # auth-check a repo sops value
rlk test k8s:<ns>/<secret>:<field>           # auth-check the live in-cluster value
rlk sync <key>                               # idempotent history re-sweep
```

A healthy rotation ends with: consumer on the new key (`test k8s:`
auth-check ok), `show <key>` listing `rotated_from`, spend counter ≈
pre-rotation total, old hash present in the tombstone.

## Failure modes and recovery

| symptom | cause | recovery |
|---|---|---|
| delivery failed after generate (step 1/2) | sops/k8s target issue | old key untouched — `delete <alias>-rotating`, fix the target, rotate again |
| printed key lost before delivering (S3) | value is unrecoverable | `delete <alias>-rotating`, rotate again |
| `delete <alias>` says "no key matches" but a `-rotating` key exists | old key already retired out-of-band | `delete <alias>` handles it — renames and re-attributes automatically |
| consumer 401s after finisher | consumer never picked up the new key (restart missed) | roll the consumer; the new value sits in its sops/k8s store (`test k8s:` to confirm); or rotate again |
| late SpendLogs rows under old hash | async flush lag | `sync <key>` |
| orphaned `-rotating` key from an aborted run | generate without finisher | `delete <alias>-rotating` |

## Key classes and storage

| class | stored where | plaintext recoverable? |
|---|---|---|
| virtual keys (consumer `sk-…`) | litellm Postgres, `LiteLLM_VerificationToken.token` = **sha256(key)** — hash only | **NO** — shown once by `/key/generate` |
| master key | `LITELLM_MASTER_KEY` in the litellm sops secret (vault-backed) | yes (sops) — treat as tier-0, rotate = sops edit + litellm restart |
| provider keys | BWS/ESO | provider-side |

Because virtual keys are stored hash-only, **a lost key cannot be recovered —
it can only be replaced**. Never write a guessed/hash value into the
`token` column: litellm compares `sha256(presented)` against it, so a
stored hash-of-hash authenticates nothing (2026-12-01 incident: a rotation
tool wrote a 64-hex hash as the "new key" — dead on arrival).

## Consumer map (named keys → where the value lives)

| key alias | consumer | delivery target |
|---|---|---|
| `mamahuhu` | mamahuhu OCR LLM fallback | sops `…/mamahuhu/app/secret.sops.yaml:litellm-api-key` (S1) |
| `librechat` | librechat platform endpoint | sops `…/librechat/secret.sops.yaml:THEKAO_AI_API_KEY` (S1) |
| `open-webui` | openwebui chat backend | sops `…/localai/open-webui/secret.sops.yaml:OPENAI_API_KEY` (S1) |
| `llmsafespaces-org` | llmsafespaces app | live k8s secret in `llmsafespaces` ns (S2) |
| `LLMSafeSpaces K8s MCP` | k8s-mcp integration | live k8s secret (S2) |
| `Terraform` | terraform runs | manual (S3) |
| `Home Assistant`, `hass-openai-tts` | home assistant | manual (S3) |
| `github/lenaxia/*`, `gh-talos-ops-prod`, `k8sGPT` | CI / automation | GitHub repo/org secrets (S3/S5) — `github/lenaxia/<repo>` keys: one-click catalog (`litellm-key-gh-<repo>`, gh delivery, 2026-12-31) |
| `mealie`, `paperless`, `changedetection.io`, … | app-side LLM features | check the app's secret store first (S2/S3) |

## Reference: manual API flow (fallback when the tool is unavailable)

```bash
export SOPS_AGE_KEY_FILE="$(sops-key apps)"
MASTER=$(sops -d kubernetes/apps/home/localai/litellm/secret.sops.yaml \
  | yq '.stringData.LITELLM_MASTER_KEY')        # never echo this
kubectl port-forward -n home svc/litellm 14000:4000 &
BASE=http://127.0.0.1:14000

# inventory (token column IS the sha256 hash — identity only, never a key)
kubectl exec -n databases defaultpg-1 -c postgres -- \
  psql -U postgres -d litellm -tA -F'|' -c \
  "SELECT key_alias, key_name, expires, max_budget, spend \
   FROM \"LiteLLM_VerificationToken\" ORDER BY key_alias"

# generate (mirror the old row's metadata; unique alias required → temp
# alias, rename back after the old key dies)
curl -s -X POST $BASE/key/generate -H "Authorization: Bearer $MASTER" \
  -H 'Content-Type: application/json' \
  -d '{"key_alias":"<alias>-rotating","duration":"90d","max_budget":<n>}' | jq '{key, token_id}'

# retire the old key by its stored hash (works even when the sk- value is lost)
curl -s -X POST $BASE/key/delete -H "Authorization: Bearer $MASTER" \
  -H 'Content-Type: application/json' -d '{"keys":["<old-hash>"]}'

# rename the replacement back to the real alias
curl -s -X POST $BASE/key/update -H "Authorization: Bearer $MASTER" \
  -H 'Content-Type: application/json' \
  -d '{"key":"<new-hash>","key_alias":"<alias>"}'
```

Manual rotations do **not** re-attribute SpendLogs or sync the spend
counter — prefer the tool; if you must go manual, run
`rotate-litellm-key.sh sync <alias>` afterwards to tie the history to the
new key.

## Direct-DB path (metadata fixes only)

`psql -U postgres -d litellm` (on the `defaultpg` primary) can edit
**metadata only**: `expires`, `key_alias`, `key_name`, limits. Example —
clearing a stale expiry:

```sql
UPDATE "LiteLLM_VerificationToken" SET expires = NULL
 WHERE key_alias = '<alias>' RETURNING key_alias, expires;
```

After ANY direct DB change: `kubectl -n home rollout restart deploy/litellm`
— litellm caches verification tokens in redis, and stale cached entries
(especially a past `expires`) survive until the restart. Never write the
`token` column. A lost `sk-` value is never recoverable from the DB —
replace via rotation.

## Gotchas (learned 2026-12-01/02)

- The 2026-12-01 rotation attempt stored a raw 64-hex **hash** as the "new
  key" — litellm rejected it (`expected to start with 'sk-'`), and with the
  `sk-` prefix it failed the hash lookup. Hashes are not keys.
- In-place rotations inherit the old `expires` — always clear or extend.
- Direct DB expiry fixes need the litellm restart (redis cache), and the
  first post-restart key test is the real test.
- Virtual keys can be generated short (`sk-` + 22 chars) — length is not a
  validity signal; the completion test is.
- **`key_alias` must be unique across all keys** — `/key/generate` 400s
  with `Unique key aliases across all keys are required` while the old key
  still holds the alias. Hence the tool's temp-alias + rename-back flow.
- `duration` is a **string** (`"30d"`, `"1h"`) — an integer seconds value
  fails validation.
- `/key/delete` and `/key/update` both accept the **stored hash** as the
  key identifier — this is how you retire a lost key (its `sk-` value is
  gone, the hash is not).
- `/key/update` accepts `spend` (writes the counter) but silently ignores
  `model_spend` — per-model detail lives in SpendLogs regardless.
- force-flux-sync.sh discovers the GitRepository by origin-URL match
  (`home-kubernetes`); the repo object is NOT named `flux-system`.

## Auth-storm attribution join (#2420 class 3)

Scope: bursts of 401s on the `ai.${SECRET_DEV_DOMAIN}` litellm route
(dead-key replay) and — since the 2026-12-20 edge guard — router-level 429s
on the same route (the shed signal). The recorded storm: the 2026-12-14
incident, ~250 auth exceptions over 2.5h from **9 external IPs** replaying
keys killed by the leaked-key rotation — GET `/v1/models` key-validation
loops + POST `/v1/chat/completions` spend attempts (see the
`LitellmAuthFailureBurst` alert's comment in
`kubernetes/apps/monitoring/alerts/vmrule.yaml`). That rotation ran inside
the #2307 model-hierarchy probe window, which is why the issue records the
storms as correlated with model-tier application: the same window carried
both the fleet's scaled provider usage and the credential churn that made
the replayed keys dead.

**Why the principal is unattributed at the sources by default:**

- traefik accessLog drops headers by policy (plan 03: `fields.headers.
  defaultMode: drop`, `Authorization`/`Cookie` redacted) — no key, no user
  in the ingress logs; ClientHost IS retained (and is the REAL client IP —
  the websecure entrypoint trusts Cloudflare's ranges, so X-Forwarded-For
  is restored).
- litellm SpendLogs keys attribution on the virtual key, and an auth
  failure never writes a key-attributed row — the calling key resolves to
  nothing (`401 token_not_found_in_db`). A dead-key storm is unattributable
  AT litellm by construction; the `token_not_found` fingerprint itself is
  the diagnosis (a key that no longer exists = a rotation victim being
  replayed).

**The join — three identity-bearing sources, correlated on time+path+IP:**

1. **traefik accessLog** (json, `kubectl -n networking logs -l
   app.kubernetes.io/name=traefik`): `ClientHost` + `RouterName` + `Path` +
   `DownstreamStatus`. Filter the litellm router and 401/429 codes; ClientHost
   is the attribution anchor (per-IP, real client).
2. **authelia request log**: the forward-auth verdict per request for the
   `ai.` host — anonymous (no-session) rejections from the same IPs confirm
   the source is not an authenticated user.
3. **litellm DB** (`psql -U postgres -d litellm`): `LiteLLM_SpendLogs`
   carries `requester_ip_address` / `api_key` / `status` (spend+error logs
   are enabled — the 2026-10-05 note in the litellm config). Rows from a
   LIVE key in the same window = a valid-key consumer misbehaving (check
   `flux-system/litellm-key-rotator-state` first); the absence of rows +
   `token_not_found_in_db` errors = dead-key replay.

**Correlation rule:** an access-log 401/429 burst whose ClientHosts match
authelia anonymous denials and litellm `token_not_found` exceptions is a
dead-key replay from those sources → resolve which alias died (rotator
state), finish its rotation (S5 re-issue / S6 decommission above), and
**block the sources at the Cloudflare WAF** — the edge rate limiter bounds
the burst RATE, not the identity; the WAF block is the identity-level stop.

**Guard status (2026-12-20):** the ai. route carries
`networking-chain-authelia-litellm@kubernetescrd`
(`middlewares-litellm-rate-limit`: avg 10/s, burst 20/s, per source — see
the sizing note in `kubernetes/apps/networking/traefik/middlewares/
middlewares.yaml`). An unbounded-retry consumer sheds at the edge
(router-level 429s — `LitellmEdgeRateLimitShed` watches for exactly that).
The observed SLOW replay class (~0.03 rps per IP, hours-long) is below any
sane rate limit by orders of magnitude; it is bounded by THIS join + the
WAF, never by rate.

**Live verification (first post-deploy pass):**

1. `kubectl -n networking get middleware middlewares-litellm-rate-limit
   chain-authelia-litellm` — both CRs applied and age-consistent with the
   Flux sync.
2. Router wired: `curl -s http://<worker>:8082/metrics | grep -E
   'traefik_router_requests_total\{.*litellm'` — a series with a
   `router=~".*litellm.*"` label must exist (`addRoutersLabels` is on)
   before the 429-shed alert can fire.
3. Functional shed test (from an allowed source): ~25 rapid
   `curl -s -o /dev/null -w '%{http_code}\n' -H 'Authorization: Bearer
   sk-garbage' https://ai.${SECRET_DEV_DOMAIN}/v1/models` — expect 401s
   until the 20-request burst bucket empties, then 429s. A 401-then-429
   pattern IS the guard working.
4. Alerts armed: `kubectl -n monitoring get vmrule | grep -i litellm` and
   confirm both `LitellmAuthFailureBurst` (service 401s) and
   `LitellmEdgeRateLimitShed` (router 429s) are loaded.
5. Attribution join dry-run: pull one 401 ClientHost from the access log and
   walk the three-source join above end-to-end once — the runbook is only
   proven when one storm (or one synthetic dead-key test) completes the
   join.
