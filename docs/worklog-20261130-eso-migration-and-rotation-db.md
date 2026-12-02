# Worklog — ESO/BWS migration executed, rotation DB, vars-file decomposition

**Dates:** 2026-11-30
**Scope:** Plan 05 Phase 3 executed end-to-end: ESO chain deployed earlier this day,
then all provider-rotated/shared secrets migrated (5 batches + a pgadmin catch),
the rotation catalog turned into the single dispatch DB for every secret class,
vars-file decomposition completed to the §1D endgame, dormant secrets removed,
and BWS-outage visibility added.

## TL;DR

- **ESO is live and authoritative for provider credentials**: 19 ExternalSecrets
  across 7 namespaces, all `SecretSynced`; 30 BWS keys, every one covered by a
  rotation catalog entry.
- **Rotation is one dispatch table now** (`scripts/rotate-secret.sh`): `oidc`
  handler is ESO-aware (pushes plaintext to BWS, updates only the authelia
  digest in sops), `bws` handler for one-sided randoms (value never echoed —
  length + hash prefix only), `random` for sops one-sided, `manual` entries
  carrying `bws-key` pointers for provider-side rotations.
- **Vars file decomposed**: 87 → 71 keys. What remains is domains/hosts, the AWS
  SMTP host/port/from trio, `SECRET_CLOUDFLARE_EMAIL`, the authelia OIDC HASHED
  block, the 9 sops-mode OIDC plaintexts (dawarich/komga/minio/opengist/overseerr/
  seerr/llmspaces/tailscale/test — migrate with the authelia block, post-cutover),
  and session keys.
- **Removed entirely**: k8sgpt (dead), linkwarden (dead — authelia client block,
  catalog entry, orphaned BWS key included), the two dormant longhorn backup
  secrets (`longhorn-backup-s3`, `longhorn-minio-secret` — backup-target values
  were commented out).
- **Migrated**: vaultwarden ADMIN_TOKEN; cloudflare-ddns (CF token + shared
  pushover pair); victoria-metrics alertmanager pushover (`*_file` via
  `spec.secrets` mount — same BWS keys as ddns, one rotation point); external-dns
  CF token; litellm's 7 external provider keys; 8 OIDC plaintexts (litellm,
  grafana, open-webui, mealie, librechat, outline, immich, pgadmin); outline +
  tinyrsvp SMTP creds; dnslb Tailscale preauth; cert-manager's two zone-scoped
  Cloudflare DNS-01 tokens; firefly-importer SimpleFin.
- **pgadmin catch**: the OIDC plaintext lived in `config/config_local.py` — a
  `.py` file no YAML scan sees; Flux substituted it into a rendered ConfigMap.
  Now `os.environ` + secretKeyRef; plaintext never renders into a CM.
- **BWS outage visibility**: VMPodScrape on the ESO controller + `ExternalSecretNotReady`
  VMRule (Ready=False for 10m) — the alert candidate the pilot file called out.
- **Left alone by decision**: `networking/cloudflared` (dead config, no ks),
  runners (3 failed helmreleases — separate problem, PATs correctly sops-side),
  authelia tier-0 block, boot-required internals (MinIO root, admin passwords,
  DB-generated creds).

## Incidents during rollout

1. **BWS duplicate keys** — first push block created 3 secrets, then died on
   librechat's leading-dash value (clap parsed `-…` as a flag); `set -e` hid the
   successes. ESO refuses ambiguous keys ("more than one secret found"). Deleted
   the dups; `bws secret create` now takes `--` before positionals (librechat's
   value starts with `-`). Rotation scripts carry the same guard.
2. **grafana v80–v82 helm rollbacks** — chart 14.x `envValueFrom`: the value IS
   the valueFrom body (I nested one level deep). The persisted failures were helm
   retrying a stale spec while the ks churned; v84 went clean.
3. **Concurrent agent session** — another session landed the vector
   redaction-canary envsubst fix (`ad1045d1`) mid-window; no conflicts.
4. **sops 3.13 CLI** — workstation has three sops builds; 3.13 turned `--unset`
   into the `unset` subcommand. Ledger used the brew binary's subcommand form.

## Same-day addendum: plan 04 §6 completion + plan 07 last mile (alerting)

- **Secret-access alerting (plan 04's stated remainder)**: vector now counts
  successful get/list of Secrets by non-allowlisted identities
  (`kube_secret_reads_unexpected_total`, unlabeled — see bug note) and streams
  full forensic detail (user/verb/secret/namespace/sourceIP/userAgent) to
  VictoriaLogs under `event_type="kube_secret_read_unexpected"`.
  `SecretReadsUnexpected` VMRule (warning) fires on volume; VL carries identity.
  Allowlist: kubelet projections, flux controllers, reloader, vmagent/operator,
  cert-manager trio, ESO, kubernetes-mcp, longhorn-manager, kube-controller-manager.
  First real unexpected reader observed: llmsafespaces-controller — a legit
  app controller; add to the allowlist on next pass (it fires today by design).
- **Bugs found and fixed in the audit pipeline**: (1) vector 0.59
  `log_to_metric` silently drops label templates — counters are unlabeled by
  design now (VRL metric-event emission passes `vector test` but the exporter
  then drops those events); (2) the pre-existing age-key transform crashed on
  LIST events (unguarded null objectRef.name before `string!`); (3) the
  kube_audit file source replayed the whole audit file on every pod restart
  (fresh emptyDir checkpoints) — `read_from: end` now; (4) null-guarded
  responseStatus.code.
- **Alert routing (plan 07 last mile)**: alertmanager gained an email receiver
  through the in-cluster relay (smtp-relay.networking:587, recipient
  allow-listed to the dev domain) — critical alerts now page pushover AND
  email. Verified in the rendered `vmalertmanager-victoria-metrics-config`
  secret. Actual email delivery requires the rotated SES SMTP credential:
  operator creates it in the AWS console, then
  `scripts/set-relay-upstream.sh < secrets.env` (blind stdin flow).
- **Concurrent-session conflict fixed**: the other session's VLSingle
  `delete.enable: true` (bare bool) broke helm SSA — every victoria-metrics
  upgrade rolled back (including the email one). Quoted to string; v92 clean.

## Same-day soak verification (2026-11-30 evening) — most of it done

- [x] cloudflare-ddns hourly run: Complete, all six records "Unchanged" (clean
      Cloudflare API round-trips on the ESO-sourced token)
- [x] pushover delivery: SYNTHETIC critical alert (alertmanager API) — notify
      fired; confirm the phone buzz
- [x] email leg: relay accepted alertmanager@thekao.cloud -> ops@thekao.cloud
      (9 notify lines, 250s) — accept-and-discard until the SES credential;
      delivery goes live when the operator runs set-relay-upstream.sh
- [x] secret-access counter: kube_secret_reads_unexpected_total flowing in VM
      (unlabeled by design); VL forensics captured the first unexpected reader
      (llmsafespaces-controller — allowlisted same day)
- [x] pipeline clean: zero vector mapping errors after the null-guard/replay fixes
- [ ] SSO logins (browser): pgadmin, immich, grafana, outline, mealie, librechat,
      open-webui, litellm — technical preconditions verified (pods Running, ESO
      secrets synced, plaintexts unchanged + authelia hashes unchanged), so
      expect pass; needs one human login each

**Bugs found during verification:** (1) the relay NetworkPolicy pre-dated the
alertmanager wiring — monitoring/vmalertmanager had no ingress rule, so the email
route connected to nothing (silently: relay showed zero traffic, AM showed no
errors); (2) my email-route edit clobbered the KubeNode pushover route (edit
anchor matched the wrong pushover block) — restored; (3) the duplicate
pushover-critical route it created is gone (v93 upgrade verified the route tree).

## Same-day: opengist + dawarich OIDC — migratable set complete

The remaining 8 clients split on inspection: opengist (OG_OIDC_SECRET) and
dawarich (OIDC_CLIENT_SECRET) hold app-side plaintexts in their own sops
secrets -> migrated (per-app oidc ExternalSecrets, second envFrom entry,
catalog bws-keys; rotation now one-click for 10/16 clients). The other six
(overseerr, seerr, minio, komga, tailscale, llmsafespaces) store the client
secret in app-internal config stores (UI/console-configured) — no git-side
target exists; their vars plaintexts are the rotation reference copies and
STAY deliberately (rotation = script updates authelia hash + operator re-enters
the value in each app UI). Cleanup ledger += drop OPENGIST/DAWARICH plaintexts
from their sops files and the vars file after soak.

## Same-day: RBAC posture verification (plan 04 follow-through)

**Swept:** all ClusterRoles granting secrets list/watch at cluster scope, every
ClusterRoleBinding of them to ServiceAccounts, all namespaced RoleBindings
(none grant secrets to any SA), default-SA automount across deployments.

**Removed:** `kyverno:admin` ClusterRoleBinding (our own 16-month-old rbac.yaml)
— granted built-in `admin` (full cluster-wide secrets read) to SA
`kyverno/kyverno`, which NO workload uses. Dormant full-admin token slot; chart
RBAC covers all running controllers. Flux-pruned, kyverno 12/12 pods healthy.

**Verified intentional (cluster-wide secrets listers, allowlist):** cert-manager
family, ESO + cert-controller, flux crd-controller (7 SAs — only kustomize/helm
strictly need it; the rest is chart-standard spread), kyverno admission
aggregates, reloader, traefik, vm-operator, longhorn, mariadb/cnpg operators,
volsync, cilium-operator (chart default), openebs-alloy (chart default — trim
someday via values). Namespaced layer: zero SA secrets grants. Default-SA
automount: 6 low-risk deployments (no bindings → tokens powerless); tighten
when convenient. Two dangling runner RoleBindings (roles deleted, bindings
orphan) — harmless, runners parked.

**rbac-audit CronJob was DEAD since creation — now fixed and green:** flux-system
PSA enforce=restricted rejected the pod (no securityContext) — it never ran once;
bitnami also deleted the pinned image tag (404). Now: alpine/k8s image,
restricted-compliant context, allowlist-based cluster-wide secrets-list check
(jq), impersonation probes via raw API (kubectl --as is broken in the alpine/k8s
image — any impersonated call falls back to localhost:8080; documented).
First-ever successful run: runner SAs denied, grafana denied, zero unexpected
cluster-wide secrets-list SAs, cluster-admin held only by system:masters + flux
reconciler.

## Same-day: identity cutover — NAS LDAP passwords migrated into in-cluster OpenLDAP (plan 01 phase 2)

**What worked:** the 2026-11-29 migration job moved entries WITHOUT passwords
(bind: autheliauser, which Synology ACLs bar from userPassword). Passwords
extracted via `slapcat` on the NAS (LDAP exposes NO hashes for ANY DN — even
admin; authAuthority=;basic;) -> tar to workstation -> in-cluster one-off
osixia slapcat against the copied data dir (trips fixed en route: syncprov
overlay missing, CRC32 checksums, back_bdb module load, olcAccess strip) ->
id2entry.bdb parse via db5.3_dump when slapcat hit data incompatibilities.
**24 entries = 20 users {CRYPT} $6$ (SHA-512 crypt — NOT SSHA as plan 01
assumed; Debian libxcrypt verifies it, bind-tested) + 2 samba machine accounts
+ autheliauser/readonly service DNs.** CORRECTION (same day): the first import
landed only 6 entries and misreported lola-poo/mike/replicator as passwordless
— a blob-attribution bug misassigned hashes. The corrected backward-boundary
attribution recovered 23 pairs (incl. the NAS root DN); full re-import: 20/20
cluster users + autheliauser/readonly re-applied (22 entries carry migrated
hashes; autheliauser bind regression-tested after re-apply). replicator's hash
was also recovered.

**Cutover consumers:** authelia backend -> ldaps://openldap.utilities:636
(skip_verify for the internal-ca cert — internal-root-ca == smtp-relay-ca,
fingerprint-verified); vaultwarden-ldap sync -> in-cluster ldaps with
SSL_CERT_FILE trust (its `ssl_allow_invalid_certs` is an unknown serde field —
rejected) + the service port (:8080) + post-rotation admin token. Sync verified
green (bind, group iteration, 0 invites needed). Jellyfin's direct NAS bind is
UI-configured — operator flips it, then NAS LDAP service goes off.

**Verification:** autheliauser binds with the exact sops-held password against
the in-cluster server (CRYPT verify works); wrong-password = 49; 19 entries
carry migrated hashes. **ACCEPTANCE PASSED 2026-12-01: real user login through
Authelia with the pre-migration NAS password — the cutover is transparent.
SECOND ACCEPTANCE: user mike logged in at 22:46 UTC (the account that nearly
got mis-migrated) — two independent users accepted by the migrated hashes;
Outline OIDC client flow also verified on the new directory.
Plan 01 phase 2 (password migration + authelia cutover) COMPLETE. Remaining:
Jellyfin LDAP plugin -> in-cluster host (UI), then disable the Synology LDAP
service; password-reset flow is live (SMTP relay) for any stragglers.

**Tooling lessons:** sops -d on a k8s secret YAML emits the whole YAML (twice
embedded it as a value by mistake — extract the embedded TOML first); alpine/k8s
kubectl --as is broken; sops 3.13 flag-form only on the brew build; subPath
secret mounts + fresh pods can still race kubelet cache — delete pods after
secret flips.

## Same-day: LDAP DR replicas on the DNS Pis (plan 01/09 hardening)

dns01 + dns02 now run slapd as **syncrepl consumers of the in-cluster
directory** (cluster -> Pi, one-way) over LDAPS via the new LAN-routable
LoadBalancer (192.168.5.143:636, Cilium BGP pool; cert gained the LB IP SAN).
Consumer binds cn=replicator (osixia's replication-readonly account; its
in-cluster password rotated to the ansible-vault value). Final state: 22/22
entries incl. userPassword hashes on BOTH Pis (verified with the local admin
bind — anonymous reads are ACL-blocked by design). Both Pis dist-upgraded
clean (0 upgradable).

**DR runbook (plan 09):** after total cluster loss, either Pi serves the
complete directory (`ldaps://<dns-pi>:636`, bind autheliauser/replicator creds
from the ansible vault) — rebuilt-cluster users keep their passwords. To
re-seed the rebuilt cluster: slapcat on the Pi (root) -> import, or flip the
syncrepl direction temporarily.

**Ansible notes:** group vars need the dir+main.yaml form (top-level
<group>.yaml didn't load); cn=config ONLINE writes fail with 53 on this Debian
slapd build even for full-manage peercred -> offline slapd.d editing (no
checksums on Debian); kubectl --as impersonation broken in alpine/k8s;
vault-pass: ansible/.vault-pass (0600, gitignored) — ESCROW in Bitwarden.
Cluster-side changes committed: svc-lb.yaml, cert IP SAN, replicator password
rotation (ldappasswd, value in ansible vault only).

## Same-day: authelia ESO block attempt — valuesFrom FAILED, reverted, OIDC restored

The 16-client OIDC block was moved to BWS (authelia-oidc-clients, JSON array
with all ${} substitutions resolved) and consumed via helm valuesFrom +
targetPath — **and it broke OIDC twice**:

1. valuesFrom + targetPath with a JSON-array value: the strvals parser
   mis-handled it (escaped-quote fragments) — the rendered config had clients: []
2. valuesFrom without targetPath, secret content wrapped as
   configMap.identity_providers.oidc.clients (flux deep-merges the parsed
   document at root): the helm upgrade "succeeded" but rendered clients EMPTY
   again — authelia crashed ("clients must have one or more configured"),
   upgrade timed out, rolled back to v138

**Impact window:** OIDC SSO broken during the two failed attempts (~25 min);
first-factor auth unaffected. **Reverted to the inline clients block
(61985b6c + dedup fix); v140 green; outline OIDC restored.** Two real logins
(user + mike) accepted on the in-cluster directory during the same window.

**ROOT CAUSE FOUND AND FIXED (same day, retry GREEN):** flux precedence —
`spec.values` overrides `valuesFrom`. The helm-release carried the placeholder
`clients: []` in spec.values, which clobbered the valuesFrom-merged list on
every upgrade (both failures were this, at different stages). Fix: remove the
placeholder from spec.values entirely; valuesFrom WITHOUT targetPath, secret
content = a full values fragment nested as
configMap.identity_providers.oidc.clients (flux deep-merges at root).
Retry is GREEN: rendered config carries all 16 clients + argon2id hashes,
authelia pods stable, ES SecretSynced. Note: the rendered config contains
authelia's own go-template jwks syntax ({{ secret ... }}) — expected, do not
yaml-parse it for validation; grep client_id counts instead.

**State: RESOLVED same night.** The valuesFrom design WORKS — the failures
were a stack of compounding issues, not the design:
1. REAL bug: the placeholder `clients: []` in spec.values CLOBBERS the
   valuesFrom merge (flux precedence: spec.values > valuesFrom). Removed —
   spec.values must not set a path that valuesFrom owns.
2. The authelia ks was WEDGED on a stale artifact for ~40 min (in-flight
   reconcile + repeated broken helm attempts), which masked the fix and
   kept pruning the ES/secret. ks timeout bumped 3m -> 10m (ES sync + helm
   upgrade + rollout exceed 3m). Final unstick: suspend ks, apply the ES
   manually, force helm reconcile, resume ks.
3. Non-issues confirmed: valuesFrom WITHOUT targetPath + a full-nesting
   values fragment (configMap.identity_providers.oidc.clients) deep-merges
   correctly; the authelia chart's go-template jwks syntax breaks naive
   yaml parsing of the rendered config — grep client_id counts instead.
GREEN: valuesFrom merge renders all 16 clients + argon2id hashes from BWS;
authelia 4/4 Running; ES SecretSynced; ks applied 7c05bbca Ready. Rotation:
edit the BWS JSON, reconcile authelia. authelia's 14 file-keyed sops secrets
stay sops (tier-0 file config) regardless.

## Same-day: kopia sweep — audit complete, enrollment mechanism documented

Accurate audit (43 sources): **19 fresh daily · 2 empty · 22 stale >7d.**
Enrollment is OPT-IN per PVC: Kyverno policy `snapshot-cronjob-controller`
generates a nightly `<pvc>-snap` CronJob for PVCs labeled
`app.kubernetes.io/{name,instance}` + annotated
`snapshot.home.arpa/enabled: "true"`. The generated job already co-locates via
podAffinity on the app label (Multi-Attach guard). Stale sources are mostly
opt-outs/decommissioned apps — NOT a systemic fault. Real work items:
1. RE-ENROLL running apps missing labels/annotation: esphome (PVC has NO
   labels), and verify jellyfin's migrated PVC (config-jellyfin-migrated is
   annotated; its kopia source may be fresh — the stale 84d source is the old
   statefulset path).
2. INVESTIGATE jobs running-but-empty/stale: sonarr (empty series), kicad-
   projects (1 empty snap), hajimari/nzbget (32d stale with live cronjobs —
   check job pod status vs podAffinity).
3. PURGE dead sources: linkwarden (app removed today), calibre x3, ersatztv,
   node-red (700d), babybuddy (1380d), fmd2-test, radarr (1017d, superseded by
   radarr-4k?) — owner verdicts needed.
4. Escrow: ansible vault password stored as BWS secret `ansible-vault-pass`.
Anonymous LDAP reads on the in-cluster directory FIXED (the mdb olcAccess set
didn't grant anon read — Jellyfin's anonymous search now works: 16 plexaccess
members returned; userPassword still hidden). Root cause of the earlier 53
"no global superior knowledge" failures everywhere: my modify LDIF DNs were
missing the `,cn=config` suffix — not a Debian quirk.

## Post-soak verification (due ~2026-12-01)

- [ ] cloudflare-ddns next hourly run: HTTP 200 from Cloudflare API
- [ ] one real Pushover delivery (alertmanager `*_file` path)
- [ ] SSO logins: pgadmin, immich, grafana, outline, mealie, librechat, open-webui,
      litellm (plaintexts unchanged + authelia hashes unchanged, so expect pass)
- [ ] `externalsecret_status_condition` flowing in VM; ExternalSecretNotReady
      alert visible (test by force-sync-failing one ES if desired)
- [ ] vars-file Flux reconciliation clean (cluster-secrets Secret loses the
      removed keys; no consumer errors)

## Same-day: backup restore drill (plan 06) — PASS with one systemic finding

**CNPG (barman->minio): PASS.** Recovered llmsafespacespg from its 8h-old backup
into a transient 1-instance drill cluster: bootstrap recovery job pulled base
backup + WAL, cluster reached healthy state, DB list identical, largest table
5.43M rows consistent (drill 20 rows behind live = app writes after the backup
point — exactly correct), static tables exact. Drill cluster + PVC destroyed.
**Gap found and fixed:** tradingpg had barmanObjectStore promised in its header
but never added, and no schedule — now backed up (schedule offset 14:30 UTC).
ragpg is a documented exception (rebuildable embeddings cache).

**Kopia: restore verified; coverage model corrected (NOT "coverage rotted").**
Snapshot restore works (jellyfin config: 32 files, checksums intact). Architecture
understood on inspection: enrollment is OPT-IN per PVC via Kyverno generate policy
`snapshot-cronjob-controller` — it creates a `<ns>-<pvc>-snap` CronJob (nightly
12:00 UTC + random delay, fsfreeze -> kopia snap create -> repo on NFS NAS).
24 CronJobs exist and 19 sources were fresh yesterday; successful runs are
invisible by design (successfulJobsHistoryLimit=0). "Stale" sources are therefore
mostly INTENTIONAL non-backup volumes (media blobs, models, caches, test volumes,
decommissioned apps) — not a defect. Real anomalies for the follow-up pass:
(a) SILENT EMPTY SNAPSHOTS (root-caused 2026-11-30 evening): sonarr has 18
identical 0-B snapshots through yesterday — the snapshot job pod mounts the
PVC from a random node; openebs-hostpath RWO cross-node mounts serve an EMPTY
directory instead of failing, so the job succeeds while backing up nothing.
Sonarr's last real content snapshot is 2025-12-31 (the last time the job landed
on sonarr's node). Likely affects any enrolled app whose job lands off-node
(overseerr-volume, fmd2-test, radarr have the same old-or-empty signature).
FIX (follow-up): rework the Kyverno generate policy to trigger on Pod and pin
the generated CronJob's nodeName to the app pod's node (or add an explicit
node-affinity from a policy context APICall) — until then, verify each
enrolled source's latest snapshot has files>0, not just a recent date.
(b) hajimari/nzbget (~1mo stale) — same class, verify size>0;
(c) running apps with NO CronJob at all — jellyfin both paths (11mo), esphome
(11mo), forgejo (10mo), babybuddy (3.5y), seaweedfs-meta (2mo), kicad/node-red/
tabbyapi/hortusfox/games-on-whales (months): either intentionally excluded or the
policy trigger never matched them — per-app verdict needed (enroll or document);
(d) dead sources to purge from the repo catalog (linkwarden, calibre, ersatztv,
node-red-if-dead).
HEALTH CHECK COMMAND for any source:
  kubectl exec -n storage deploy/kopia -- kopia snapshot list <path> | tail -2
  # latest entry must show files:0 => BROKEN (empty mount)
(b) running apps with NO CronJob at all — jellyfin both paths (11mo), esphome
(11mo), forgejo (10mo), babybuddy (3.5y), seaweedfs-meta (2mo), kicad/node-red/
tabbyapi/hortusfox/games-on-whales (months): either intentionally excluded or the
policy trigger never matched them — per-app verdict needed (enroll or document);
(c) dead sources to purge from the repo catalog (linkwarden, calibre, ersatztv,
node-red-if-dead).

**Operator note:** relay SES credential still pending (email alert delivery
test-verified to the relay; real delivery starts with set-relay-upstream.sh).

## 2026-12-02: litellm key rotation tooling (plan: rotation DB gap)

The LiteLLM OSS UI cannot rotate virtual keys, and manual rotation burned a
day on 2026-12-01 (hash-instead-of-key incident). Built
`scripts/rotate-litellm-key.sh` (list/show/rotate/delete/test) + catalog wiring.

- **list/show** — read-only inventory from `LiteLLM_VerificationToken`
  (row_to_json via the CNPG primary pod, `role=primary` label); named keys =
  rows with a `key_alias`; `--expired` filter. Found ~200 keys, ~40 named,
  and exposed that ALL github CI keys + several service keys expired
  2026-11-27 (gh-talos-ops-prod, k8sGPT, paperless, mealie, Home Assistant,
  changedetection.io, serena-vscode, roocode…) — needs a sweep + re-issue.
- **rotate** — metadata-copying dual-key flow via the proxy API: temp alias
  `<alias>-rotating` (litellm enforces unique key_alias — discovered live),
  `/key/generate` with `duration` as string, deliver to `print` / sops file
  (re-encrypt in place, Flux applies, Reloader restarts) / live k8s secret
  (non-Flux consumers, e.g. llmsafespaces), optional free auth-check
  (`/v1/models`) + 1-token completion, then `/key/delete` of the old stored
  hash + `/key/update` rename-back. Old key stays valid until cutover unless
  `--delete-old`.
- **delete** — retires by name/alias/hash-prefix; finishes pending
  rotations (renames `<alias>-rotating` back).
- **test** — auth-checks a key at its storage location (sops or k8s secret)
  without printing it; verified mamahuhu / librechat / open-webui keys live.
- Catalog: `litellm-key-{mamahuhu,librechat,open-webui}` (handler `litellm`,
  sops deliver targets, dual-key default — no auto delete-old since the sops
  file needs commit+push before the consumer switches). rotate-secret.sh
  audit extended: litellm deliver files must exist; authelia client audit
  re-pointed at the live `authelia-oidc-clients` secret (inline helm-release
  grep went stale at the BWS valuesFrom cutover — was silently reporting
  every oidc entry as drift).
- Runbook: tooling section added; gotchas extended (alias uniqueness,
  duration-as-string, hash accepted by /key/delete and /key/update).
- Validation: end-to-end scratch-key rotation both paths (immediate
  delete-old + deferred finisher), rename-back verified in DB, scratch keys
  cleaned up, `--audit` green.

## 2026-12-02 (evening): usage-metric persistence for litellm rotations

Operator requirement: rotation must keep usage/cost history **tied to the
key** — a replacement key must inherit the full record, not split analytics
across old/new token hashes. Verified where the data lives, then built it:

- **`LiteLLM_SpendLogs`** (per-request, keyed by token hash) is what the
  spend views/UI read (`MonthlyGlobalSpendPerKey`, `Last30dKeysBySpend` …);
  **`LiteLLM_DeletedVerificationToken`** is a full tombstone `/key/delete`
  writes automatically (row + spend + metadata + `deleted_at/by` — confirmed
  live: scratch deletions landed there); the key-row `spend` counter is an
  **async aggregate that lags the logs** (observed: request logged minutes
  before the counter moved).
- **rotations now re-attribute history**: at completion the tool UPDATEs
  all SpendLogs rows from the old hash to the new one (analytics then show
  the complete history under the key), syncs the live counter from the logs
  sum (source of truth, immune to counter lag), and relies on the tombstone
  + `rotated_from`/`rotated_at` metadata for permanent lineage.
- **`sync <key>` subcommand**: litellm flushes SpendLogs with a delay, so
  requests made just before retirement can land under the old hash after
  the sweep. `sync` walks the rotation chain (current key → tombstones via
  `metadata.rotated_from`, up to 5 hops) and re-sweeps idempotently; also
  fixes the counter. Run it a few minutes after finishing a busy rotation.
- Dropped the earlier old-row counter carry design (superseded — it read
  the laggy counter; logs sum is strictly better).
- **in-place rotation rejected** (asked): no API to change a key's secret
  (hash-only storage), DB path needs redis flush + litellm restart (blips
  ALL consumers), destroys the old hash (no rollback if delivery fails) —
  and rotation is a consumer-delivery problem anyway: the consumer must
  hold a working key for the whole sops→Flux→Reloader cutover window, which
  dual-key provides and in-place cannot.
- Validated end-to-end with real completions (glm-5.3-flash, 2.45e-06
  spend): late-flushed straggler caught by `sync`, counter matched logs sum,
  tombstone lineage confirmed, scratch keys + test log rows cleaned up.

## 2026-12-02 (late): validation to 100% + first production rotation

Closed every untested path with live tests; two latent bugs found and fixed
(both in paths that had never executed):

- **`--deliver sops:` bug** (caught by the real rotation): the spec string
  was passed whole to deliver_sops (invalid `${var#sops:%%:*}` expansion) —
  same bug class as the earlier `test sops:` one. Fixed. Also scoped sops
  delivery to `stringData` parents only (a `data:`/base64 parent would
  silently store the raw value — unsupported, errors clearly now).
- **`delete <hash-prefix>` bug**: cmd_delete short-circuited with its own
  name/alias lookup before the prefix resolver could run. Refactored to a
  shared `lookup_key` (name/alias/prefix + ambiguity handling).
- Validated: k8s delivery round-trip (hyphenated field, temp ns),
  `--full-test` completion path, multi-hop `sync` chain (2 chained
  rotations), hash-prefix delete, bulk reattribution (2000 synthetic log
  rows moved atomically, 0 strays).
- **Production rotation of `litellm-key-mamahuhu`** via the catalog:
  generate → sops delivery (one-field ciphertext diff) → commit 5755d015a
  → Flux reconcile (gitrepo `home-kubernetes` — note force-flux-sync.sh
  assumes a `flux-system` repo name and fails here) → in-cluster secret
  fp-matched → rollout restart (mamahuhu has NO Reloader annotation —
  manual restart required, worth adding) → pod healthy on new key →
  finisher retired the old key, **re-attributed 79 real SpendLogs rows**,
  counter synced to logs total 0.40613 (exact pre-rotation continuity),
  alias/never-expiry/rotated_from lineage intact → `sync` clean.
  Dual-key window worked exactly as designed: the two failed delivery
  attempts before the bugfixs orphaned only `-rotating` keys (deleted,
  tombstoned) with zero consumer impact.

## 2026-12-02 (final): rotation-loop friction fixes

- **force-flux-sync.sh rewritten** (was broken twice over): targeted a
  nonexistent `flux-system` GitRepository (actual: `home-kubernetes`,
  now auto-discovered by origin-URL match with fallback) and compared
  `main@sha1:…` revisions against raw HEAD (never equal). Also the
  kustomization annotate loop dropped namespaces (`-o name` without ns).
  Now: URL discovery, sha-substring match, 120s sync wait, namespaced
  reconcile, not-ready health snapshot. Verified live end-to-end.
- **Reloader catch-up**: kyverno reloader-auto-annotate mutates at
  admission, but workloads not re-admitted since the policy landed lack
  the annotation — mamahuhu and openwebui (both litellm-key consumers)
  were in that set (librechat was not). Touched both with a
  metadata-only patch → Kyverno mutated `reloader.stakater.com/auto:
  "true"` into the pod templates → rollout. Future sops/BWS secret
  rotations now restart these consumers automatically — the litellm
  rotation loop is fully hands-off for all three catalog keys.
  (immich/paperless/… are in the same pre-policy boat; they self-heal on
  their next natural apply — no action taken.)

## 2026-12-02 (night): plan 11 EXECUTED — automated litellm key rotation

Operator approved the build ("get to 100%" earlier, "ok proceed" now).
Two phases, both live, with one major mid-implementation pivot:

**Phase 1 — keys off the sops/git path.** BWS seeds + ExternalSecrets
for mamahuhu (whole-secret swap; sops file deleted), librechat/openwebui
(single-purpose `*-litellm` secrets, field unset from sops, envFrom
extended). Rotation delivery became `--deliver bws:` + `test bws:`
(workstation CLI). Acceptance: full live rotation through
BWS→ESO→Reloader with exact spend continuity.

**The pivot — initially misdiagnosed as "PushSecret is CREATE-ONLY for
BWS".** Phase 2 needed in-cluster BWS writes; the PushSecret kept
creating duplicates instead of updating, so the loop was pivoted off
BWS. CORRECTION (same night, after source review + a controlled test):
the provider's push updates in place — code: list secrets → match
(key, **note**, project) → UpdateSecret; my CLI-created originals had
catalog-pointer notes while pushes were note-less → no match condition
satisfied → fall-through CreateSecret. With matching notes an update
landed in place, verified. The matching is stateless (list+compare each
push) — restart-safe. Lesson: note discipline between CLI-created BWS
secrets and PushSecret pushes; duplicates are the tell of a mismatch.
The BWS REST auth dead-end stands. BWS REST machine-auth also
dead-ended (token exchange `invalid_client` across scope/header/split
variants; the CLI's exact request couldn't be captured — http scheme
refused, echo-server didn't log bodies, binary strings revealed the
required device headers but not enough). Decision: BWS leaves the
rotation loop; the handoff Secret (`flux-system/litellm-rotator-handoff`,
live object, never in git) IS the source of truth, read by
ExternalSecrets through a local kubernetes SecretStore (SA-scoped RBAC:
get on exactly that secret).

**Phase 2 — the rotator CronJob** (flux-system, alpine/k8s,
rbac-audit pattern): generate (metadata copy, temp alias, lineage) →
handoff write (values via file, never argv) → ES triggeredAt →
**cutover gate** (target fp match + consumer pod restarted after sync) →
retire + SpendLogs re-attribution + counter sync → state CM (30d
interval). Stale pendings: promote-or-drop on the next run. VMRules:
job-failed + overdue. Bugs found live and fixed: ES v1 remoteRef has no
`name` field (kubernetes provider uses `key`); SecretStore SA must be
store-namespace + `remoteNamespace: flux-system` (validation =
SelfSubjectRulesReview there); `state_get` jsonpath breaks on dotted
data keys (jq now) — this one silently defeated the interval gate and
caused a double rotation before the fix; flux strict substitution
choked on shell `${VAR}` (opt-out label); finish_pending SQL bug.

**Incident during testing:** an ID-probe test value left in the handoff
synced to mamahuhu's consumer secret (key lost from all live sources).
Recovery = rotation through the new path (~2 min, 79 rows re-attributed
— the recovery validated the k8s-delivery flow).

**Acceptance (21:08 UTC):** one job run rotated ALL THREE keys
automatically: mamahuhu (79 rows), librechat (9), open-webui (300 +
counter 17.367) — full cutover verification, consumers rolled by
Reloader, state recorded, job Complete. Second run post-fix: all keys
skipped (interval gate). Third manual validation: `test k8s:` green on
all three.

Catalog: litellm entries now deliver `k8s:flux-system/litellm-rotator-handoff:<alias>`;
audit checks k8s targets in-cluster + bws via CLI. Runbook S1 rewritten
(no git in the loop; the rotator runs itself). force-flux-sync.sh +
Reloader catch-up (mamahuhu/openwebui) + plan 11 status all updated.

## 2026-12-02 (late night): BWS-loop revert + two production incidents

Operator chose the full revert to the BWS-in-loop architecture after the
corrected PushSecret findings (note-matching works; stateless matching).
Reverted: ExternalSecrets back on the bws ClusterSecretStore, PushSecret
restored with git-declared notes (data[].metadata — the note DISCIPLINE
that prevents duplicate-forking), BWS trio re-seeded with current values.
Audit gained a BWS duplicate guardrail (duplicates = note drift).

**Timing fixes** (chain latency was the bottleneck): PushSecret
refreshInterval 10m → 1m; the rotator re-triggers the ES pull every ~30s
inside its wait loop; windows 15m → 20m. Acceptance run 1 of the BWS
chain: open-webui full cycle OK; mamahuhu/librechat failed their gates.

**Incident 1 — openwebui broken (user-reported: no successful
connections).** Root cause: openwebui reads its litellm connection key
from its OWN config DB (config table, openai.api_keys, thekao entry) —
NOT the env. Rotations retired keys the app still presented. The env
chain was healthy the whole time (pod env fp correct). Fixed live (DB
entry + restart), and the rotator gained a post-cutover hook: update
openai.api_keys + restart openwebui BEFORE retiring the old key.

**Incident 2 — the hook's first run silently failed** (jq --rawfile ran
before the value file existed), the flow continued, retired the old key,
and left the app latently broken again. Fixed live again; hook hardened:
value staged first, jq/JSON guarded, DB READ-BACK verification, any
failure aborts the key before retirement.

**Cutover gate redesign**: the startTime≥t_sync proxy raced Reloader's
restart (detection could land after the restart → unpassable gate —
mamahuhu failed twice while Reloader logs showed it firing). The gate
now reads the key env var's fingerprint from the RUNNING pod (exec,
hash-only) — the actual cutover, race-proof.

**Cutover-gate race also explained job 2's mamahuhu failure**: reloader
events + pod start prove the restart happened; the gate just couldn't
see it.

**Final state (23:2x)**: full validation run — mamahuhu/librechat
pendings promoted (self-heal ✓ + interval-gate skip ✓), open-webui
rotated through the complete chain: generate → handoff → PushSecret →
BWS → ES → Reloader → env-gate ✓ → app-DB hook + read-back ✓ → retire +
300 rows + counter 17.37 ✓. App verified healthy (0 token_not_found,
models flowing). Also rotated on request: github/lenaxia/LLMSafeSpace
(65,304 rows!) and gh-talos-ops-prod (7,017 rows) — new keys delivered
to /tmp files (0600), never displayed.

## 2026-12-02 (final): the same treatment for other special-handling consumers

Operator: "do the same treatment for other projects that use llms but
need special handling like openwebui". Full consumer survey:

- **env-based (already automated)**: mamahuhu (secretKeyRef), librechat
  (envFrom + sentinel rewrite at boot — the platform endpoint is
  restart-safe; user-added custom endpoints in Mongo are user-managed).
- **openwebui**: handled earlier tonight (config-DB hook + read-back).
- **Home Assistant** — the NEW case: its litellm keys (Home Assistant,
  hass-openai-tts) live in `/config/.storage/core.config_entries`
  (UI-configured, JSON on the PVC) — no k8s Secret in the path at all.
  Implemented **appfile mode** in both the tool
  (`--deliver appfile:ns/pod/container/file`) and the rotator (AFLEET):
  fingerprint-match the old key's hash against every sk- value in the
  file, replace via stdin-fed sed (values never in exec argv), restart
  the workload (RBAC: sts patch), verify the new fp is in the file, then
  retire + re-attribute. The handoff Secret keeps a BWS DR copy via the
  note-disciplined PushSecret. Validated live: full rotation + HA
  restart + 1.32 spend carried. `ha-assistant` alias doesn't exist
  (stale runbook row); hass-openai-tts dormant since April — excluded
  from the monthly fleet (pointless HA restarts).
- **llmsafespaces-org**: provider credentials are stored ENCRYPTED in
  llmsafespacespg (ciphertext + KEK/key_version, master-secret-wrapped)
  — SQL-updatable is impossible. Rotation must go through the app's
  admin API (internal-token auth) — recorded as a follow-up; classified
  manual until then.
- **sillytavern**: undeployed (ks.yaml commented out) — dormant; when it
  returns its PVC secrets.json gets the appfile treatment.
- HA's third sk- key is a direct OpenAI key (external provider) — out of
  scope by definition.

Bugs on the way: jq fromdateiso8601 requires the trailing Z (postgres
timestamps lack it — epoch() normalizes now); container name for the HA
pod is `main` not `home-assistant`; state ConfigMap keys can't contain
spaces (alias sanitized to underscores).
