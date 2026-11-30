# Rotation tool maintenance runbook

Maintaining `scripts/rotate-secret.sh` (dispatcher), its handlers, and
`scripts/rotation-catalog.yaml` (the "database"). For *performing* a
rotation, see docs/secret-rotation-runbook.md.

## Architecture (what to keep true)

```
rotate-secret.sh ──reads──> rotation-catalog.yaml ──dispatches──> handlers
       │                                                            │
       └── --audit (drift check vs live cluster)                    ├── rotate-oidc-secret.sh  (two-sided)
                                                                    └── rotate-random.sh       (one-sided)
```

- **Catalog = the only place identifiers are defined.** BWS secret notes
  and docs refer to identifiers; they never define behavior.
- **Handlers own the procedure.** Adding a new *class* of rotation =
  new handler script + catalog handler key. Adding a new *secret* =
  catalog entry only.
- Catalog entries must always match cluster state — that is what
  `--audit` enforces.

## Adding a new Authelia OIDC client

1. Add the client to the authelia helm-release (`clients:` list) and
   both `SECRET_<ID>_OAUTH_CLIENT_SECRET{,_HASHED}` keys to
   `kubernetes/flux/vars/secret.sops.yaml` (bootstrap the pair once —
   generate with `authelia crypto hash generate argon2 --random` in a
   pod, mirroring what rotate-oidc-secret.sh does).
2. Add the catalog entry:
   `oidc-<client-id>: {handler: oidc, params: {client-id: <client-id>}}`
3. `./scripts/rotate-secret.sh --audit` must pass.

## Adding a one-sided sops secret

```yaml
<identifier>:
  handler: random
  params: {file: kubernetes/apps/<ns>/<app>/app/secret.sops.yaml,
           key: <stringData-key>, ks: cluster-<ns>-<app>, length: 48}
```

Requirements: the file uses `stringData`, the app restarts via Stakater
Reloader (central Kyverno policy) or helm substitution, and the owning
Kustomization name is correct (`kubectl get ks -n flux-system`).

## Writing a new handler

Contract: executable, takes its params as argv, exits non-zero on any
failure, never prints secret values, verifies its own result, and
reconciles with `--with-source` (a handler that applies a stale artifact
is a silent non-rotation — caught twice in testing). Then register it in
the dispatcher's `dispatch()` and document the params schema here.

## Testing changes to the tool

1. `bash -n` every touched script; `./scripts/rotate-secret.sh --audit`.
2. Dry-run each dispatch path (`--dry-run`).
3. Live-test protocol: pick a low-blast-radius real secret, rotate it,
   and verify the *whole* chain — git log shows the commit, the ks
   applied that revision (`--with-source`), and the workload actually
   restarted (Reloader log line or pod startTime). Absence of a
   reloader log line after an envFrom rotation = the rotation never
   went live. (Both handler bugs found in testing were exactly this
   class: SIGPIPE-empty generator; stale-artifact reconcile.)

## BWS (Bitwarden Secrets Manager) integration

- Access token: `~/.config/bws/kore-talos-ops-prod.token` (600; this
  machine account is scoped to the `Talos-ops-prod` project).
- CLI: `curl -s https://bws.bitwarden.com/install | sh` (bws 2.1.0).
- Env: `BWS_ACCESS_TOKEN=$(cat ~/.config/bws/kore-talos-ops-prod.token)`.
- Pointer convention: a BWS secret's `note` field carries
  `rotate: <identifier>` — a one-way pointer into the catalog. Verified
  round-trip (create/get/delete). Never put procedure text in the note;
  the catalog is the source of truth.
- When ESO lands (plan 05 Phase 3): the same token becomes the
  ClusterSecretStore credential (sops-encrypted), one store bound to
  org + this project. Remember the ESO gotchas recorded in plan 05 §4
  (store = per-project; dataFrom.find returns everything — use
  explicit data entries).
- Token lifecycle: revoke + reissue in the web vault if exposed; tokens
  are machine-account scoped and revocable independently of the org.

## Known sharp edges (as of 2026-11-30)

- `rotate-random.sh` generates blind — for human-used admin passwords
  retrieve the new value with `sops -d` after rotating, and update the
  vault reference copy.
- OIDC rotation has a short window between the authelia and client
  reconciles.
- BWS rate limits: each token use is a "session"; the bws state file
  (~/.config/bws/state) mitigates it but also caches revoked tokens —
  delete it to force re-auth.
