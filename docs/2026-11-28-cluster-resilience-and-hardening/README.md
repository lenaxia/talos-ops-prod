# Cluster resilience and hardening — implementation plans

**Date:** 2026-11-28  
**Status (2026-12-01):** largely EXECUTED — each plan's status header carries the
detail. Summary:

| Plan | State |
|---|---|
| 01 identity | directory + OIDC rotation done; reset flow user-gated (LDAP flip, MFA) |
| 02 Authelia/LDAP HA | complete (reworked: osixia v2 replication pair) |
| 03 recovery access | remote-safe subset done |
| 04 RBAC + leak prevention | complete (audit shipping, secret-read alerts, log redaction) |
| 05 scoped SOPS + ESO | complete; offline escrow copy pending physical session |
| 06 network/PSA/backups | complete; promote-to-enforce backlog |
| 07 SMTP relay | complete (smtprelay + SES; deviations recorded in-plan) |
| 08 encryption at rest | complete (secretbox + rewrite + defrag verified); LUKS = recorded deferral |
| 09 quorum restore | complete (2026-12-02: cp-01 rejoined + defrag done; gate lifted) |
| 10 workstation boundary | live runbook; age keys off-disk; SSH inventory pending |
| 11 litellm key auto-rotation | executed 2026-12-02 (revised: handoff Secret + local kubernetes store instead of BWS — PushSecret is create-only); monthly, cutover-verified |
**Companion context:** incident and rotation worklogs (kept private; not in this repository)

These are standalone implementation plans. Each file contains its own prerequisites, commands, acceptance tests, rollback, and maintenance notes.

Every proposal in this set is weighed against [`00-tenets-invariants-goals.md`](./00-tenets-invariants-goals.md) — tenets (weighable preferences), invariants (violations are open incidents), and goals (measurable end-states). Where the ordering below conflicts with that document, the framework wins.

**About this copy (sanitization rule):** this directory may live in a public repository.
It contains target designs, procedures, and current-state facts that are directly
derivable from the public manifests. It must not contain live-cluster state not present
in Git (quorum status, rotation progress, audit retention), incident evidence, private
worklog references, or workstation tooling details — those live in the private master
copy of this plan set.

## Architectural decisions

1. **OpenLDAP becomes the single authentication directory.**
   - Synology is removed from the authentication path.
   - Authelia, Jellyfin, Vaultwarden, PiKVM, Guacamole, and Home Assistant use the same accounts where native LDAP is supported.
   - There is no parallel file-user database and no Traefik basic-auth password to keep synchronized.

2. **Authelia remains the normal user SSO gateway.**
   - Users can reset passwords through the Authelia portal.
   - Authelia writes the new password to OpenLDAP.
   - Password change and reset use one LDAP password attribute.

3. **Critical recovery services do not depend on Authelia.**
   - Vaultwarden uses its native authentication.
   - PiKVM uses its native authentication or direct LDAP.
   - Guacamole uses native/LDAP authentication.
   - Traefik admin access uses IP restriction and is not exposed by default.
   - No Traefik basic-auth credentials are created.

4. **Authelia HA is isolated from Synology, single-replica Redis, and local-disk Postgres.**
   - Authelia uses replicated Valkey and CNPG PostgreSQL.
   - A break-glass Authelia instance can authenticate against LDAP with a local SQLite session store, eliminating Redis as a login dependency during recovery.

5. **Secret material moves away from one global age key.**
   - Phase 1: split age recipients by blast radius.
   - Phase 2: selected provider credentials use Bitwarden Secrets Manager via External Secrets Operator.
   - Phase 3: generated database secrets remain cluster-managed rather than stored repeatedly in Git.
   - Human age keys are stored encrypted in Bitwarden/Vaultwarden and fetched into memory only for editing.

6. **Email uses one in-cluster SMTP relay.**
   - Applications only point at the internal relay.
   - The relay is the sole holder of the upstream provider credential.
   - This eliminates separate SMTP passwords in Authelia, Outline, TinyRSVP, Vaultwarden, and future applications.

7. **Encryption at rest is layered, not assumed.**
   - Enable Kubernetes Secret encryption through Talos.
   - Encrypt node disks and backup volumes.
   - Use tmpfs/`emptyDir: Memory` only for temporary decrypted files.
   - ESO, SOPS, CSI, and tmpfs protect different layers and do not replace etcd/disk encryption.

## Document index

0. [`00-tenets-invariants-goals.md`](./00-tenets-invariants-goals.md)
1. [`01-identity-openldap-authelia-and-password-reset.md`](./01-identity-openldap-authelia-and-password-reset.md)
2. [`02-authelia-valkey-postgresql-high-availability.md`](./02-authelia-valkey-postgresql-high-availability.md)
3. [`03-recovery-access-traefik-vaultwarden-pikvm-guacamole.md`](./03-recovery-access-traefik-vaultwarden-pikvm-guacamole.md)
4. [`04-rbac-runner-isolation-and-secret-leak-prevention.md`](./04-rbac-runner-isolation-and-secret-leak-prevention.md)
5. [`05-sops-age-and-external-secrets-operator.md`](./05-sops-age-and-external-secrets-operator.md)
6. [`06-networking-pod-security-backups-and-operations.md`](./06-networking-pod-security-backups-and-operations.md)
7. [`07-in-cluster-smtp-relay.md`](./07-in-cluster-smtp-relay.md)
8. [`08-encryption-at-rest-age-keys-and-rotation.md`](./08-encryption-at-rest-age-keys-and-rotation.md)
9. [`09-control-plane-quorum-restoration.md`](./09-control-plane-quorum-restoration.md)
10. [`10-workstation-boundary.md`](./10-workstation-boundary.md)

## Global safety rules

- Work one plan at a time.
- Keep DNS, TLS, networking, RBAC, and secret-management changes in separate commits.
- Test a change on a staging workload before changing the production path.
- Do not put a critical service behind a new dependency unless that dependency has an independent recovery path.
- Never inspect a live Secret value with `kubectl -o jsonpath` or a shell pipeline that can echo it.
- Use the blind helpers (metadata-only output: lengths, hashes, booleans, authentication results) — never raw values.
- After each step:
  1. reconcile Flux;
  2. run health checks;
  3. run the auth-failure sweep helper;
  4. test one real login/API flow;
  5. record evidence in a work log.

## Suggested implementation order

Recut 2026-11-29 against the framework in `00-tenets-invariants-goals.md`: open invariant
violations come first, then goals in blast-radius order. The original 01→08 numbering
still names the work; the phases below order it.

```text
Phase 0  close open invariant violations (parallel):
         0a restore control-plane/etcd quorum (plan 09; DEFERRED
            until physical access — gates only etcd-dependent work)
         0b close unauthenticated ingress exposure (LDAP, S3 bypass audit)
         0c MFA re-enrollment + finish pending provider rotations + GitHub GC ticket
         0d root-cause closure (timeboxed)
        ↓
Phase 1  04 RBAC, runner isolation, Grafana, pod→apiserver deny
        ↓
Phase 2  07 SMTP relay (unblocks password reset)
        ↓
Phase 3  01 identity/OpenLDAP
        ↓
Phase 4  02 Authelia dependency trim (scoped)
        ↓
Phase 5  03 recovery access
        ↓
Phase 6  05 scoped SOPS + private repo (reshaped)
        ↓
Phase 7  06 network tiering, backups, operations
        ↓
Phase 8  08 encryption at rest (gated on 0a)
```

The incident rotation queue (private worklog) runs in parallel; nothing above waits on
it except the runner `maxRunners` restore, which stays gated on rotation completion.

Do not enable production password reset until:

- the in-cluster SMTP relay is deployed and tested;
- SMTP credentials have been rotated and tested;
- Authelia can bind and modify an LDAP account;
- password policy and notification templates are configured;
- a real recovery-code/second-factor flow exists for users locked out by a bad email address.
