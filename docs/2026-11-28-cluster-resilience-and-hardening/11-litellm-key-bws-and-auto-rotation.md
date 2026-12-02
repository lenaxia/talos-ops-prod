# Plan 11 — LiteLLM virtual keys: BWS/ESO migration + automated rotation

**Date:** 2026-12-02
**Status 2026-12-02 (evening):** EXECUTED, both phases — with one major
architecture deviation. Initial diagnosis blamed "PushSecret is
CREATE-ONLY for BWS"; **that diagnosis was wrong** (corrected same
night): the provider's push DOES update in place — the code path is
list → match(key, note, project) → `UpdateSecret`. The real culprit was
a **note mismatch** (CLI-created BWS secrets carried catalog-pointer
notes; the pushes were note-less), which makes neither match condition
true → fall-through to CreateSecret. Verified: with matching (empty)
notes, a changed value updates in place, single secret, no duplicate.
The push matching is stateless (fresh list+compare every push), so
controller restarts are safe. BWS REST machine-auth remains a dead end
(could not replicate the CLI's token exchange). The rotator
therefore writes a **handoff Secret** (`flux-system/litellm-rotator-handoff`)
that IS the rotation source of truth; ExternalSecrets read it through a
local kubernetes SecretStore (`local-litellm`, SA-scoped to exactly that
secret), and Reloader rolls consumers. DR: the handoff/target Secrets
live in etcd (backed up); BWS holds no litellm keys anymore — post-restore,
re-rotate (a restored cluster's key values may be keys the DB has
retired). Everything else (fail-safe gating, state, alerts, monthly
cadence) shipped as designed. First fully automated production rotation
of all three keys: 2026-12-02 21:08 UTC, ~40s total, 388 SpendLogs rows
re-attributed, consumers verified cut over. See the worklog for the
incident-grade debugging trail (PushSecret split brain, ES schema
nits, state jsonpath bug).

**Prerequisite:** the manual rotation flow (dual-key, temp alias,
usage-history re-attribution, verified-cutover finisher) — proven
2026-12-02 on a live consumer with real cost history.

## Problem

LiteLLM virtual-key rotation is currently operator-driven end to end:
generate via the tool, deliver the new value (sops file + git + Flux, or a
live secret patch), restart the consumer, finish, sweep. Two structural
costs:

1. **Repo-managed keys ride git.** The three service keys
   (`mamahuhu`, `librechat`, `open-webui`) live in sops files — every
   rotation is a commit, and the ciphertext for every historical value
   lives in git history forever. Cutover includes a push→Flux round-trip.
2. **Rotation happens only when a human remembers.** No expiry on the
   service keys means no forcing function; the CI-key fleet shows what
   forgetting looks like (20+ keys expired 2026-11-27 and dead until
   re-issued manually).

The end-state: in-cluster consumers get their litellm keys from BWS via
ESO (no git churn, fast cutover), and a CronJob rotates them on a
schedule with **fail-safe, cutover-verified** semantics.

## Decision

Two phases, strictly ordered — Phase 1 defines the automatable scope:

### Phase 1 — move in-cluster virtual keys to BWS/ESO

| key | current store | target |
|---|---|---|
| `mamahuhu` | sops `apps/home/mamahuhu/app/secret.sops.yaml` | BWS `litellm-key-mamahuhu` + ExternalSecret → existing Secret `mamahuhu` (home) |
| `librechat` | sops `apps/home/librechat/secret.sops.yaml` | BWS `litellm-key-librechat` + ExternalSecret → existing Secret `librechat` (home) |
| `open-webui` | sops `apps/home/localai/open-webui/secret.sops.yaml` | BWS `litellm-key-open-webui` + ExternalSecret → existing Secret `openwebui` (home) |
| `llmsafespaces-org`, `LLMSafeSpaces K8s MCP` | live Helm-managed secrets | BWS + ESO **if** the app's secret refs permit (open question, below) |

Mechanics (same pattern as the 22 existing ExternalSecrets):

- BWS secrets created in the `bws` ClusterSecretStore project; values
  seeded from the current sops files (workstation, values never printed).
- ExternalSecrets **target the existing Secret names and keys** so no
  consumer `secretKeyRef` changes and no HelmRelease values change.
- Consumers keep `reloader.stakater.com/auto: "true"` (already present
  via the kyverno policy) → ESO refresh (≤30m) + Reloader = automatic
  cutover on value change, no git involved.
- sops fields decommissioned after a soak (transitional pattern, as done
  for vaultwarden-admin).
- Tool extension: `rotate-litellm-key.sh` gains `--deliver bws:<key>` and
  `test bws:<key>` modes (same write mechanics as `rotate-bws.sh`:
  fingerprint-only output).

**Open question (llmsafespaces):** that release is Helm-managed outside
Flux. An ESO-managed Secret with the same name as a Helm-created Secret
creates ownership friction (Helm upgrade may reset it; ESO re-syncs —
flapping). Resolution options: (a) a new Secret name + one manual Helm
values update pointing the app at it, or (b) leave those two keys on the
k8s-delivery path (S2) and auto-rotate only the Flux-managed set. Decide
at implementation time by inspecting the release's secret refs.

**Acceptance tests:** each ExternalSecret reaches `Ready=True`, target
Secret byte-identical to the prior sops-deployed value, consumer pods
unchanged and auth-checking (`test k8s:`), sops fields removed, catalog
entries re-pointed (`deliver: bws:…`).

**Rollback:** re-apply the sops files (git revert), delete the
ExternalSecrets and BWS secrets.

### Phase 2 — automated rotation (monthly, operator-selected cadence)

A CronJob (the rbac-audit pattern: repository-hosted manifest, scoped
ServiceAccount, image with curl+jq+bws CLI) runs the same flow the
operator runs today, minus the operator:

```
for each key where catalog policy {auto: true} and interval elapsed:
  1. generate replacement        (metadata copy, temp alias — in-cluster
                                  API: http://litellm.home.svc:4000, no
                                  port-forward)
  2. write new value to BWS      (BWS write token, see prerequisites)
  3. WAIT AND VERIFY cutover:
       a. target Secret updated by ESO (watch value fingerprint)
       b. Reloader rolled the consumer (rollout complete)
       c. new key auth-checks AND old key's last_active stops advancing
  4. only on verified cutover:
       retire old key, re-attribute SpendLogs, sync counter,
       rename the -rotating key back
  5. report success/failure
```

**Fail-safety is the core of the design, not an add-on:**

- Step 4 is *gated* on step 3 — an unverified cutover NEVER retires the
  old key. Worst case of any mid-flow failure is an open dual-key window,
  which is stable and harmless (consumer keeps working on the old key).
- Pending rotations are **resumable, not stateful**: the
  `<alias>-rotating` marker is self-describing in the litellm DB. The next
  run finds it, checks whether the consumer is on the new value, and
  finishes or rolls forward. A stuck pending (e.g. ESO down) alerts after
  N consecutive runs instead of acting.
- Alerting on failure/stuck via the existing path (alertmanager →
  pushover/email), including "rotation due but blocked" states.
- First deployment runs in dry-run/report-only mode for one cycle.

**Execution substrate — straight CronJob, not Fission/functions (decision
2026-12-02, operator runs Fission):** the rotation flow is a state machine
with long waits (ESO sync ≤30m, Reloader rollout, verified-cutover
polling) — request-scoped functions would have to split it across
invocations, losing the "failed run = one stable resumable pending"
property. The rotator's privileged credentials (BWS write token, litellm
admin) get the smallest auditable surface on a plain CronJob + scoped
ServiceAccount, and the scheduler's dependency chain stays minimal (every
extra component — function pools, executor — weakens the fail-safe
thesis). The declarative-policy role is already played by
rotation-catalog.yaml, so a custom operator+CRD would add code without
adding capability. Fission remains a good fit if an event-reactive or
on-demand "rotate now" trigger is ever wanted — it would invoke the same
substrate-agnostic script.

**New prerequisite — BWS write credential:** the rotator needs a BWS
machine-account token with **write** scope on the project (the ESO store
token is sync/read). Stored as a namespaced Secret for the CronJob,
created and rotated per the secret-rotation runbook. This is the only new
privileged credential the plan introduces.

**Scope boundary — what deliberately stays manual:**

- **External consumers** (`Terraform`, `Home Assistant`, github CI keys):
  the new value must land outside cluster reach (GH org secrets, HA
  config) — the loop cannot close. Mitigation: alerting on
  expiring-soon/expired named keys (query: `rotate-litellm-key.sh list
  --expired` as a scheduled check) so re-issue is reminded, not
  remembered.
- **Master key** (`LITELLM_MASTER_KEY`): tier-0, sops-vaulted, rotated
  only in a deliberate manual ceremony (restart required, all consumers
  affected).
- CI keys keep their expiry-driven lifecycle (90d class) — natural
  forcing function; the alert covers the backlog.

**Acceptance tests:** one full automated cycle per key observed
(generate → BWS → ESO → Reloader → verified cutover → finisher), zero
consumer errors during cutover, usage history intact post-rotation
(counter = logs sum, lineage present), kill-switch: pausing the CronJob
leaves all keys valid; simulated failure (BWS write error injected)
leaves a stuck pending + alert, no retirement.

**Rollback:** disable the CronJob (all keys remain valid — rotation is
additive), revert catalog policy, optionally revert Phase 1 per above.

## Maintenance notes

- Rotation cadence: **monthly** (operator-selected 2026-12-02). 5 keys ×
  12/year is trivial load; bounds consumer-held value exposure to ~30d.
- The rotation catalog (`scripts/rotation-catalog.yaml`) becomes the
  policy source: `auto: true|false`, `interval: 30d` per key; the
  rotator and `rotate-secret.sh` dispatch share it (one dispatch DB, per
  the existing tenet).
- Each automated rotation appends to the same tombstone/lineage chain as
  manual ones — audit queries don't care who rotated.
- Relationship to tenets: extends the ESO/BWS migration (plan 05) to the
  last repo-managed app-consumed secrets; rotation-DB-as-executable-
  knowledge (rotation catalog) gains a scheduler consumer.
