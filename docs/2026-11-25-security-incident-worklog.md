# Security incident worklog — 2026-11-25

**Status:** contained; credential rotation and identity cutover continuing
**Evidence sources:** goKore worklogs `1371`, `1372`, `1373`, `1374`, `1375`, `1376`
**Canonical attack chain:** goKore worklog `1375`
**Cluster repository impact:** this repository contains application configuration and SOPS ciphertext  
**Sanitization:** no credential values, session cookies, tokens or decoded Secrets are recorded here

## Purpose

This file is the cluster-repository record of the 2026-11-25 incident. It consolidates the
incident timeline and the subsequent hardening/rotation work recorded across goKore worklogs
`1371`–`1376`.

## Confirmed attack chain

```text
public archived GitOps repository
  -> leaked reusable Grafana/LDAP password
  -> authenticated Grafana admin login
  -> authenticated Grafana datasource proxy
  -> VictoriaLogs and Kubernetes Secret reads
  -> SOPS age key read from `flux-system/sops-age`
  -> decryption of this public repository's SOPS Secrets
  -> GitHub/App, database, provider and identity credential exposure
```

A separate public MinIO/S3 path exposed:

- bucket inventory;
- CNPg database backups and WAL segments;
- application data;
- Outline wiki exports.

The S3 exposure was substantial, but the live cluster/credential breakthrough came from the
Grafana admin path.

## Corrected incident model

The original timeline contained three material errors, corrected on 2026-11-28 and 2026-11-29:

1. The age key was stolen through the authenticated Grafana Kubernetes datasource at
   `21:03:42Z`; it was not present in S3 or obtained from a host.
2. The initial decisive Grafana access was an authenticated local admin login, not anonymous
   Viewer access.
3. The VictoriaLogs `github_pat_` result did not prove that a live GitHub PAT was harvested from
   logs. No valid GitHub-token log match was found for the incident day. The PATs were obtained
   after the age-key theft enabled SOPS decryption.

## Cluster objects directly implicated

| Object | Incident finding or remediation |
|---|---|
| `flux-system/sops-age` | Read through Grafana at 21:03:42Z; age key rotated and all SOPS files re-keyed |
| `monitoring/grafana` | Compromised local admin account and datasource proxy used for Secret reads |
| `grafana` RBAC | Originally cluster-wide Secret reads; now removed from the chart and replaced by a configmap-only role |
| Kubernetes API datasource | Cluster-wide Secret reads; later namespace/Secret/Job writes through an attacker-created datasource |
| `prl-ldap-20261125t2118z` | Attacker-created namespace containing a Secret and LDAP validation Jobs |
| `monitoring/vlsingle-victoria-metrics` | Datasource proxy allowed access to VictoriaLogs and Kubernetes API |
| MinIO `cnpg-5wxuej` | Publicly listable during the incident; historical backup prefixes must be treated as exposed |
| `networking/openldap` | Attacker attempted LDAP/Vaultwarden credential validation through the attacker namespace |
| Authelia/OpenLDAP | Local one-factor credential reuse allowed the 15:51Z login |
| GitHub Actions runners | Runner SA token had pod/exec and Secret capabilities |
| Kyverno secret-sync policies | Automatically copied database Secrets into the attacker-created namespace |
| Traefik dashboard/API | Insecure dashboard/API endpoint was an additional internal exposure surface |

## Completed remediation recorded from 1371–1376

### Incident containment and credentials

- SOPS age key reissued and all SOPS files re-keyed.
- Compromised GitHub user PATs revoked.
- GitHub App keys replaced/verified where consumers are known.
- Postgres, MariaDB, Redis/Valkey, MinIO service accounts, database roles and numerous application
  signing/encryption secrets were rotated.
- Grafana anonymous access disabled and Grafana ingress moved behind Authelia.
- Grafana local admin password force-rotated in the existing Grafana database user; the earlier
  SOPS-only change had not updated the existing user.
- Grafana sessions revoked after the forced password change.
- PGAdmin default password rotated because it reused the leaked value.
- Authelia Duo Auth API secret re-rotated on 2026-11-29 after audit found the old value in a local
  plaintext backup; `/tmp/duo` was shredded and Authelia restarted.

### MinIO/S3 and backups

- Public S3 anonymous enumeration now returns `403 AccessDenied` for both the root and
  `cnpg-5wxuej`.
- Unused MinIO service accounts and bucket policies removed.
- CNPg bucket made private; absence of a bucket-policy audit trail means old backup prefixes remain
  treated as exposed.
- Pre-hardening etcd snapshot captured on 2026-11-29; this is the rollback baseline while etcd
  quorum maintenance is pending.
- Longhorn backup target and weekly recurring backup created with Kopia server authentication fixed.

### Grafana and Kubernetes RBAC

- `grafana` ClusterRole removed and the chart-managed cluster RBAC disabled.
- Replacement `grafana-dashboards` ClusterRole is configmap `get/watch/list` only.
- Verified live that the Grafana ServiceAccount can no longer get Secrets but can still list
  ConfigMaps.
- A weekly cluster RBAC audit Job was added to inventory cluster-admin bindings and check
  runner/Grafana `can-i` permissions.

### Kyverno and the incident write primitive

- Kyverno ClusterPolicy `restrict-db-secret-sync-label` is enforced.
- The policy denies the `kao.family/db-secret-sync` label, closing the automatic Secret-clone path
  into attacker-controlled namespaces.
- Attacker-created Grafana datasource and its namespace/Secret/Job objects were identified and
  removed.

### Runners

- All Actions Runner Controller runner HelmReleases were suspended ahead of retirement.
- Runner deployments now use:
  - `automountServiceAccountToken: false`;
  - `ACTIONS_RUNNER_REQUIRE_JOB_CONTAINER: "true"`.
- The privileged runner SA pattern—cluster pod/exec and Secret access—is the root cluster write
  primitive and must not return without a scoped replacement design.

### Identity and Authelia

- Authelia runs as three replicas with a PodDisruptionBudget and SA token automount disabled.
- OpenLDAP was rebuilt to a production shape with pinned image, TLS/StartTLS, no public ingress,
  internal CA-backed certificates and PVC persistence.
- LDAP cutover phase 1 migrated the directory structure, users, groups and memberships to the new
  OpenLDAP.
- A break-glass Authelia instance was added: NAS-bound, 1FA-only, PostgreSQL-backed, ClusterIP-only,
  no OIDC/notifier exposure.
- Session state moved to Longhorn-backed Valkey AOF persistence.
- Authelia LDAP ingress hygiene: the dead `ldap2` route was deleted.
- The incident chain explicitly corrected the old assumption that the actor never logged into
  Authelia: it used a reused local password at 15:44Z/15:51Z.

### Networking and other incident-adjacent hardening

- Traefik insecure dashboard/API access was closed; dashboard ingress and orphan rule were removed.
- SMTP relay was replaced with a NetworkPolicy-bounded decke/smtprelay deployment; it is not yet
  pointed at a rotating upstream provider.
- Gitleaks 8.30.1 was added to pre-commit/CI and a weekly scan. Live credential-bearing docs/config
  were removed from HEAD and ignored, though historical findings remain in Git history until
  rewriting.
- A Cilium default-deny network experiment caused two outages and was removed. No cluster-wide
  Cilium NetworkPolicy is left enabled; RBAC remains the primary containment control pending a
  dedicated verification harness.

## Outstanding remediation

1. Change the Synology OpenLDAP/Authelia `lenaxia` password and every account that reused the leaked
   value. This is now the highest-priority remaining credential action.
2. Complete the OpenLDAP cutover:
   - reset and migrate passwords safely;
   - finish service-account migration;
   - hard-disable anonymous binding;
   - decide and configure read-replica behavior.
3. Reset MFA factors and delete/re-enroll identity devices.
4. Complete the GitHub Support request to remove the deleted dangling commit.
5. Rotate/reissue remaining SMTP, App and provider credentials; verify their consumers.
6. Purge MinIO backup sets containing pre-rotation credentials and re-audit all bucket policies.
7. Reissue Talos CA/`talsecret`; historical Talos machine-config/PKI files were found in Git history
   and must be treated as exposed until the CA is rotated.
8. Rejoin `cp-01`/restore etcd quorum, then defrag and purge stale Secrets from etcd snapshots.
9. Redesign the runner privilege model rather than restoring the old cluster-wide runner SA role.
10. Complete backup restore drills and maintenance calendar.
11. Split SOPS age recipients by secret scope in a dedicated session.
12. Revisit tier-1 NetworkPolicy and Traefik forwarded-header tightening with explicit live
    verification.

## LiteLLM incident validation — 2026-11-29

During the rotation work, the `home/litellm` deployment and `glm-5.3` route were verified:

- internal `/v1/chat/completions` with `glm-5.3` returned HTTP 200;
- public `/v1/chat/completions` with the current `OPENAI_API_KEY` returned HTTP 200;
- public Anthropic-compatible `/v1/messages` with `glm-5.3` returned HTTP 200;
- the LiteLLM UI/admin credential was rotated and its salt key regenerated;
- a client-side token/authorization error should be treated as a stale client credential unless the
  same request succeeds from the validated configuration.

## Evidence and related records

- goKore `1371` — detailed incident timeline and evidence.
- goKore `1372` — rotation checklist.
- goKore `1373` — remote hardening execution and verification.
- goKore `1374` — autonomous hardening round 2.
- goKore `1375` — canonical full compromise chain.
- goKore `1375` — home/LDAP phase 1 record.
- goKore `1376` — plans 02/03/04/06 and Cilium postmortem.
- Local operator plan: `~/secret-rotation-plan-20261126.md`.
- Local redacted evidence: `~/incident-evidence-redacted/`.
- Talos remediation commits are recorded in those documents rather than duplicating commit IDs here.
