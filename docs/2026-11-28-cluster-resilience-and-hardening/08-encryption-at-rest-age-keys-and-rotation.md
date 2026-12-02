# Plan 08 — Encryption at rest, age-key storage, and rotation operations

**Status 2026-12-02:** secretbox etcd Secret encryption ACTIVE and now FULLY
APPLIED: the one-time all-Secrets rewrite was executed the same session the
quorum gate lifted (1037 secrets roundtripped through the API; the only holdout,
mariadb-operator-connection, is continuously rewritten by its operator), followed
by a defrag on all three members (662 MB → 200 MB, 100% in use) purging the old
bytes. Verified by scanning a fresh post-defrag etcd snapshot: 1101 secretbox
envelopes for 1037 live secrets, zero plaintext secret values — the only
"Opaque"/"kubernetes.io/tls" byte hits in the DB are CRD schema strings (13/5
CRDs match). Node-disk LUKS remains the recorded-decision deferral
(wipe-on-decommission) below. The key-rotation runbook exists
(docs/rotation-tool-runbook.md + docs/secret-rotation-runbook.md + the
catalog-driven tooling). The 2026-11-30 note that the gap claim was stale also
holds: secretbox was active before this plan set was written.

**Goal:** make credential/age-key storage and rotation operationally practical while protecting etcd, node disks, and backups.

## Current gap

The local Talos configuration does not currently configure Kubernetes Secret encryption at rest:

```yaml
cluster:
  encryption:
    provider: secretbox
```

or:

```yaml
cluster:
  encryption:
    provider: aescbc
```

Without this, Secrets in etcd are base64-encoded but not encrypted.

---

# 1. Encryption layers

These solve different problems:

| Layer | Protects | Does not protect |
|---|---|---|
| SOPS in Git | repository contents | live cluster access |
| Kubernetes encryption provider | Secrets in etcd | application memory/API logs |
| Talos/LUKS disk encryption | node disks | etcd API exposure |
| Longhorn volume encryption | volume blocks | plaintext app logs |
| ESO/Bitwarden | credentials outside Git | broad RBAC Secret reads |
| tmpfs/emptyDir Memory | temporary disk persistence | Secrets in etcd |

Use all layers where appropriate.

## Kubernetes Secret encryption

Hard prerequisite: the control plane is at three members (Phase 0a) — a
secret-rewrite + defrag pass on a degraded quorum is unacceptable risk.

Enable Talos-managed encryption at rest using a control-plane config patch:

```yaml
cluster:
  encryption:
    provider: secretbox
```

`aescbc` is also acceptable. Prefer the provider supported and maintained by the installed Talos version.

Implementation:

1. create a Talos patch;
2. generate/store the encryption key using Talos, not manually in plaintext;
3. apply config to one control-plane node;
4. verify API server and etcd health;
5. roll remaining control-plane nodes;
6. rewrite every existing Secret so it is re-stored encrypted — Kubernetes does not
   migrate existing objects; the API server encrypts on write:
   `kubectl get secrets --all-namespaces -o json | kubectl replace -f -`;
7. etcd defrag on each member to purge the old plaintext bytes from the physical DB;
8. validate backup restore and key recovery.

Do not log decrypted Secret objects. Keep API audit level at `Metadata`; do not log Secret request bodies.

## Node disk encryption

Deferred (recorded decision, T1/T8): a node-disk encryption roll rebuilds every node
to defend against physical disk theft — a low-probability threat for an in-home
cluster — while etcd secretbox plus encrypted backups cover the data-exposure paths.
Adopted instead: wipe-on-decommission (secure-erase any disk leaving the house, and
record it). Revisit only if the physical threat model changes. If adopted, the
targets remain:

- etcd disk
- container storage
- Longhorn disks
- OpenEBS local volumes
- worker state

This protects physical disk theft and incident disk forensics. It does not protect a live API server or running Pod memory.

## Longhorn/CSI encryption

Deferred with node-disk encryption (above): encrypted volumes are meaningful when the
underlying disks are encrypted, and that roll is deferred. What is not deferred:

- encrypted backup buckets;
- object-lock backup retention.

`emptyDir` with `medium: Memory` is appropriate for temporary decrypted files, CI scratch, and SOPS editing, but it does not encrypt etcd or persistent volumes.

---

# 2. Age-key storage model

Use two separate key classes.

## Human operator keys

Purpose:

- edit SOPS files
- re-encrypt scopes
- rotate credentials

Storage:

- Vaultwarden/Bitwarden encrypted attachment or secure note
- one item per scope
- no permanent plaintext file under `/home/ubuntu`
- offline encrypted escrow backup

Example Bitwarden item names:

```text
SOPS Age / Talos
SOPS Age / Databases
SOPS Age / Apps
SOPS Age / CI
```

Retrieve only into memory when editing:

```bash
umask 077
export TMPDIR=/dev/shm

SOPS_AGE_KEY="$(bw get note "$BW_SOPS_DATABASES")" \
  sops edit -- path/to/secret.sops.yaml
```

This does not eliminate all process-memory exposure, but avoids leaving the key in a normal file.

For stronger isolation, use an age agent/YubiKey later. It is not required for day-to-day maintenance.

## Flux runtime keys

Purpose:

- decrypt SOPS files during cluster reconciliation

Storage:

- Kubernetes Secrets in `flux-system`
- one Secret per scope
- encrypted at rest through Kubernetes encryption provider
- protected by RBAC
- separate from human operator keys

Examples:

```text
sops-talos-age-key
sops-database-age-key
sops-apps-age-key
sops-ci-age-key
```

Do not make one global Flux age key.

---

# 3. Rotation design

## Age-key rotation

Use add-then-remove, scoped by path.

```text
add new public key
→ re-encrypt all files in scope
→ deploy new private key to Flux
→ verify sync
→ remove old public key
→ delete old private key
```

Example for the databases scope:

```bash
NEW_PUBLIC="$(age -y /dev/shm/new-databases.key)"

find kubernetes/apps/databases -name '*.sops.yaml' -print0 |
  xargs -0 sops --rotate --in-place \
    --add-age "$NEW_PUBLIC"
```

After Flux has the new key:

```bash
find kubernetes/apps/databases -name '*.sops.yaml' -print0 |
  xargs -0 sops --rotate --in-place \
    --rm-age "$OLD_PUBLIC"
```

Rules:

- never rotate all scopes in one commit;
- reconcile each scope before removing the old recipient;
- verify every relevant Kustomization is Ready;
- shred temporary private-key files;
- store new key in Bitwarden before deleting the old one.

Recommended scripts (to be created on the operator workstation):

```text
age-rotate-scope
sops-edit-bw
sops-get-metadata
sops-verify-scope
```

`age-rotate-scope databases` should be able to:

1. fetch old key from Bitwarden;
2. generate new scoped key;
3. add new recipient;
4. update the encrypted Flux Secret in memory;
5. commit;
6. reconcile;
7. verify;
8. remove old recipient;
9. shred temporary data.

## Application credential rotation

Do not rotate the age key when only changing one application value.

Use the blind set-value helper with the new value piped from stdin:

```bash
printf '%s' "$NEW_VALUE" |
  sops_set_value.py \
    path/to/secret.sops.yaml \
    'stringData.key-name'
```

Then:

```bash
flux reconcile kustomization <app> -n <ns> --with-source
kubectl rollout restart deployment -n <ns> <app>
log_auth_sweep.py 2m
```

The helper must:

- read the new value from stdin;
- fetch the correct scoped age key from Bitwarden;
- decrypt in memory;
- update only the requested path;
- write encrypted output atomically;
- report length/hash/match only;
- not echo the value.

## ESO/Bitwarden credential rotation

For ESO-managed provider credentials:

```text
change provider/Bitwarden secret
→ ESO syncs Kubernetes Secret
→ restart/reload consumer
```

This is usually the easiest rotation path because no Git commit is required.

Do not use ESO as the only bootstrap mechanism for:

- Talos CA material
- Flux age keys
- Git source credentials
- ESO’s own initial credentials

Keep encrypted offline bootstrap escrow for cluster rebuild.

---

# 4. Recommended cadence

| Item | Cadence |
|---|---|
| Flux runtime age keys | compromise/incident; otherwise 12–24 months |
| operator age keys | same as above |
| Talos encryption keys | controlled key ceremony only |
| OIDC secrets | 1 year |
| provider API keys | provider-supported automatic rotation or incident |
| database passwords | generated/incident-driven |
| backup encryption keys | incident or annual review |
| GitHub App/PAT keys | 30–180 days or incident |

Do not rotate high-value encryption keys merely to satisfy a calendar. A badly performed rotation can lock the operator out and increase outage risk.

---

# 5. Operational safeguards

- store an encrypted offline age-key backup;
- test that every key can decrypt one sample file;
- test Flux reconciliation with each scoped key;
- test Talos encryption-key backup/restore;
- use `/dev/shm` for SOPS editing;
- configure editor/no-backup options;
- shred all temporary decrypted files;
- never allow `sops -d` output into logs or transcripts;
- alert on reads of `flux-system/*-age-key`;
- require MFA for the Vaultwarden account that stores age keys.

## Acceptance criteria

- Kubernetes Secret encryption at rest is enabled and verified
- Talos/node disks are encrypted after the control-plane repair
- age keys are scoped by path
- human and Flux keys are separate
- operator keys live encrypted in Bitwarden/Vaultwarden
- no permanent plaintext age key exists on disk
- one command can rotate one scoped age key safely
- one command can rotate one application credential without printing it
- each key-scope rotation is independently verifiable and reversible
