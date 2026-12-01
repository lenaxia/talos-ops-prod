# Plan 07 — In-cluster SMTP relay and one credential boundary

**Status 2026-12-01:** COMPLETE (live) — implemented with a different relay than
§"Recommended implementation" below. Recorded deviations:

- Relay is ghcr.io/lenaxia/smtprelay v1.14.0 (decke/smtprelay release binary on
  distroless, built in-repo from `app/docker/Dockerfile`), not Mailpit. Forward-only:
  no message store, no UI, no API — §6's queue-retention and UI-protection concerns
  are void (reset tokens never rest on disk).
- Upstream is AWS SES us-west-2 — one provider; the Gmail app-password path was not
  kept.
- The provider credential is BWS-managed (`relay-ses-smtp-username/password`),
  consumed via ExternalSecret — plan 05 phase 3 layout, not a SOPS file.
- Applications are NOT credential-free: every session requires SMTP AUTH (bcrypt
  allowed_users from BWS `relay-smtp-auth`; apps get the plaintext from BWS
  `relay-smtp-auth-plaintext`). Enforcement is layered: NetworkPolicy (L3 allowlist —
  pod CIDR, node subnet, ops VM), STARTTLS with internal-ca cert on :587
  (transport), bcrypt AUTH (application).
- Single listener `starttls://:587`; no :25, no LoadBalancer.
- Recipient policy widened from family-domain-only to `.*` — alert/notification mail
  must reach external addresses; the NetworkPolicy allowlist is the boundary that
  matters. Senders use `noreply@kao.family`.
- Wired: authelia (`submission://`), outline, vaultwarden (verified end-to-end),
  alertmanager, and tinyrsvp (cut over 2026-12-01; direct-SES path and its BWS
  credentials retired). Authelia's CA trust required two fixes: the chart-0.11.6
  values schema rejects `persistence.smtp-ca` (the block failed the first upgrade
  that tried to apply it — not a long-standing failure; releases v134–v137 around
  it all completed), so the mount is injected via postRender patch instead, and the
  container needed `SSL_CERT_DIR=/smtp-ca:/etc/ssl/certs` (append, not replace) for
  Go to trust the relay's STARTTLS cert.
- Rotation boundary is the BWS `relay-ses-smtp-*` + `relay-smtp-auth*` set — §8's
  single-SOPS-secret shape is superseded.
- Ops note: setting `SSL_CERT_FILE` on an app container REPLACES the system CA store
  (broke Vaultwarden's outbound TLS to Duo); use `SSL_CERT_DIR=/smtp-ca:/etc/ssl/certs`
  to append instead.

**Goal:** keep one set of provider SMTP credentials inside the cluster while allowing every application to send email through one internal relay.

This supports Authelia password reset without giving every application a copy of the provider credential.

## Current problem

Different applications currently receive different SMTP settings:

- Authelia: AWS SMTP references and `networking/authelia[notifier.smtp.password.txt]`
- Outline: `media/outline` plaintext `${SECRET_SMTP_*}` values
- TinyRSVP: `default/tinyrsvp` plaintext `${SECRET_AWS_SMTP_*}` values
- Vaultwarden: `utilities/vaultwarden` SMTP username/password values
- potentially additional provider values in `flux-system/cluster-secrets`

That means:

- multiple secrets to rotate
- multiple plaintext values in public HelmReleases
- no central mail log
- inconsistent sender address/domain
- no rate limiting
- one compromised app can use a valid provider credential
- provider outage or policy change requires many application updates

## Target architecture

```text
Authelia ─┐
Outline ──┤
TinyRSVP ─┼→ smtp-relay.networking.svc.cluster.local:587 → SMTP provider → internet
Vaultwarden ┘
```

Only `smtp-relay` knows:

- provider hostname
- provider port
- provider username
- provider password
- upstream TLS behavior

Applications only know:

```text
SMTP host: smtp-relay.networking.svc.cluster.local
SMTP port: 587
```

They do not receive provider credentials.

## Recommended implementation: Mailpit

Use [Mailpit](https://github.com/axllent/mailpit) as a lightweight SMTP relay and queue.

Features used:

- SMTP listener
- STARTTLS
- upstream SMTP provider authentication
- message queue
- retention and SQLite persistence
- Prometheus metrics
- allowed sender/recipient controls
- rate limiting
- internal web UI/API

Do not use Mailhog for production: it is primarily a test server and does not provide the same queue/forwarding controls.

---

# 1. Create the one provider credential

Store one SOPS Secret:

```text
networking/smtp-relay-upstream
```

Recommended keys:

```text
host
port
username
password
from-address
from-name
```

Rotate the provider password before using it. Pick exactly one upstream provider (SES
or the Gmail app password) and delete the other credential from Git entirely — the
relay holds one provider credential, not a choice of two. Never store it in:

- Authelia HelmRelease values
- Outline HelmRelease values
- TinyRSVP HelmRelease values
- Vaultwarden Secret
- a ConfigMap
- shell command arguments
- a Git commit

Use the blind set-value helper (value from stdin; metadata-only output) against
`kubernetes/apps/networking/smtp-relay/app/secret.sops.yaml`.

Then use a blind comparison script. Do not print the decrypted file.

---

# 2. Relay HelmRelease

Suggested directory:

```text
kubernetes/apps/networking/smtp-relay/
├── ks.yaml
└── app/
    ├── kustomization.yaml
    ├── helm-release.yaml
    └── secret.sops.yaml
```

## Kustomization

Use the existing cluster Kustomization style; no new source is needed. The application Kustomization should deploy:

- HelmRelease
- SOPS Secret
- NetworkPolicy
- optional ServiceMonitor
- optional PDB

## Values outline

Use app-template 5.3.0 or a dedicated Helm chart. Conceptual values:

```yaml
defaultPodOptions:
  automountServiceAccountToken: false
  topologySpreadConstraints:
    - maxSkew: 1
      topologyKey: kubernetes.io/hostname
      whenUnsatisfiable: DoNotSchedule
      labelSelector:
        matchLabels:
          app.kubernetes.io/name: smtp-relay

controllers:
  main:
    replicas: 1
    strategy: Recreate
    containers:
      main:
        image:
          repository: axllent/mailpit
          tag: v1.27.0@sha256:REPLACE_WITH_VERIFIED_DIGEST
          pullPolicy: IfNotPresent
        command:
          - /mailpit
        args:
          - --listen=:587
          - --api-listen=:8025
          - --smtp-auth-allow-insecure
          - --upstream-server=smtp://UPSTREAM_HOST:587
          - --upstream-auth=UPSTREAM_USER:UPSTREAM_PASSWORD
          - --upstream-encryption=ssltls
          - --upstream-from=REPLACE_UPSTREAM_ADDRESS
          - --max-message-size=25M
          - --max-recipients=100
          - --max-messages-per-conn=1000
          - --max-messages-per-hour=100
          - --queue-expiry=24h
          - --disable-version-check
          - --storage=sqlite
          - --storage-file=/data/mailpit.db
        env:
          TZ: ${TIMEZONE}
        envFrom:
          - secretRef:
              name: smtp-relay-upstream
        securityContext:
          runAsNonRoot: true
          runAsUser: 1000
          allowPrivilegeEscalation: false
          capabilities:
            drop: [ALL]
          seccompProfile:
            type: RuntimeDefault
        resources:
          requests:
            cpu: 25m
            memory: 128Mi
          limits:
            cpu: 500m
            memory: 256Mi
        startupProbe:
          tcpSocket:
            port: 587
          failureThreshold: 30
        readinessProbe:
          httpGet:
            path: /api/live
            port: 8025
          periodSeconds: 10
        livenessProbe:
          tcpSocket:
            port: 587
          periodSeconds: 20

persistence:
  data:
    enabled: true
    type: persistentVolumeClaim
    accessMode: ReadWriteOnce
    size: 5Gi
    storageClass: longhorn
    globalMounts:
      - path: /data

service:
  main:
    type: ClusterIP
    ports:
      smtp:
        port: 587
      api:
        port: 8025
        enabled: true
```

Do not expose 587 through a LoadBalancer.

`--smtp-auth-allow-insecure` may be used because the listener is ClusterIP and NetworkPolicy-restricted. Do not expose the relay to a LAN interface.

### Upstream configuration

Rather than putting username/password in command arguments, use environment variables supported by the image:

```yaml
env:
  MP_SMTP_AUTH_ACCEPT_ANY: "true"
  MP_SMTP_AUTH_ALLOW_INSECURE: "true"
  MP_UPSTREAM_SERVER: smtp://...:587
  MP_UPSTREAM_AUTH: user:password
  MP_UPSTREAM_ENCRYPTION: ssltls
  MP_UPSTREAM_FROM: no-reply@thekao.cloud
  MP_MAX_MESSAGES_PER_HOUR: "100"
```

Keep `MP_UPSTREAM_AUTH` only in the SOPS Secret.

---

# 3. Sender policy

Configure all applications to send from:

```text
no-reply@thekao.cloud
```

Use one of:

- `--upstream-from`
- rewrite rule/header filtering
- provider SMTP alias

Do not let applications send from arbitrary internal domains. The provider must authenticate/own the sending domain and have SPF/DKIM/DMARC configured.

Recommended initial restrictions:

- allow only `@thekao.cloud` recipients
- add approved personal/provider email domains after testing
- reject messages with more than 5 recipients
- rate limit per source Pod
- retain messages for 24h
- disable forwarding to external personal addresses unless required

Mailpit can enforce allowed recipient domains using its config. Validate the exact flag names against the chosen pinned release.

---

# 4. NetworkPolicy

Allow only named workloads/namespaces to use the relay.

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: smtp-relay-ingress
  namespace: networking
spec:
  podSelector:
    matchLabels:
      app.kubernetes.io/name: smtp-relay
  policyTypes:
    - Ingress
  ingress:
    - from:
        - namespaceSelector:
            matchLabels:
              kubernetes.io/metadata.name: networking
        - podSelector:
            matchLabels:
              app.kubernetes.io/name: authelia
      ports:
        - protocol: TCP
          port: 587
```

Add equivalent rules for:

- media/Outline
- default/TinyRSVP
- utilities/Vaultwarden

Do not allow all Pods in all namespaces.

Egress:

```yaml
policyTypes:
  - Ingress
  - Egress
egress:
  - to:
      - ipBlock:
          cidr: 0.0.0.0/0
          except:
            - 10.0.0.0/8
            - 172.16.0.0/12
            - 192.168.0.0/16
    ports:
      - protocol: TCP
        port: 587
      - protocol: TCP
        port: 465
  - to:
      - namespaceSelector:
          matchLabels:
            kubernetes.io/metadata.name: kube-system
    ports:
      - protocol: TCP
        port: 53
      - protocol: UDP
        port: 53
```

Adjust allowed provider IPs as needed.

---

# 5. Migrate applications

## Authelia

```yaml
notifier:
  disable_startup_check: false
  smtp:
    address: submission://smtp-relay.networking.svc.cluster.local:587
    identifier: authelia.thekao.cloud
    sender: no-reply@thekao.cloud
    subject: "[TheKaoCloud] {title}"
```

Remove:

```text
networking/authelia[notifier.smtp.password.txt]
```

after the relay works.

## Outline

```text
SMTP_HOST=smtp-relay.networking.svc.cluster.local
SMTP_PORT=587
SMTP_SECURE=true
```

Remove from Git:

```text
SECRET_SMTP_HOST
SECRET_SMTP_PORT
SECRET_SMTP_USERNAME
SECRET_SMTP_PASSWORD
SECRET_SMTP_FROM_ADDR
SECRET_SMTP_FROM_NAME
```

## TinyRSVP

Point it at the relay and remove:

```text
SECRET_AWS_SMTP_*
```

Do not re-enable the old compromised AWS credential.

## Vaultwarden

Replace the individual SMTP entries with:

```text
SMTP_HOST=smtp-relay.networking.svc.cluster.local
SMTP_PORT=587
SMTP_FROM=no-reply@thekao.cloud
```

Vaultwarden does not need SMTP credentials when the relay is network-restricted.

## Future applications

All new mail-capable apps should use:

```text
SMTP_HOST=smtp-relay.networking.svc.cluster.local
SMTP_PORT=587
```

No app Secret should contain a provider password unless there is a documented exception.

---

# 6. Web UI and logging

Mailpit UI can be internal only at `8025`, optionally exposed through `mail.thekao.cloud` behind Authelia. Do not add HTTP basic auth.

Protect the UI because message contents may include tokens. Options:

- restrict by source IP
- use Authelia admin policy
- require second factor
- disable UI entirely if command-line testing is enough

Message retention:

- store queue on persistent Longhorn volume
- expire successful messages after 24h (7d only during a delivery investigation, then
  revert — password-reset tokens rest in the SQLite store)
- do not retain password-reset links indefinitely
- exclude raw message body/content from centralized logs
- redact SMTP authentication failures and recipient addresses in VictoriaLogs

---

# 7. Availability and failure behavior

The relay is intentionally a single queue instance:

- Longhorn 3-replica data
- Recreate strategy
- liveness/startup checks
- message queue survives Pod restart
- no LoadBalancer
- no external SMTP exposure

If the relay is down:

- Authelia users cannot request a new reset link
- existing sessions continue
- password reset via a recovery code should still be supported
- apps do not need to crash; they should queue or show a transient notification error

Do not add an expensive HA pair until measured. One stateful replica with persistent queue and automatic restart is enough for the homelab maintenance budget.

---

# 8. Credential rotation boundary

Rotation now happens in exactly one place:

```text
networking/smtp-relay-upstream
```

After rotation:

1. reconcile `smtp-relay`
2. restart relay
3. send test message
4. confirm delivery and queue drain
5. run authentication sweep

Applications require no credential changes.

---

# 9. Tests

Install a temporary client Pod or use an existing mail-capable image.

### Relay reachable

```bash
kubectl run smtp-relay-test --rm -it --image=alpine:latest --restart=Never -- \
  sh -c 'nc -vz smtp-relay.networking.svc.cluster.local 587'
```

### Deliver through relay

Use `swaks` from a Pod that NetworkPolicy explicitly allows:

```bash
swaks \
  --server smtp-relay.networking.svc.cluster.local \
  --port 587 \
  --tls \
  --from no-reply@thekao.cloud \
  --to test@thekao.cloud \
  --body 'SMTP relay smoke test' \
  --auth none
```

Expected:

- relay accepts unauthenticated internal submission
- relay authenticates to provider using one Secret
- message appears in provider log or test mailbox
- message disappears from queue after successful delivery

### Authelia reset

1. create test user
2. request password reset
3. verify relay logs/UI record
4. follow link
5. change password
6. authenticate with new password
7. verify LDAP password modified and replicated

## Acceptance criteria

- exactly one provider password exists in the cluster
- no application Secret contains a provider password
- all SMTP apps point to the internal relay
- provider credentials live only in `networking/smtp-relay-upstream`
- NetworkPolicy prevents arbitrary cluster workloads from relaying mail
- queue is persistent
- delivery metrics and failure alerts exist
- relay outage does not lock users out of existing Authelia sessions
- old compromised SMTP credentials are deleted after cutover
