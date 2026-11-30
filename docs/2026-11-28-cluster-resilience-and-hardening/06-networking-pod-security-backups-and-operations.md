# Plan 06 — Network segmentation, workload hardening, backups, and ongoing operations

**Status 2026-11-30:** PSA labels live (enforce=restricted on six clean namespaces, audit+warn elsewhere — see kubernetes/apps/kyverno/policies/psa-namespace-labels.yaml); CNPG scheduled backups verified fresh across all five clusters; kopia repository password properly rotated with UI auth; Longhorn RecurringJob removed (posture = CNPG barman + kopia). Open: kopia enrollment sweep (restore drill found 24/43 snapshot sources stale
— jellyfin/esphome/forgejo/babybuddy among the running apps; 19 sources fresh
daily). Restore drill DONE 2026-11-30 (CNPG: llmsafespacespg recovered to a
scratch cluster, 5.43M-row table consistent, drill destroyed; kopia: snapshot
restore verified 32 files). tradingpg backup gap closed same day; ragpg is a
documented exception (rebuildable cache). Audit-log shipping: vector live.
Alert routing: wired 2026-11-30 (relay networkpolicy gap fixed).

**Goal:** make one compromised application, runner, or repository unable to reach the whole cluster.

---

## Phase 0b — immediate ingress actions (remote-safe, ~1 hour)

These close INV-10 now instead of waiting for the migrations that eventually replace
the affected components:

1. delete the public `ldap2` Ingress on the in-cluster OpenLDAP (verify consumers
   first; the production auth path does not use it);
2. prove every S3/MinIO bucket denies anonymous list/get; fix any that allow it;
3. review the Authelia public bypass list — each bypassed host must have app-native
   authentication or be scoped to LAN/management networks.

---

# 1. Network zones

Define logical network zones:

```text
public internet
cloudflare
VPN/Tailscale
user LAN
cluster services
cluster management
NAS storage
management VLAN
Synology admin
```

Minimum firewall outcome:

- only required ports from LAN/VLAN to NAS
- cluster Pods can reach DNS and their configured backends
- applications cannot reach databases/NAS unless explicitly allowed
- PiKVM/Guacamole reachable from management VLAN or VPN only
- control plane reachable only from cluster/admin network
- NAS admin reachable only from management VLAN
- no arbitrary Pod-to-external internet access

## NetworkPolicy rollout

Use staged deployment:

1. Cilium flow visibility
2. generate allow rules
3. deploy default-deny per namespace
4. validate
5. deny egress/world by default
6. repeat per namespace

Default deny example:

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny-all
  namespace: home
spec:
  podSelector: {}
  policyTypes:
    - Ingress
    - Egress
```

Then allow:

```text
DNS
app to database
app to cache
Traefik to app
Authelia to OpenLDAP/Valkey/PostgreSQL
SMTP apps to relay
SMTP relay to external provider
OpenLDAP replication
Valkey replication/Sentinel
PostgreSQL replication
monitoring to exporters
```

Cilium FQDN policies are useful for provider APIs:

```yaml
egress:
  - toFQDNs:
      - matchName: api.github.com
    toPorts:
      - ports:
          - port: "443"
            protocol: TCP
```

(`io.cilium.proxy-visibility` is a Hubble visibility annotation, not a policy
selector — the snippet previously shown here was wrong.)

Tiered rollout (recorded decision):

- tier 1 (now): default-deny + explicit allows for `databases`, `networking`,
  `flux-system`, `monitoring` (pod-selector granularity — Grafana must not reach the
  API even where operators must), `actions-runner-system` (listener vs runner pods),
  plus the pod→apiserver deny from plan 04 §3A;
- tier 2 (after Cilium flow data accumulates): per-app namespaces, one at a time,
  starting with anything internet-exposed;
- tier 3 (deferred): full default-deny egress for all ~60 app namespaces — adopt only
  if flow visibility shows it paying for its toil.

---

# 2. Pod security and supply-chain posture

## Pod Security Admission

Use:

```yaml
pod-security.kubernetes.io/enforce: restricted
pod-security.kubernetes.io/audit: restricted
pod-security.kubernetes.io/warn: restricted
```

for:

```text
home
utilities
storage
databases
monitoring
networking
actions-runner-system
llmsafespaces
fission
default
gokore-ci
```

`media` runs `baseline` instead (recorded decision): the *arr/Plex stack routinely
needs fsGroup and device access that fights `restricted`; retrofitting it is
T1-negative. Everything newly onboarded starts at `restricted`.

Exceptions must be narrow and labelled:

```text
longhorn-system
cilium
multus
openebs-system
dind runners
device plugins
node-debugging jobs
```

## Default workload policy

Tier 1 (deny now — cheap, high-value):

- `latest` image tags and unpinned images
- privileged containers outside the exception list
- new workloads without `automountServiceAccountToken: false`

Tier 2 (deferred until tier-1 policy is stable): resource requests/limits,
readiness/liveness probes, hostPath/hostNetwork/hostPID, plaintext Secret data,
secure-header Ingress checks, LoadBalancer allowlisting, namespace-label change rules.

Retrofitting ~60 apps at once is T1-negative; onboard new apps at full policy instead.

## Image policy

For critical apps:

```text
pinned tag + digest
Renovate PR
weekly Trivy scan of critical images
```

Cosign/Sigstore verification: dropped (recorded decision — upstream signature coverage
is inconsistent and the verification surface adds toil without matching benefit at
this scale).

Use digest-pinned images for:

- Traefik
- Authelia
- OpenLDAP
- Valkey
- PostgreSQL
- Vaultwarden
- Guacamole
- SMTP relay
- ESO
- Kyverno
- Cilium
- Longhorn

No `latest` tags.

---

# 3. Email and SMTP relay

Implement `07-in-cluster-smtp-relay.md`.

One provider credential lives in:

```text
networking/smtp-relay-upstream
```

Only the relay can reach external provider SMTP. Applications reach:

```text
smtp-relay.networking.svc.cluster.local:587
```

No application receives a provider password.

---

# 4. Backups

## Current gaps

- Kopia web exposed directly with no password
- Kopia repository password is `none`
- no Longhorn backup schedule is defined in GitOps
- verify backup buckets deny anonymous access
- cluster disks are not encrypted
- etcd maintenance (purge/defrag) requires a three-member control plane first
- backup restore is not a scheduled exercise

## 3-2-1-1-0 target

```text
3 copies
2 media types
1 offsite copy
1 immutable/object-locked copy
0 untested restores
```

### Per workload

| Workload | Backup method | Retention |
|---|---|---|
| CNPG | WAL + logical/base backup | 30d, monthly 12m |
| MariaDB | `mariadb-dump` + S3 | 30d |
| MongoDB | operator backup | 30d |
| OpenLDAP | LDIF export without passwords | 90d |
| Authelia Postgres | CNPG | same as DB |
| Vaultwarden | SQLite/config/PVC snapshot | 90d |
| Guacamole | config/DB snapshot | 90d |
| Longhorn volumes | scheduled backup | 7d local, 30d remote |
| Talos/etcd | encrypted snapshots | 90d + incident archive |
| GitOps repo | bundle + SOPS metadata | 90d |

### Kopia

Replace password `none` with a strong generated password. Remove `--without-password`. Keep Kopia Web ClusterIP or scale it down. Access through Tailscale/admin VLAN. Re-encrypt the repository if old weak password access is suspected.

### S3/MinIO/SeaweedFS

- private buckets by default
- deny anonymous access
- versioning
- object lock/legal hold for incident data
- SSE where supported
- separate backup service accounts
- one prefix per consumer
- no shared root credentials

### Post-rotation backup pruning

Backups taken before a credential rotation contain pre-rotation credentials. After
rotations complete, verify which backup objects still hold credentials that were never
rotated, prune or expire them per the retention decision, and record the decision.
Stale credentials must not persist quietly in multiple locations.

## Kubernetes Secret encryption at rest

Enable Talos-managed encryption for Secrets stored in etcd:

```yaml
cluster:
  encryption:
    provider: secretbox
```

Roll control-plane nodes one at a time and verify:

- API server health;
- etcd cluster health;
- all Secrets remain readable through the API;
- Flux/Kustomization decryption still works;
- Talos backup restore can access the encryption key.

Do not log Secret request bodies in Kubernetes audit logs. Use `Metadata` level.

## Disk encryption

Deferred (recorded decision, T1/T8): a node-disk encryption roll rebuilds every node
to defend against physical disk theft — a low-probability threat for an in-home
cluster — while etcd secretbox plus encrypted backups already cover the data-exposure
paths. Adopted instead: wipe-on-decommission (secure-erase any disk that leaves the
house — RMA, resale, disposal — and record it).

Revisit triggers: hardware routinely leaving the home, or a change in the physical
threat model. If adopted, the procedure is a controlled node roll:

1. backup Talos config
2. export encrypted etcd snapshot
3. verify restore
4. create new `talsecret`
5. enable Talos disk encryption or node LUKS for etcd/kubelet/Longhorn/OpenEBS data
6. roll control-plane nodes one at a time
7. roll workers
8. shred old nodes after rebuild

Never start this while the control plane is below three members.

---

# 5. Audit retention

Configure:

- Kubernetes audit logs forwarded to VictoriaLogs
- control-plane logs retained at least 90 days
- GitHub Actions logs archived monthly
- Authelia logs retained 90 days
- Traefik access logs 30 days
- SMTP relay queue 24–72 hours only
- Secret-access alerts in VictoriaLogs/Grafana
- policy reports for all Kyverno rules

Audit level should be `Metadata`, not `Request`, for Secret objects.

---

# 6. Runtime detection

Mostly deferred (recorded decision — G6's floor is met by audit-log alerting; each
agent here is a daemonset plus ongoing rule-tuning upkeep, T1):

- DO now: weekly gitleaks history scans; quarterly Nmap of the admin VLAN and NAS
- DEFER: Tetragon, Falco, kube-bench/CIS, kubeaudit/Polaris/Trivy-config scans —
  revisit only if audit-log alerts prove insufficient in practice

Expected alerts:

- new privileged Pod
- Secret list/get
- `sops-age` read
- runner creates RBAC
- Traefik dashboard exposed
- NAS port 389 reachable by a Pod
- SMTP relay accepts unexpected source
- unexpected external egress
- Authelia password reset failure spike

---

# 7. Incident response plan

A credential-compromise drill should verify:

1. can you disable runners without deleting them?
2. can you revoke all machine secrets in under 30 minutes?
3. can you take a repository private and validate source sync?
4. can you make an app public while blocking SSO?
5. can you lock user passwords without losing recovery access?
6. can you restore Authelia/OpenLDAP/PostgreSQL/Valkey from backup?
7. can you rebuild the cluster from Talos and encrypted GitOps?
8. can you purge unreachable GitHub objects through support?
9. can you shred evidence after retention ends?

Document exact commands and evidence filenames in a work log, but do not store secret values.

---

# 8. Routine maintenance calendar

## Weekly

- Renovate PR review
- Trivy/KubeLinter findings
- Flux health check
- backup/restore metrics
- Valkey/Postgres/etcd health
- GitHub Actions log review

## Monthly

- failover test:
  - Valkey primary
  - PostgreSQL primary
  - one worker drain
- DNS/network fallback test
- SMTP relay test
- LDAP password reset test
- Vaultwarden restore test
- PiKVM/Guacamole out-of-band test

## Quarterly

- age-key scope audit
- RBAC audit
- network-policy audit
- full-cluster backup restore drill
- Talos/Kubernetes patch review
- GitHub App/PAT inventory
- policy violation review

## Annually

- key ceremony
- DNSSEC/domain registrar review
- provider credential review
- disaster-recovery tabletop exercise
- hardware/UPS/power health
- Synology firmware and storage health

---

# Acceptance criteria

- no default workload can reach all namespaces
- no admin path requires a second Traefik basic-auth password
- all critical workloads have PDBs or documented single-replica exception
- OpenLDAP/Valkey/Postgres survive one node failure
- SMTP provider credential exists once
- Kubernetes Secrets are encrypted at rest in etcd
- backups are encrypted, immutable, and restore-tested
- control-plane and worker node disks are encrypted after the control-plane rebuild
- age keys are scoped by namespace/scope and stored encrypted when not in use
- secret access and runner actions generate alerts
- all routine security reviews produce evidence worklogs
