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

## Post-soak verification (due ~2026-12-01)

- [ ] cloudflare-ddns next hourly run: HTTP 200 from Cloudflare API
- [ ] one real Pushover delivery (alertmanager `*_file` path)
- [ ] SSO logins: pgadmin, immich, grafana, outline, mealie, librechat, open-webui,
      litellm (plaintexts unchanged + authelia hashes unchanged, so expect pass)
- [ ] `externalsecret_status_condition` flowing in VM; ExternalSecretNotReady
      alert visible (test by force-sync-failing one ES if desired)
- [ ] vars-file Flux reconciliation clean (cluster-secrets Secret loses the
      removed keys; no consumer errors)
