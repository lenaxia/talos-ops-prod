# Plan 03 — Recovery access, Traefik, Vaultwarden, PiKVM, and Guacamole

**Status 2026-11-30:** Remote-safe subset DONE — chain-critical-admin middleware attached to Vaultwarden, Traefik access-log redaction + forwardedHeaders scoped to Cloudflare/pod-network, Guacamole SSH key restricted by source. Remaining items are at-home (firewall zones, PiKVM, key rotation).

**Correction 2026-11-30 (post-incident):** the initial application of plan 03 deployed `chain-critical-admin` as a *bare* `ipAllowList` and attached it to the *whole* vaultwarden ingress. Public-internet Bitwarden clients were 403-blocked on their server-recognition probes (`GET /api/config`, `POST /identity/accounts/prelogin`) and reported "this is not a recognized bitwarden server" — vaultwarden must be reachable from the public internet. Fixed: `chain-critical-admin` is now the full chain (rate-limit + secure-headers + ip-allow-admin, per spec below), vaultwarden's public routes use `chain-no-auth` (rate-limit + secure-headers, native auth), and only the `/admin` route carries the IP allowlist.

**Goal:** guarantee that a password manager, remote desktop, PiKVM, and reverse-proxy admin functions remain usable when Authelia, Redis, PostgreSQL, or the NAS are unavailable—without creating a second set of passwords.

## Design decision

Do **not** protect critical recovery services with Traefik basic auth.

Current Traefik resources:

```text
networking/authsecret
networking/middlewares-basic-auth
networking/chain-basic-auth
```

and Guacamole `amole` currently uses `chain-basic-auth`.

Remove that pattern completely. Basic auth creates a separate credential to remember, rotate, audit, and keep synchronized.

Use instead:

1. **native application authentication**
2. **OpenLDAP authentication when supported**
3. **IP/network allowlisting**
4. **direct out-of-band access**

There should be no cluster-wide admin password.

---

# A. Traefik

## Current state

Traefik is a DaemonSet on four workers. It has:

- `api.insecure: true`
- direct metrics port
- debug logging
- cookie logging
- backend TLS verification disabled
- forwarded headers trusted for all private networks
- `automountServiceAccountToken: true`
- no PDB
- admin routes currently dependent on Authelia
- a basic-auth middleware intended for Guacamole

## Required changes

### Disable insecure API

```yaml
api:
  insecure: false

ingressRoute:
  dashboard:
    enabled: false

ports:
  traefik:
    expose:
      default: false
```

Do not create a Traefik basic-auth password.

If a dashboard is required, expose it only through a separate internal/admin entrypoint restricted by source network. If IP restriction is insufficient, use the Authelia break-glass instance—again using OpenLDAP, not basic auth.

### Metrics

Make metrics ClusterIP only and scrape with ServiceMonitor. Do not expose `8082` through the LoadBalancer.

### Logs

```yaml
log:
  level: INFO

accessLog:
  fields:
    headers:
      defaultMode: drop
      names:
        Authorization: redact
        Cookie: redact
        Set-Cookie: redact
```

Do not retain request headers or cookies in logs.

### Forwarded headers

Only trust:

- Cilium/Traefik pod network
- Cloudflare only for public entrypoints
- the specific reverse-proxy/VPN network used by admin clients

Do not trust all private networks.

### ServiceAccount

Keep the token mounted. Traefik itself watches Ingress, Middleware, and IngressRoute
CRDs through the Kubernetes API — the `@kubernetescrd` middleware references in this
cluster require it. `automountServiceAccountToken: false` would break ingress discovery
entirely (corrected 2026-11-29; the original recommendation here was wrong).

The correct control is the chart's scoped RBAC:

- verify the chart's default ClusterRole quarterly — it should read ingress/service/
  middleware/TLSOption resource types, not Secrets and not cluster-wide writes;
- do not broaden it with extra rules;
- the same review covers the metrics ServiceAccount if one is used.

### Availability

Use DaemonSet rolling update:

```yaml
updateStrategy:
  type: RollingUpdate
  rollingUpdate:
    maxSurge: 1
    maxUnavailable: 1
```

Set topology constraints/resources as already configured and test draining each worker.

### Critical ingress rule

An application marked as recovery-critical must not use:

```yaml
traefik.ingress.kubernetes.io/router.middlewares: networking-chain-authelia
```

If Authelia is down, forward-auth cannot succeed even when the Authelia policy says bypass. The middleware itself is the dependency.

Use a separate Traefik middleware chain for critical services:

```yaml
apiVersion: traefik.io/v1alpha1
kind: Middleware
metadata:
  name: chain-critical-admin
  namespace: networking
spec:
  chain:
    middlewares:
      - name: middlewares-rate-limit
      - name: middlewares-secure-headers
      - name: middlewares-ip-allow-admin
```

No authentication Secret is added; the application performs authentication.

---

# B. Vaultwarden

## Correct behavior

Vaultwarden should not be placed behind Authelia as its primary login path.

It already has:

- local master-password authentication
- device approval
- TOTP/WebAuthn support through the clients
- a protected `/admin` endpoint

## Required changes

Remove the Authelia middleware from `utilities/vaultwarden`.

Keep:

- TLS
- secure headers
- rate limiting
- public signup disabled
- attachment limits
- session/device timeout settings
- separate admin endpoint
- Argon2 admin token
- no public admin route

Example Ingress annotations — public routes (native auth, no Authelia, no
allowlist; must stay reachable from the public internet):

```yaml
traefik.ingress.kubernetes.io/router.entrypoints: websecure
traefik.ingress.kubernetes.io/router.middlewares: networking-chain-no-auth@kubernetescrd
```

The `/admin` route is an IngressRoute with two source-based routers (see
`networking/traefik/ingresses/vaultwarden-admin.yaml` — it lives in the
networking namespace so middleware refs stay same-ns, reaching the backend
through an ExternalName Service):

- LAN / Tailscale (`ClientIP` match, priority 200) → `chain-critical-admin`
  (rate-limit + secure-headers + IP allowlist) — **no Authelia in the path**,
  so /admin survives an Authelia outage.
- Everyone else (public internet, priority 100) → `chain-authelia` —
  forward-auth gated by the Authelia "Vaultwarden admin auth" access rule
  (two_factor on `^/admin`, ordered before the vault bypass rule).

Do **not** attach `chain-critical-admin` (or any IP allowlist) to the
catch-all route — it locks out public-internet clients (see post-incident
correction above).

## Availability

Current Vaultwarden is one Pod using a Longhorn RWO PVC. This is acceptable if its purpose is always-accessible rather than zero-downtime.

Add:

```yaml
replicas: 1
strategy:
  type: Recreate

readinessProbe:
  httpGet:
    path: /alive
    port: 8080

livenessProbe:
  httpGet:
    path: /alive
    port: 8080

resources:
  requests:
    cpu: 100m
    memory: 128Mi
  limits:
    memory: 512Mi
```

Use the existing Longhorn volume. Do not attempt two replicas on an RWO PVC without a shared storage design.

Backup:

- nightly SQLite/Vaultwarden data backup
- encryption
- offsite copy
- restore test
- admin-token config backup in encrypted offline storage
- retain server keys and `config.toml` separately from data

## OIDC decision

Do not make OIDC mandatory for Vaultwarden clients. It is more reliable to use Vaultwarden's native authentication and Authelia only for administrative access.

---

# C. PiKVM

## Current path

PiKVM exists at `192.168.0.208` and is currently exposed through cluster Traefik/Authelia.

Correct recovery path:

```text
workstation → management VLAN or Tailscale → https://192.168.0.208/
```

PiKVM itself does not need to be an Ingress.

## Required changes

Keep the cluster Ingress only as a convenience path.

The direct path must be tested after:

- stopping Traefik
- stopping Authelia
- stopping Valkey
- stopping PostgreSQL
- powering off the NAS

Do not put a cluster Traefik basic-auth password in front of PiKVM.

Authentication options, in order of preference:

1. PiKVM local admin account, used as physical/admin fallback
2. PiKVM LDAP configured against OpenLDAP
3. no additional reverse-proxy authentication

Avoid an emergency password duplicated across services.

Firewall:

- accept 443 from admin VLAN and Tailscale
- deny all other networks
- rate-limit login attempts
- log authentication failures
- alert on repeated failures

TLS:

- use a long-lived internal CA or Let's Encrypt DNS-01 cert
- test hostname direct access; do not require cluster CoreDNS

## Out-of-band fallback

PiKVM should have:

- its own Ethernet management VLAN
- UPS power
- static IP/DNS entry
- IPMI/Redfish configured
- host serial/USB power controls where supported
- config backup

Do not put PiKVM on a network segment that depends on the cluster for DNS or authentication.

---

# D. Guacamole

There are currently two Guacamole paths:

```text
guac.thekao.cloud → cluster Pod → Authelia
amole.thekao.cloud → 192.168.4.1:8080 → Traefik basic auth
```

They should not be identical or rely on the same authentication credentials.

## Emergency instance

Keep `amole` outside Kubernetes as the recovery path.

Configure its own authentication:

- Guacamole built-in auth for one local admin, or
- Guacamole LDAP using OpenLDAP

Use LDAP for normal users so there is no duplicate password set.

Remove:

```text
networking/middlewares-basic-auth
networking/chain-basic-auth
networking/authsecret
```

once Guacamole authentication is working.

## Workstation access via Guacamole

The Guacamole browser-remote-desktop path holds an SSH key into the operator
workstation. While reworking the emergency instance:

- rotate that SSH key;
- scope it: dedicated workstation user, from-address restriction, and a restricted
  command/PTY policy if the use case allows;
- treat Guacamole session history as a detection source, not just an access tool
  (see plan 10 for the workstation boundary work).

Recommended access:

```text
admin VLAN/Tailscale → https://192.168.4.1:8080/guacamole
```

Do not expose Guacamole on a general LAN address or public internet.

Add TLS directly on Guacamole rather than relying only on Traefik TLS.

## Everyday instance

The cluster `guac` instance can remain behind Authelia:

- users authenticate through SSO
- Guacamole session mapping uses the authenticated username
- it may use OpenLDAP for user/group lookup
- it can tolerate downtime
- do not expose it directly through a LoadBalancer

## Availability model

Guacamole can connect to hosts that are not managed by Kubernetes:

- PiKVM
- switch/router
- NAS
- workstations
- control-plane IPMI/KVM

Those connections must be allowed by NetworkPolicy/firewall even when:

- Traefik is down
- Authelia is down
- worker nodes are drained
- the NAS LDAP service is disabled

---

# E. Network and access paths

Target access matrix:

| Target | Normal path | Recovery path | Auth source |
|---|---|---|---|
| Authelia | public SSO portal | direct admin Authelia | OpenLDAP |
| Vaultwarden | public domain | public domain, native auth | Vaultwarden local auth |
| PiKVM | Ingress convenience | direct IP/Tailscale | PiKVM local/LDAP |
| Guacamole emergency | direct/LAN/VPN | direct/LAN/VPN | Guacamole LDAP |
| Guacamole normal | Ingress/Authelia | emergency Guacamole | OpenLDAP |
| Traefik admin | disabled/internal | internal IP allowlist | Authelia break-glass or app auth |
| Kubernetes API | VPN/admin path | PiKVM/console | Kubernetes RBAC |
| NAS admin | management VLAN | management VLAN | Synology local MFA |

## Firewall requirements

Create explicit network zones:

```text
LAN
cluster services
management VLAN
VPN
NAS storage VLAN
public internet
```

Allow only required flows. Do not make the cluster network and NAS admin network identical.

## DNS requirements

Critical admin hosts need a DNS path that survives Kubernetes:

```text
kvm.thekao.internal
guac.thekao.internal
longhorn.thekao.internal
```

Use a router/VM DNS record rather than CoreDNS or in-cluster blocky.

## Maintenance workflow

1. drain one worker
2. confirm Traefik endpoints
3. confirm PiKVM direct
4. confirm emergency Guacamole
5. confirm Vaultwarden
6. confirm Authelia still has two healthy replicas
7. restore worker
8. repeat for each worker

## Acceptance criteria

- stopping Authelia does not stop Vaultwarden/PiKVM/Guac emergency paths
- stopping Valkey does not stop native app login paths
- stopping PostgreSQL does not stop native app login paths
- power-cycling one worker does not remove Traefik service
- draining all workers does not prevent PiKVM access
- `networking/authsecret` is deleted
- all `chain-basic-auth` references are removed
- Guacamole uses OpenLDAP, not Traefik basic auth
- Vaultwarden has no forward-auth dependency
- every critical service has a tested direct access path
