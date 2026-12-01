# Plan 04 — RBAC, runner isolation, and secret-leak prevention

**Status 2026-12-01:** COMPLETE. RBAC surface done — weekly RBAC-audit CronJob, runner kube-mode Roles and the longhorn-support-bundle cluster-admin CRB deleted, kube-state-metrics secrets collector dropped. Audit policy + apiserver file logging live (verified). Audit-log shipping live: vector-agent tails `/var/log/audit/kube` on all CP nodes (tolerations) and feeds SopsAgeKeyRead (critical) — fires on any non-flux read of `flux-system *-age-key` secrets, verified with a denied `kubectl get secret`. Log redaction live: the vector aggregator redacts 15 secret shapes before VictoriaLogs, with LogRedactionFailure + LogRedactionCanarySilent alarms (canary pod probes every 30s); VictoriaLogs delete API enabled for retroactive purges (two real leaks purged from gokore-ci). Remaining: the Cilium API-deny mechanism itself (parked — compensating controls in place).

**Goal:** remove the cluster paths that made the 2026 incident broad, and ensure a future compromised repository, runner, or web workload cannot read the whole estate.

## Critical current findings

### GitHub runners

Runner ServiceAccounts must be treated as capable of:

- reading Secrets in `actions-runner-system`
- reading GitHub App private keys
- reading LLM API keys
- reading runner configuration Secrets

They may also have:

- `pods/exec`
- Secret create/delete permissions
- mounted ServiceAccount tokens
- job containers disabled

These are the exact primitives the 2026-11-25 actor chained; verify the live state with `kubectl auth can-i` before and after the redesign (§1).

### Grafana

Grafana holds no legitimate need for cluster-wide Secret reads, and a datasource-proxy path from a web tier to the kube-apiserver must not exist. Any existing Grafana cluster role is replaced by the namespaced Role in §2.

### Flux

Flux controllers use cluster-wide Secret read permissions and one global age key. This gives one control-plane compromise access to every credential.

### Kyverno

The `kao.family/db-secret-sync=true` namespace label causes generated database Secrets to be cloned into many namespaces.

---

# 1. Runner RBAC redesign

## Delete current runner permissions

For:

```text
actions-runner-system/gokore-runner-gha-rs-kube-mode
actions-runner-system/ai-trading-runner-gha-rs-kube-mode
```

remove:

- `secrets`
- `configmaps`
- `deployments`
- `services`
- `pods/exec`
- `pods/log` if not needed
- `rolebindings`
- `roles`

Runner roles should contain no Secret verbs.

## Listener role

Replace broad Secret access with `resourceNames`.

```yaml
kind: Role
rules:
  - apiGroups: [""]
    resources: ["secrets"]
    resourceNames:
      - gokore-runner-gha-rs-kube-mode-listener-config
      - ai-trading-runner-gha-rs-kube-mode-listener-config
      - lenaxia-dind-runner-gha-rs-manager-listener-config
    verbs: [create, delete, get, patch, update]
```

Bind only to the ARC controller/listener identity—not to job runners.

## ServiceAccount automount

Set false for every runner SA and ephemeral runner Pod:

```yaml
automountServiceAccountToken: false
```

For the rathena E2E workflow, create a dedicated `gokore-ci-runner` SA and projected token. The default runner SA should not receive it automatically.

## Runner job isolation

Required settings:

```yaml
template:
  spec:
    automountServiceAccountToken: false
    securityContext:
      runAsNonRoot: true
      fsGroup: 1000
      seccompProfile:
        type: RuntimeDefault
    containers:
      - name: runner
        securityContext:
          allowPrivilegeEscalation: false
          readOnlyRootFilesystem: true
          capabilities:
            drop: [ALL]
        env:
          - name: ACTIONS_RUNNER_REQUIRE_JOB_CONTAINER
            value: "true"
```

Use an emptyDir scratch volume for writable `/github/home`/`/runner`.

DinD workloads need an explicit exception:

- separate namespace
- no GitHub App key or LLM env Secret in that namespace
- no Kubernetes RBAC
- privileged exception documented
- node isolation/taint
- no network access to databases, MinIO, NAS, Authelia, or control plane
- no long-lived Pods

## E2E rathena workflow

Do not use the runner SA token.

Use a dedicated projected token for one step:

```yaml
volumes:
  - name: runner-token
    projected:
      sources:
        - serviceAccountToken:
            path: token
            expirationSeconds: 1800
            audience: https://kubernetes.default.svc
```

The bound Role should be limited to `gokore-ci` resources the Helm chart creates. Do not grant Secrets. If the chart needs to create Secrets, generate them in-cluster using an operator or use an empty test DB configuration instead.

Verify:

```bash
kubectl auth can-i list secrets \
  -n actions-runner-system \
  --as=system:serviceaccount:actions-runner-system:gokore-runner-gha-rs-kube-mode
```

Expected result: `no`.

## Runner revival scope

When rotations complete and `maxRunners` is restored, only the gokore-ci E2E runner set
returns. The ai-trading and lenaxia-dind sets stay retired unless a named need appears —
each live runner set is standing RBAC surface (T1, G1), and DinD additionally requires
the privileged exception documented above.

---

# 2. Grafana RBAC

Replace `grafana-clusterrole` and `grafana-clusterrolebinding` with a namespaced Role:

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: grafana-dashboards
  namespace: monitoring
rules:
  - apiGroups: [""]
    resources: ["configmaps"]
    verbs: [get, list, watch]
```

Do not grant Secrets.

Set:

```yaml
automountServiceAccountToken: false
```

if the dashboard sidecar does not need an API token. If the sidecar needs it, mount only that token through a projected SA rather than the default SA.

Review the current live configuration and remove:

- anonymous Viewer
- all-users → Grafana Admin mapping
- datasource editing
- panel HTML sanitization bypass
- embed setting if not required
- `assertNoLeakedSecrets: false`

Use group policy:

```text
administrators → Admin
kaofamily → Viewer
others → none
```

This does not require basic-auth passwords.

---

# 3. Delete or reduce unnecessary cluster roles

Review each current binding:

| Binding | Recommendation |
|---|---|
| `grafana-clusterrole` | replace with ConfigMap Role |
| `longhorn-support-bundle → cluster-admin` | delete unless support bundles are actively used |
| `kubernetes-mcp-readonly` | reduce wildcards or remove SA/token |
| `vector-agent` | already minimal; verify |
| kube-state-metrics | disable Secret collector |
| ReLoader cluster role | restrict namespaces or disable token |
| Flux `crd-controller` | split namespace scopes where supported |
| Kyverno background controller | scope Secret generate policies |
| `kustomize-controller` cluster-admin | keep for now; move to tenant SAs |

Kubernetes MCP does not need a live cluster-admin kubeconfig for normal operation. Use:

- short-lived kubeconfig
- read-only scoped RBAC
- no default SA token
- no network access to databases/NAS
- separate user/credential for LLM access

## Kyverno DB Secret cloning

The current label:

```yaml
kao.family/db-secret-sync: "true"
```

can be set by someone with namespace permissions and causes generated Secret copies.

Preferred end state:

- remove label from application namespaces
- stop generating Secret copies
- use one generated database credential referenced by the application in the database namespace

Temporary mitigation:

```yaml
apiVersion: kyverno.io/v1
kind: ClusterPolicy
spec:
  rules:
    - name: prevent-db-secret-sync-label
      match:
        any:
          - resources:
              kinds: ["Namespace"]
      validate:
        message: "The db-secret-sync label is incident-restricted."
        pattern:
          metadata:
            =(labels):
              =(kao.family/db-secret-sync): "!"
```

Use a precise deny rule after testing. Also restrict `ClusterPolicy` changes to the Flux admin identity.

---

# 3A. Pod-to-apiserver network deny

RBAC answers "what may this identity do"; both incident write paths (runner SA token,
Grafana datasource proxy) reached the kube-apiserver over the pod network. Add the
network layer that removes the path entirely — this one control kills both primitives:

- default-deny egress to the Kubernetes API (the apiserver Service VIP and port 6443)
  for every namespace with no business talking to it;
- allow the controller namespaces: `flux-system`, storage/database operators,
  `kube-system`, and the ARC listener;
- in mixed namespaces use pod-selector granularity rather than namespace-wide rules:
  the ARC listener must reach the API while its ephemeral runner pods must not, and
  monitoring operators must reach it while Grafana must not;
- this is the tier-1 NetworkPolicy item from plan 06 §1, listed here because it is the
  structural fix for the incident's write paths, not merely defense-in-depth.

---

# 4. RBAC change management

Create a repository path:

```text
kubernetes/bootstrap/rbac/
```

with dedicated manifests for human/agent/admin identities. Flux owns all ClusterRole/Role objects; manual `kubectl patch` changes are prohibited.

Every PR touching RBAC should run:

```bash
kubectl auth can-i --list \
  --as=system:serviceaccount:<ns>:<sa>
```

and store expected results in a test.

Add a weekly audit report:

```bash
kubectl get clusterrolebindings -o json |
  jq -r '.items[] | select(.roleRef.name=="cluster-admin") | [.metadata.name,(.subjects[]?.name)|join(","),"cluster-admin"] | @tsv'
```

Review subjects that are not:

- `kustomize-controller`
- `helm-controller`
- `source-controller`
- `kubernetes-mcp`
- `system:node`
- explicitly audited operators

---

# 5. Preventing accidental secret output

## Rules for humans and agents

Never run:

```bash
kubectl get secret ... -o jsonpath
kubectl get secret ... -o yaml
sops -d file.sops.yaml
cat age.key
base64 -d
```

Instead use existing helpers that print only:

- length
- SHA-256 prefix
- match boolean
- authentication success/failure

Examples (names as deployed on the operator workstation; the private worklog set has the inventory):

```text
secret_consumers.py        consumer enumeration for a Secret, by name/role
sops_set_value.py          blind single-path set for SOPS files
pg_auth_check.py           PostgreSQL role/consumer auth verification
mdb_coherence.py           MariaDB account coherence check
minio_creds.py             MinIO service-account rotation/check
ldap_service_account_rotate.py   LDAP service-account rotation with rollback
```

A small wrapper should reject output containing `ENC[AES256_GCM` or a key pattern and return a JSON metadata result instead.

## Shell and AI transcript hygiene

- rotate shell history after sensitive operations
- never paste raw Secret objects into chat/terminal
- remove tool-output files containing decrypted Secrets
- shred temporary LDIF/DSN/config files after work
- store incident evidence encrypted and access-controlled
- do not allow CI/LLM agents to read raw Secrets or age keys

## Secret scanner

Add:

```bash
gitleaks detect --source . --redact
gitleaks detect --source . --log-format json --redact
```

in:

- pre-commit
- PR CI
- weekly scheduled history scan

Rules must detect:

- `AGE-SECRET-KEY-*`
- GitHub tokens
- OpenAI/provider key patterns
- PEM private keys
- DSNs
- SMTP/SMTP-relay passwords
- Kubernetes Secret YAML
- JWTs

Allowlisting should be narrow. `ENC[AES256_GCM` is acceptable only in SOPS files.

---

# 6. Secret-access alerting

Forward Kubernetes audit logs to VictoriaLogs.

Alert on:

```text
verb=get and resource=secrets
verb=list and resource=secrets
verb=get resource=secrets name=sops-age
HelmRelease/Kustomization changes
ClusterRoleBinding changes
NetworkPolicy deletions
privileged Pod creation
Secret access from runner/controller namespaces outside an allowlist
```

Keep audit level `Metadata`; do not log Secret request bodies.

GitHub Actions should alert on:

- new self-hosted runner
- runner namespace Secret access
- workflow permission changes
- repository visibility change
- App key/PAT creation
- Actions logs from unexpected branches

---

# 7. Acceptance criteria

- no runner SA can list or get Secrets
- no runner Pod has an auto-mounted token
- job containers are required
- Grafana has no Secret access
- no app has cluster-wide Secret list access except narrowly required operators
- no plaintext Secret exists in current Git (gitleaks-clean on HEAD); history is
  handled by detection (weekly gitleaks history scans), not rewrite — filter-repo on a
  public repo breaks clones/forks, and post-rotation age keys make old ciphertext
  unreadable anyway
- GitHub repository secret scanner runs on every PR
- secret access is audited and alerted
- RBAC changes are made only in GitOps
- Kyverno DB-Secret cloning is disabled or replaced by external/generated credentials
