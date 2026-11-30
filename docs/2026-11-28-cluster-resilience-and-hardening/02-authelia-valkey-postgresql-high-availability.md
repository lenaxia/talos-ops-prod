# Plan 02 — Authelia, Valkey, and PostgreSQL high availability

**Status 2026-11-30:** COMPLETE (with reworks). Valkey AOF, CNPG switchover + required anti-affinity, Authelia x3 topology spread + resources, break-glass instance, VMRule canaries, and the OpenLDAP pair — implemented as osixia v2 (2.6.15) mirror-mode multi-master after the v1 replication turned out unsalvageable. See kubernetes/flux/config/keys/README.md and the git history for the migration notes.

**Goal:** make normal SSO resilient to loss of one Valkey pod, one PostgreSQL instance, one worker, or one OpenLDAP node, while preserving password reset through LDAP.

## Why this is separate from the identity migration

The old Sentinel incident was not caused only by Redis itself. It was caused by this combination:

```text
Sentinel elected a new primary
+
clients still connected to a fixed `redis-primary` service
+
the fixed service still pointed at the old primary
=
login/session outage
```

The new deployment must use client-aware discovery and test failover before enabling it.

## 1. Target topology

```text
Authelia ×3
OpenLDAP primary ×1
OpenLDAP replica ×1
Valkey ×1 (single instance — Sentinel is conditional, see §3)
PostgreSQL CNPG ×3
Traefik ×4 workers
control plane ×3
```

All critical workloads should have:

- topology spread across nodes
- required pod anti-affinity for replicas
- CPU/memory requests and limits
- readiness/liveness probes
- PDB where applicable
- Longhorn `longhorn` StorageClass for mutable data
- graceful shutdown timeout appropriate to the process

## 2. Authelia workload hardening

Current deployment:

- two replicas
- no explicit topology spread
- no resource requests/limits
- SA automount unset/default
- readiness is `/api/health`
- no PDB
- no anti-affinity

Recommended:

```yaml
replicas: 3

topologySpreadConstraints:
  - maxSkew: 1
    topologyKey: kubernetes.io/hostname
    whenUnsatisfiable: ScheduleAnyway
    labelSelector:
      matchLabels:
        app.kubernetes.io/name: authelia

affinity:
  podAntiAffinity:
    requiredDuringSchedulingIgnoredDuringExecution:
      - labelSelector:
          matchExpressions:
            - key: app.kubernetes.io/name
              operator: In
              values: [authelia]
        topologyKey: kubernetes.io/hostname

automountServiceAccountToken: false

resources:
  requests:
    cpu: 100m
    memory: 256Mi
  limits:
    cpu: 1000m
    memory: 512Mi

readinessProbe:
  httpGet:
    path: /api/health
    port: http
  periodSeconds: 5
  failureThreshold: 5

livenessProbe:
  httpGet:
    path: /api/health
    port: http
  periodSeconds: 30
  failureThreshold: 5
```

Use an application-specific PDB:

```yaml
apiVersion: policy/v1
kind: PodDisruptionBudget
metadata:
  name: authelia
  namespace: networking
spec:
  maxUnavailable: 1
  selector:
    matchLabels:
      app.kubernetes.io/name: authelia
```

The HelmRelease chart may provide equivalent values; use its native keys when available rather than a manual patch.

## 3. Valkey: single instance by default

Framework decision (T6, T8): Sentinel contributed to the prior login outage, and
Authelia sessions are ephemeral — losing them costs a re-login, not data. G3 requires
login survival, and login depends on OpenLDAP + PostgreSQL, which fail over
independently.

### Default deployment

- one Valkey StatefulSet, `Recreate` strategy (RWO volume — no rolling split-brain)
- Longhorn RWO PVC: the replicated volume survives node loss and the pod reschedules
- AOF persistence
- password authentication
- resource requests/limits and probes
- `automountServiceAccountToken: false`
- no PDB needed at one replica

### Authelia session config (4.39 schema)

```yaml
session:
  name: authelia_session
  secret:
    path: session.secret.key
  expiration: 1h
  inactivity: 5m

  redis:
    host: valkey.databases.svc.cluster.local
    port: 6379
    username: authelia
    password:
      path: session.redis.password.txt
    maximum_active_connections: 10
```

Validate keys against the installed Authelia version before applying.

### When to reconsider Sentinel

Reintroduce it only if a failover test or a real incident shows session loss is
unacceptable (for example, family-wide 2FA re-login storms). If adopted:

- 3 Valkey + 3 Sentinel, quorum 2, anti-affinity, PDB maxUnavailable 1
- a headless Service so `valkey-sentinel-N` per-pod DNS resolves
- Authelia 4.39+ schema: `session.redis.high_availability.sentinel_name` and
  `addresses` as host/port maps — not `master_name` or `"host:port"` strings
- failover tested before enabling (§7)
- clients always discover the current master through Sentinel; a static
  `redis-primary` service alias is never reintroduced

### Client inventory

Use:

```bash
kubectl get deploy,sts,ds,job,cronjob -A -o json |
  jq -r '.items[] |
    [
      .metadata.namespace,
      .metadata.name,
      (.spec.template.spec.containers // .spec.jobTemplate.spec.template.spec.containers // []
        | .[].env[]?.value // empty)
    ] | @tsv' |
  grep -Ei 'redis://|valkey://|:6379'
```

Do not print DSN values. Output only the workload name.

For every client, classify:

1. supports Sentinel/cluster discovery;
2. supports only a static Redis URL;
3. does not actually need HA.

For category 2, either:

- upgrade to a client that supports discovery;
- use Valkey Cluster and a cluster-aware client;
- or keep that app single-replica and exclude it from the critical Authelia path.

Do not solve this with a permanent static primary service alias.

## 4. PostgreSQL HA

Current `defaultpg` configuration:

```yaml
instances: 3
minSyncReplicas: 0
maxSyncReplicas: 0
switchoverDelay: 3600
primaryUpdateStrategy: unsupervised
storageClass: openebs-hostpath
podAntiAffinityType: preferred
```

Recommended:

```yaml
instances: 3
switchoverDelay: 30
primaryUpdateMethod: switchover
```

Framework decision (T8, recorded): stay async — `minSyncReplicas: 1` blocks writes
whenever both replicas are unavailable, trading availability for an RPO this homelab
never asked for; tested backups are the data-loss control (INV-9). Keep
`primaryUpdateStrategy: unsupervised` — with `primaryUpdateMethod: switchover`, updates
perform a controlled switchover without a manual gate on every CNPG version bump.

Topology:

```yaml
topology:
  topologySpreadConstraints:
    - maxSkew: 1
      topologyKey: kubernetes.io/hostname
      whenUnsatisfiable: DoNotSchedule
      labelSelector:
        matchLabels:
          cnpg.io/cluster: defaultpg
  nodeTopology:
    labels:
      - node-role.kubernetes.io/worker
```

PDB:

```yaml
apiVersion: policy/v1
kind: PodDisruptionBudget
metadata:
  name: defaultpg
  namespace: databases
spec:
  maxUnavailable: 1
  selector:
    matchLabels:
      cnpg.io/cluster: defaultpg
```

Keep the existing CNPG primary PDB; it prevents voluntary disruption from removing the only primary.

### Storage

Deferred (recorded decision): stay on OpenEBS local PVs. G3 is already met — replica
failover keeps logins working through node loss, and a permanently lost instance is
restocked from the tested backup (INV-9). A Longhorn migration is a full
backup/restore/cutover cycle whose marginal benefit is rescheduling, not availability.

Revisit triggers: a worker node is permanently lost and restock-from-backup proves
painful, or a major CNPG version rebuild is scheduled anyway (fold the storage change
into it). If it ever happens:

1. take a verified CNPG backup;
2. create a temporary `defaultpg-longhorn` cluster;
3. restore from backup;
4. switch Authelia to the new cluster service;
5. observe for 24 hours;
6. delete the old cluster only after the new one is healthy.

Do not try to change an existing CNPG PVC in place.

## 5. Break-glass Authelia

Create a second instance for emergencies:

```yaml
replicas: 1

authentication_backend:
  ldap:
    address: ldaps://openldap-read.utilities.svc.cluster.local:636

session:
  secret:
    path: /secrets/session.secret.key

storage:
  local:
    path: /var/lib/authelia/db.sqlite3

totp:
  disable: true
```

The break-glass instance:

- authenticates against the same OpenLDAP directory;
- uses the same user passwords;
- uses memory or a local SQLite session store;
- does not depend on Valkey or PostgreSQL;
- exposes only admin domains;
- has IP allowlist or management-VLAN access;
- is not used for normal OIDC clients unless the primary Authelia is down.

Because it uses the same LDAP accounts, no additional password set exists.

Accepted tradeoffs (recorded decision):

- 1FA-only (`totp.disable: true`): acceptable because the instance is IP-restricted,
  exists solely for primary-Authelia outages, and login still requires the directory
  password;
- forward-auth only — OIDC clients cannot fail over to it: the issuer URL and client
  registrations belong to the primary instance;
- it must not become a second permanent config surface: derive it from the primary
  chart values with overrides, and test it on the quarterly drill calendar (plan 06 §7).

## 6. DNS fallback

The normal DNS path currently runs in the cluster through blocky/Tailscale. If the cluster is down, admin DNS may not resolve.

Keep at least one of these independent of Kubernetes:

- UDM/OPNsense split-DNS entries for PiKVM/Guacamole/VPN;
- a DNS entry on the network gateway;
- static entries in workstation hosts files;
- Tailscale MagicDNS with an external DNS record.

Critical admin addresses should resolve even when the worker/control plane is down.

## 7. Failover tests

Run each test in a maintenance window.

### Redis failover

```text
record Authelia login time
delete valkey-0 (primary)
wait Sentinel election
login again
record latency and error count
```

Acceptance:

- login succeeds after at most two client reconnect attempts
- no Pod restart required
- Authelia logs show master refresh, not a fixed endpoint error
- no stale ExternalName remains

### PostgreSQL failover

```text
kubectl delete pod -n databases defaultpg-1
```

Acceptance:

- new primary appears within configured timeout
- Authelia login succeeds
- no data loss
- application service resolves to new primary
- no Pod is left Pending due to local PV affinity

### Control-plane node failure

Cordon/drain one control-plane node once the control plane has three healthy members.

Acceptance:

- Kubernetes API remains available
- Authelia continues
- Traefik continues
- Valkey/Postgres quorum survives one node loss
- control plane has three healthy members

### OpenLDAP primary failure

Scale or cordon primary.

Acceptance:

- normal logins using read replica still succeed
- password write is unavailable until failover completes
- replica promotion procedure is documented and rehearsed

## 8. Operational monitoring

Alert on:

- Authelia readiness failure for >1m
- Valkey master change
- Valkey replica lag
- PostgreSQL role change/failover
- PostgreSQL replication lag
- OpenLDAP replica lag
- OpenLDAP bind failures
- Authelia reset-password notification failures
- HTTP 5xx from Traefik to Authelia
- control-plane etcd member count <3
- CPU/memory limits reached

## Acceptance criteria

- Authelia has three healthy replicas on different nodes
- one Authelia Pod can be deleted without login interruption
- one Valkey Pod can be deleted without login interruption
- one PostgreSQL Pod can be deleted without login interruption
- one worker node can be drained without a full SSO outage
- password reset works through the break-glass path if Valkey/Postgres are down
- Synology LDAP is not part of normal authentication
- no application hard-codes the current Redis primary
