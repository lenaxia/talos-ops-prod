# Security incident worklog — 2026-11-25

**Status:** contained; credential rotation and cleanup continuing  
**Canonical private evidence:** goKore worklogs `1371` and `1375`  
**Cluster repository impact:** this repository contains application configuration and SOPS ciphertext  
**Sanitization:** no credential values, session cookies, tokens or decoded Secrets are recorded here

## Purpose

This file is the cluster-repository record of the 2026-11-25 incident so that
`talos-ops-prod` contains a directly associated worklog rather than relying only on
external/private documentation.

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

The original worklog contained three material errors, corrected on 2026-11-28 and 2026-11-29:

1. The age key was stolen through the authenticated Grafana Kubernetes datasource at
   `21:03:42Z`; it was not present in S3 or obtained from a host.
2. The initial decisive Grafana access was an authenticated local admin login, not anonymous
   Viewer access.
3. The VictoriaLogs `github_pat_` result did not prove that a live GitHub PAT was harvested from
   logs. No valid GitHub-token log match was found for the incident day. The PATs were obtained
   after the age-key theft enabled SOPS decryption.

## Cluster objects directly implicated

| Object | Incident finding |
|---|---|
| `flux-system/sops-age` | Read through Grafana at 21:03:42Z; age key rotated and all SOPS files re-keyed |
| `monitoring/grafana` | Compromised local admin account and datasource proxy used for Secret reads |
| Kubernetes API datasource | Cluster-wide Secret reads; later namespace/Secret/Job writes through an attacker-created datasource |
| `prl-ldap-20261125t2118z` | Attacker-created namespace containing a Secret and LDAP validation Jobs |
| `monitoring/vlsingle-victoria-metrics` | Datasource proxy allowed access to VictoriaLogs and Kubernetes API |
| MinIO `cnpg-5wxuej` | Publicly listable during the incident; historical backup prefixes must be treated as exposed |

## Completed remediation recorded from this repository

- SOPS age key reissued and all SOPS secret files re-encrypted.
- `monitoring/grafana` now disables anonymous access and sits behind Authelia.
- Grafana local admin credential was force-rotated in its database. A prior SOPS-only change did not
  update the pre-existing Grafana user and was corrected on 2026-11-29.
- Grafana sessions were revoked after the credential change.
- PGAdmin's default password was rotated after discovery of reuse.
- Authelia Duo Auth API key was re-rotated on 2026-11-29 after an operator audit found the current
  key in a plaintext backup.
- Public MinIO bucket policies were narrowed; the CNPg bucket is private. No historical bucket-policy
  audit trail exists, so prior CNPg contents must be treated as exposed.
- Compromised GitHub user PATs were revoked.
- GitHub App keys were replaced/verified where the consumer path is known.
- Database and application secrets were rotated broadly, including Postgres roles, MariaDB and Redis.

## Outstanding remediation

1. Reduce the `grafana` ServiceAccount/ClusterRole from cluster-wide Secret `get/list/watch` access.
2. Change the OpenLDAP/Authelia `lenaxia` password and all accounts that reused the leaked value;
   the old value is presumed compromised.
3. Reset MFA factors and delete/re-enroll identity devices.
4. Finish GitHub Support cleanup of the deleted dangling commit.
5. Audit and rotate remaining provider and application credentials.
6. Purge MinIO backup sets that pre-date credential rotation.
7. Reissue Talos CA/`talsecret` and defrag/purge etcd after `cp-01` rejoins.
8. Re-audit all MinIO bucket anonymous policies, not just CNPg.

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
- goKore `1375` — canonical full compromise chain.
- Local operator plan: `~/secret-rotation-plan-20261126.md`.
- Local redacted evidence: `~/incident-evidence-redacted/`.
- Talos remediation commits are recorded in those documents rather than duplicating commit IDs here.
