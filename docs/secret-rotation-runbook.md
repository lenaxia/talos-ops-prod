# Secret rotation runbook

One entry point for everything:

```bash
scripts/rotate-secret.sh --list              # catalog of rotatable secrets
scripts/rotate-secret.sh oidc-grafana        # one command, verified live
scripts/rotate-secret.sh vaultwarden-admin   # generic one-sided rotation
```

The catalog (`scripts/rotation-catalog.yaml`) maps identifiers to
handlers; executable rotation knowledge stays in git. When BWS lands,
vault secret notes carry one-way pointers ("rotate: oidc-grafana") so
the vault is discoverable but never the source of truth.

How to rotate each class of credential. The golden rules:

1. Rotate at the **source of truth** (sops file or operator), never the
   live Secret object — flux/kyverno will overwrite hand edits.
2. Both sides of a shared credential must move together (OIDC = digest
   on the IdP side + plaintext on the client side).
3. After rotation, verify by actually using the credential.

## Authelia OIDC client secrets (one-click)

```bash
scripts/rotate-oidc-secret.sh <client-id>          # e.g. grafana
scripts/rotate-oidc-secret.sh <client-id> --dry-run
```

What it does: generates a fresh 64-char secret + argon2id digest inside
the running authelia container (the operator never sees the value),
updates BOTH `SECRET_<ID>_OAUTH_CLIENT_SECRET` and
`SECRET_<ID>_OAUTH_CLIENT_SECRET_HASHED` in
`kubernetes/flux/vars/secret.sops.yaml`, commits/pushes, and reconciles
`cluster` → authelia → the client app's Kustomization.

Mechanics (for the manual fallback):

- The vars secret applies as `cluster-secrets` in flux-system; child
  Kustomizations with the substitution label re-render their HelmRelease
  values from it (`postBuild.substituteFrom`, see
  `kubernetes/flux/apps.yaml`), then helm upgrades the workload.
- Authelia accepts `$argon2id$` (recommended) and legacy `$pbkdf2-*$`
  digests; mixed algorithms across clients are fine.
- Digests are generated with `authelia crypto hash generate argon2
  --random --random-length 64` (run in any authelia pod).
- Verification: `kubectl get cm -n networking authelia -o yaml |
  grep -c '\$argon2id\$'` should increase by one, then log in to the app.
- Expect a short window between the authelia and client reconciles.
- Restarting pods after secret changes is handled automatically by
  Stakater Reloader for env/envFrom consumers (see below).

## Authelia's own keys

- `SESSION_SECRET` / `identity_providers.oidc.hmac.key` / JWT keys: edit
  `kubernetes/apps/networking/authelia/app/secret.sops.yaml` (sops edit)
  — rotation logs users out; harmless.
- Storage encryption key: use `authelia storage encryption rotate` CLI
  (re-encrypts the database) — plan it, don't hand-edit.
- JWKS (RS256 keypair): regenerate with `authelia crypto pair generate`
  in the pod, then update the secret files.

## App secrets (envFrom consumers)

`sops edit` + push. Pods restart automatically via Reloader
(`reloader.stakater.com/auto` — centrally annotated by the Kyverno
policy `reloader-auto-annotate` since 2026-11-30; opt-out label:
`reloader.home.arpa/disabled: "true"`). For volume-mounted secrets the
kubelet hot-reloads file content — no restart needed.

## Admin passwords (vaultwarden ADMIN_TOKEN, grafana, pgadmin...)

`sops edit` + push; Reloader restarts the app. Update the vault
reference copy at the same time (labeled with its source file) — stale
vault copies hurt most during incidents.

## Operator-generated (CNPG/mariadb/redis)

Trigger rotation through the operator, e.g. CNPG:
`kubectl annotate cluster -n databases <name>
postgresql.cnpg.io/forceNewPassword="true"`. Never edit the generated
Secret directly.

## Kopia

Repo password change requires `kopia repository change-password` in the
kopia pod (format blob backup first — see the kopia-restore runbook),
then update `storage/kopia-server`'s sops secret.

## ESO/BWS-managed (plan 05 Phase 3)

Source of truth is Bitwarden Secrets Manager; External Secrets Operator
(ClusterSecretStore `bws`, 30m refresh) syncs the in-cluster Secret and
Reloader restarts annotated consumers. Git never carries these values.

| BWS key | Consumers | Rotation |
|---|---|---|
| `vaultwarden-admin-token` | vaultwarden (utilities) | one-sided: `scripts/rotate-secret.sh vaultwarden-admin` |
| `pushover-user-key` | cloudflare-ddns (networking) + victoria-metrics alertmanager (monitoring) — shared | manual: rotate in Pushover dashboard, then update BWS |
| `pushover-prod-token` | same pair, same keys | manual: as above |
| `cloudflare-ddns-token` | cloudflare-ddns (networking) | manual: rotate in Cloudflare dashboard (Zone.DNS:Edit on the ddns zones), then update BWS |
| `external-dns-cloudflare-token` | external-dns (networking) | manual: as above, separate token (DNS sync scope) |
| `litellm-openai-api-key` / `litellm-deepseek-api-key` / `litellm-gcloud-api-key` / `litellm-gcloud-cse-id` / `litellm-zai-api-key` / `litellm-slack-webhook-url` / `litellm-firefly-mcp-pat` | litellm (home, via `litellm-providers` ESO secret) | manual: rotate at each provider, then update BWS |
| litellm virtual keys (`mamahuhu`, `llmsafespaces-org`, `LLMSafeSpaces K8s MCP`, `Terraform`, `ha-assistant`, …) | litellm proxy (hash-only in DB) | dedicated runbook: docs/litellm-key-rotation-runbook.md — `scripts/rotate-litellm-key.sh` (dual-key via litellm API; catalog ids `litellm-key-*`) |
| `tailscale-preauth-key` | dnslb (networking) | manual: Tailscale admin console, then update BWS |
| `tinyrsvp-aws-smtp-username` / `tinyrsvp-aws-smtp-password` | tinyrsvp (default) | manual: new SES SMTP credential in AWS console, then update BWS |
| `outline-smtp-username` / `outline-smtp-password` | outline (media) | manual: rotate upstream credential, then update BWS (interim until relay cutover, plan 07) |
| `cert-manager-cloudflare-token` / `cert-manager-cloudflare-safespaces-token` | letsencrypt-production issuer (cert-manager ns) | manual: Cloudflare dashboard (Zone.DNS:Edit per zone), then update BWS |
| `simplefin-token` | firefly-importer (utilities) | manual: SimpleFin bridge refresh, then update BWS |
| `oidc-immich-client-secret` | immich (via per-app oidc ESO secrets) | one-click: `scripts/rotate-secret.sh oidc-immich` |

Rotate a one-sided BWS secret:

```bash
scripts/rotate-secret.sh <identifier>          # catalog: handler=bws
```

Update a BWS value by hand (e.g. after a provider-side rotation):

```bash
export BWS_ACCESS_TOKEN="$(cat ~/.config/bws/bws-talos-ops-prod.token)"
bws secret list --output table                 # find the secret ID (names only)
bws secret edit <SECRET_ID> --key <KEY> --value <VALUE> --output none
```

`--output none` matters: the edit response echoes the new value otherwise.
ESO picks the change up within 30m; force it with
`kubectl annotate externalsecret -n <ns> <name>
force-sync=$(date +%s) --overwrite` if you need it sooner.

## LiteLLM keys

Virtual keys (per-consumer sk- keys issued by litellm) rotate via the
dedicated runbook: docs/litellm-key-rotation-runbook.md — dual-key pattern
through the litellm API (never direct-DB the token column: it stores only the
sha256 hash, and spec.values-style placeholders/redis caches are the traps).
Provider keys behind litellm: see the ESO/BWS section above.

## Age keys

Add-then-remove, one scope at a time — plan 05 §1B. Never rotate all
four at once; re-wrap with `sops updatekeys` per file and verify before
removing the old recipient.
