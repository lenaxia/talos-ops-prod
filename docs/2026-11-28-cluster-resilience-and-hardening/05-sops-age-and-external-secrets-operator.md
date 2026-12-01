# Plan 05 — Scoped SOPS, age-key separation, and selected ESO use

**Status 2026-12-01:** COMPLETE. Four scoped age keys, 113 files re-wrapped and verified, KS decryption wiring, and workstation tooling: scripts/sops-key (BWS-first retrieval via the machine token — no vault unlock for daily use — with password-vault fallback, /dev/shm TTL cache) + per-scope .envrc direnv files + committed scripts/direnvrc.example for workstation wiring. Escrow: BWS (`sops-age-talos/database/apps/ci`) and the Bitwarden password vault (`sops-age-keys`, break-glass, MFA-gated); all local disk copies wiped. §1A's SOPS_AGE_KEY-env form was superseded by SOPS_AGE_KEY_FILE on /dev/shm with TTL. Phase 4 offline encrypted copy still pending (physical session).
**Status 2026-11-30 (Phase 3):** EXECUTED — 30 BWS keys / 19 ExternalSecrets live for provider-rotated and shared credentials; rotation dispatch in scripts/rotation-catalog.yaml covers every secret; vars file decomposed to the §1D endgame. Cluster-internal/boot-required secrets stay sops per §4 (recorded decision reaffirmed); authelia block deferred to post-cutover. See docs/worklog-20261130-eso-migration-and-rotation-db.md.

**Goal:** reduce the current “one age key = whole cluster” failure mode without replacing everything at once.

## Current state

- one age recipient for all SOPS files
- private age key stored on the operator workstation
- plaintext values currently exist in HelmRelease values and ConfigMap/Secret consumers
- GitOps repository is public
- runner/web RBAC must not permit broad Secret reads (plan 04 governs that boundary)

## Decision

Use a hybrid model.

```text
Phase 1: private repo + split age keys
Phase 2: generated/database credentials
Phase 3: selected provider secrets in Bitwarden Secrets Manager via ESO
Phase 4: encrypted offline bootstrap backup for rebuilding
```

Do not move every credential into a cloud service. Bitwarden Secrets Manager should be used only where it reduces maintenance and does not create a rebuild dependency.

---

# 1. Split age keys by blast radius

Create 3–4 recipients (recorded decision — 12 scopes is more ceremony than one operator
maintains, and per-`ks.yaml` secretRef wiring multiplies failure modes; G1 is satisfied
at four):

```text
talos-age.key      bootstrap, Talos, flux-system, git auth
database-age.key   databases namespace
apps-age.key       application secrets, per-app files
ci-age.key         runner/CI-related secrets
```

Scopes are by blast radius, not namespace count: everything needed to rebuild the
cluster shares one key; the database credentials guarding family data share another.

Update `.sops.yaml` with path-specific rules:

```yaml
creation_rules:
  - path_regex: kubernetes/bootstrap/.*\.sops\.yaml
    encrypted_regex: "^(data|stringData|values)$"
    key_groups:
      - age:
          - age1REPLACE_TALOS_PUBLIC_KEY

  - path_regex: kubernetes/apps/databases/.*\.sops\.yaml
    encrypted_regex: "^(data|stringData|values)$"
    key_groups:
      - age:
          - age1REPLACE_DATABASE_PUBLIC_KEY

  - path_regex: kubernetes/apps/.*\.sops\.yaml
    encrypted_regex: "^(data|stringData|values)$"
    key_groups:
      - age:
          - age1REPLACE_APPS_PUBLIC_KEY
```

Then set each Flux Kustomization:

```yaml
spec:
  decryption:
    provider: sops
    secretRef:
      name: apps-age-key
```

Use separate Secret names:

```text
talos-age-key
database-age-key
apps-age-key
ci-age-key
```

A leak of the applications key does not decrypt Talos/bootstrap material or database
credentials.

## Key ceremony requirements

- generate on a YubiKey/HSM or encrypted offline device
- keep one public key in `.sops.yaml`
- do not store the private key in a repository directory
- create two escrow recipients for disaster recovery
- rotate the master key only through an encrypted key ceremony
- shred old workstation copies after all files are re-encrypted
- test every namespace Kustomization after switching decryption secrets

Do not use the same age key across:

- Talos/bootstrap
- databases
- applications
- CI

---

# 1A. Age-key storage and retrieval

Keep two separate key classes.

## Operator keys

These are used only for interactive editing/re-encryption. Store them as encrypted Bitwarden/Vaultwarden attachments or secure notes. Do not leave them permanently on disk.

Use a Bitwarden CLI wrapper and `SOPS_AGE_KEY` rather than `SOPS_AGE_KEY_FILE`, so the key is fetched into memory for one child process:

```bash
umask 077
export TMPDIR=/dev/shm

SOPS_AGE_KEY="$(bw get note "$BW_SOPS_DATABASES")" \
  sops edit -- kubernetes/apps/databases/app/secret.sops.yaml
```

There is no mainstream official SOPS/Bitwarden provider for age keys. The practical integration is a wrapper around `bw get`.

## Flux runtime keys

Flux needs private keys in Kubernetes Secrets:

```yaml
decryption:
  provider: sops
  secretRef:
    name: sops-databases-age-key
```

Do not store operator keys directly in the cluster. Do not reuse one Flux key for all namespaces.

---

# 1B. Age-key rotation

Rotate one scope at a time using add-then-remove:

```text
generate new scoped key
→ add new public recipient to files in that scope
→ deploy new private key into the Flux Secret
→ reconcile and verify the scope
→ remove old public recipient
→ delete old private key
```

Example:

```bash
find kubernetes/apps/databases -name '*.sops.yaml' -print0 |
  xargs -0 sops --rotate --in-place --add-age "$NEW_PUBLIC"
```

After Flux is healthy:

```bash
find kubernetes/apps/databases -name '*.sops.yaml' -print0 |
  xargs -0 sops --rotate --in-place --rm-age "$OLD_PUBLIC"
```

Keep an offline encrypted escrow copy of all age keys. Rotate only after compromise, operator-device loss, or a planned 12–24 month review.

---

# 1C. Application credential rotation

Changing one credential does not require rotating the age key.

Use the blind set-value helper (value piped from stdin, reports length/hash only) with the new value. The tool must:

1. fetch the scoped age key from Bitwarden;
2. decrypt the YAML in memory;
3. update one exact path;
4. re-encrypt atomically;
5. report only length/hash/match;
6. never echo the value.

For generated database credentials, prefer the operator’s rotation mechanism over putting the value in Git at all.

---

# 1D. Decompose the central variables file

`kubernetes/flux/vars/secret.sops.yaml` is decrypted at the root `apps` Kustomization
and substitutes `${SECRET_*}` variables across the whole tree. As long as it exists in
its current shape, one key still unlocks the estate and the path-scoped split above
delivers nothing (G1 is unreachable without this step).

Decompose it:

1. inventory every `SECRET_*` key and its consuming manifests;
2. non-sensitive values (domains, hosts, ports) move to a plaintext settings config or
   stay as unencrypted vars;
3. each sensitive value moves into the consumer's app-local `secret.sops.yaml` in the
   correct scope, injected via `valuesFrom` instead of `${SECRET_*}` substitution;
4. the OIDC client-secret hashes in the Authelia HelmRelease move to the
   apps/talos-scope secret with `valuesFrom`;
5. when the vars file holds only non-sensitive values, it stops being a blast-radius
   problem.

Migrate app-by-app, one commit per app, keeping the old substitution working until each
consumer is switched over.

---

# 2. Private GitOps repository

Before changing visibility:

1. create a read-only GitHub App or fine-grained token scoped to `talos-ops-prod`
2. create `flux-system/home-kubernetes-git-auth`
3. add:
   ```yaml
   spec:
     secretRef:
       name: home-kubernetes-git-auth
   ```
4. verify source sync
5. verify Kustomization sync
6. test GitHub webhook and manual reconcile
7. then set repository private

Store the Git credential with its own age key or ESO SecretStore so it is not one of the first secrets exposed if the main SOPS key leaks.

---

# 3. Remove plaintext secret paths from public HelmReleases

Inventory with:

```bash
kubectl get helmrelease -A -o json |
  jq -r '.items[] |
    .metadata.namespace as $ns |
    .metadata.name as $n |
    [paths(type=="string") | select(.[-1]|tostring|test("(?i)secret|password|token|key|credential"))] |
    select(length > 0) |
    [$ns,$n,(map(.)|join("/"))] | @tsv'
```

For each item choose:

1. encrypted SOPS Secret + `valuesFrom`
2. operator-generated credential
3. ESO reference
4. remove entirely
5. move to in-cluster relay/config only

Do not put raw SMTP, OpenAI, Grafana DB, Cloudflare, Pushover, OIDC client-secret, or database values into HelmRelease values.

For the SMTP relay, only `SMTP_HOST` and `SMTP_PORT` are application-visible.

---

# 4. External Secrets Operator

Status: parked (recorded decision). The private repository + scoped keys already
deliver G1; ESO adds a provider dependency and a rebuild-ordering constraint
(§"Failure behavior" below). Revisit only when credential rotation frequency makes
Git-commit-based rotation genuinely painful — that is G4 evidence, not anticipation.

Install ESO in its own namespace.

```text
external-secrets/
├── namespace
├── SecretStore or ClusterSecretStore
├── per-app ExternalSecret
└── HelmRelease valuesFrom
```

Use Bitwarden Secrets Manager for:

- OpenAI provider key
- SMTP relay upstream credential
- GitHub PAT/App key
- Cloudflare API token
- Tailscale OAuth secret
- Pushover credentials
- provider API keys
- Fission/Komga application credentials if desired

Do not initially move:

- PostgreSQL generated credentials
- MariaDB generated credentials
- Valkey generated credentials
- internal service-account tokens
- certificate private keys
- Talos bootstrap material

Those either have better cluster-native generation or are required before ESO can start.

## Bitwarden caveat

Your Bitwarden subscription does not automatically mean Bitwarden Secrets Manager is enabled or that it supports your planned secret volume. Verify:

- separate SM organization/project
- service-token scope
- secret count
- API rate limits
- retention/recovery options
- project permissions

If SM is not suitable, use self-hosted Infisical rather than forcing the integration.

## Example ExternalSecret

```yaml
apiVersion: external-secrets.io/v1
kind: SecretStore
metadata:
  name: bitwarden-sm
  namespace: home
spec:
  provider:
    bitwarden:
      auth:
        secretRef:
          credentialsSecretRef:
            name: bitwarden-sm-credentials
---
apiVersion: external-secrets.io/v1
kind: ExternalSecret
metadata:
  name: openai-provider
  namespace: home
spec:
  refreshInterval: 30m
  target:
    name: openai-provider
  data:
    - secretKey: api-key
      remoteRef:
        key: OPENAI_API_KEY
```

Exact schema should be checked against the pinned ESO version.

## Failure behavior

ESO failures should not stop existing apps. Existing Kubernetes Secrets remain until refreshed. If a Pod restarts while the external provider is unavailable and a Secret is missing, it can fail. Mitigate with:

- long sync intervals
- retain policy
- bootstrap local copies for essential startup
- no secret used as a live runtime fetch API
- encrypted offline bootstrap backup

---

# 5. Generated database credentials

CloudNativePG:

```yaml
spec:
  managed:
    roles:
      - name: authelia
        ensurePassword: true
        login: true
  monitoring:
    enablePodMonitor: true
```

or use `superuserSecret`/generated app Secrets and reference the generated Secret in applications.

Do not put generated database passwords in Git.

For MariaDB operator, let it generate credentials and use `valuesFrom` to inject them.

## Kyverno clones

Stop generating application Secrets into arbitrary namespaces. Note: External Secrets
Operator cannot replicate cluster-local Secrets — it pulls from external providers only
— so "ESO reference" is not the mechanism here. The workable patterns, in preference
order:

1. allowlist Kyverno generate: the ClusterPolicy matches a fixed list of namespaces
   (admin-controlled, held in Git), never a label that anyone with namespace
   permissions can set — the label form was the incident's amplifier;
2. keep the app in the database namespace;
3. a minimal secret-replication operator (Reflector/kubernetes-replicator), only if
   pattern 1 proves insufficient.

Pattern 1 is the default: smallest change, and the allowlist is re-reviewed on the
quarterly RBAC audit.

---

# 6. GitHub machine secrets

Preferred order:

1. GitHub App + installation token
2. short-lived OIDC token to the cloud/provider where supported
3. fine-grained PAT
4. ESO-managed static key only when no identity federation exists

Do not put GitHub App private keys in repository Actions Secrets when they are only consumed by an in-cluster controller. Store them in ESO/SOPS in a dedicated GitHub namespace with no runner SA access.

---

# 7. Detection and audit

Alert on:

- `flux-system/*-age-key` reads
- ESO SecretStore/ExternalSecret changes
- HelmRelease plaintext secret-like values
- new Secrets not covered by the credential inventory script (rotation-status tracking
  lives in the inventory, not in labels)
- SOPS file using a public key outside its approved scope
- repository visibility changes
- GitHub App key rotation

Run:

```bash
./scripts/secret-hygiene.sh
```

where the script checks for:

- current plaintext secrets
- non-sops Secret YAML
- non-digest images
- sensitive HelmRelease values
- age-key file paths
- stale `pending-value-rotation` labels

---

# Acceptance criteria

- no single age key can decrypt all SOPS files
- GitOps repository is private and has a scoped source credential
- plaintext SMTP provider credential exists only in the relay Secret
- all provider credentials in HelmRelease values are replaced by Secret references
- database credentials are generated/managed where supported
- ESO is used only for selected credentials with a local bootstrap fallback
- no runner or web workload has broad cluster Secret access
- secret hygiene and history scans are automated
- operator age keys are stored encrypted and fetched into memory, not left on disk
- age-key rotation is scripted one scope at a time
- application credential rotation works without printing secret values or re-encrypting the whole repository
