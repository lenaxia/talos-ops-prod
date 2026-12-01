# Plan 01 — OpenLDAP, Authelia password reset, and one identity source

**Status 2026-12-01:** Directory layer done — OpenLDAP v2 replication pair live
(plan 02; 20 users verified on both members), all 16 OIDC client secrets rotated
to argon2id digests after the incident, and the SMTP relay (plan 07) is live with
Authelia's notifier wired to it — password reset is unblocked at the transport
layer (end-to-end reset flow not yet user-verified). Remaining, user-gated: LDAP
password-hash migration, Authelia flip to the in-cluster LDAP, MFA re-enrollment.

**Goal:** remove Synology from the normal authentication path, make OpenLDAP the durable directory, and allow Authelia users to reset passwords without maintaining a second set of user passwords or Traefik basic-auth credentials.

## Current state and why it conflicts with the requirement

Current Authelia uses:

```yaml
authentication_backend:
  ldap:
    address: 'ldap://${NAS_ADDR}'
    start_tls: false
```

Current in-cluster OpenLDAP:

- image tag: `latest`
- replication disabled
- `LDAP_READONLY_USER: true`
- exposed through an HTTP Ingress on port 389
- primary hard-coded to the NAS
- no TLS configuration or NetworkPolicy

Jellyfin also binds directly to the NAS on port 389.

Consequences:

- NAS outage = directory and login outage
- no user-password synchronization model
- LDAP credentials remain plaintext on the network
- password reset is not reliably supported
- no OpenLDAP HA
- no firewall boundary around the directory

## Target design

```text
users/groups
     ↓
OpenLDAP primary (read/write)
OpenLDAP replica (read)
     ↓
Authelia LDAP backend + password reset
Jellyfin LDAP
Vaultwarden LDAP
PiKVM LDAP
Guacamole LDAP
Home Assistant LDAP
Synology: file share only, LDAP disabled
```

The design deliberately uses one directory and native app authentication. Do not add:

- Authelia file users;
- Traefik `authsecret` basic-auth credentials;
- a second local admin password for every emergency app;
- manual user synchronization between OpenLDAP and Authelia.

## 1. Inventory and export the current directory

From a controlled workstation:

```bash
export KUBECONFIG=/home/ubuntu/workspace/talos-ops-prod/kubeconfig

ldapsearch -H ldaps://192.168.0.120:636 \
  -D 'uid=readonly,cn=users,dc=kao,dc=family' \
  -W \
  -b 'dc=kao,dc=family' \
  '(objectClass=*)' \
  -LLL > /tmp/ldap-export.ldif
```

If TLS is not available on the NAS, temporarily bind on the trusted management network and treat the export as sensitive:

```bash
ldapsearch -H ldap://192.168.0.120 \
  -D 'uid=readonly,cn=users,dc=kao,dc=family' \
  -W \
  -b 'dc=kao,dc=family' \
  '(objectClass=*)' \
  -LLL > /tmp/ldap-export.ldif
```

`userPassword` values are salted hashes — carry them through the migration so family
passwords survive the cutover (framework T8: a forced family-wide password reset is the
worse outcome). The exported file is still secret material:

- chmod `0600`
- do not commit it
- do not print it
- shred it after import and verification

Preferred migration:

1. export entries including `userPassword` hashes;
2. import into the new OpenLDAP (SSHA hashes import cleanly);
3. verify one real user login through Authelia;
4. fall back to temporary-password mode only if hash formats prove incompatible.

Use an offline temporary LDAP container to inspect and transform the LDIF first:

```bash
python3 - <<'PY'
from pathlib import Path
p = Path('/tmp/ldap-export.ldif')
print('entries:', p.read_text().count('dn:'))
print('posixAccount:', p.read_text().count('objectClass: posixAccount'))
print('posixGroup:', p.read_text().count('objectClass: posixGroup'))
PY
```

## 2. Define the directory structure

Base DN remains:

```text
dc=kao,dc=family
```

Use:

```text
cn=users,dc=kao,dc=family
cn=groups,dc=kao,dc=family
cn=services,dc=kao,dc=family
```

Minimum groups:

```text
cn=administrators,cn=groups,dc=kao,dc=family
cn=kaofamily,cn=groups,dc=kao,dc=family
cn=bitwarden,cn=groups,dc=kao,dc=family
cn=plexaccess,cn=groups,dc=kao,dc=family
cn=ci,cn=groups,dc=kao,dc=family
```

Minimum service accounts:

```text
uid=authelia-bind,cn=services,dc=kao,dc=family
uid=jellyfin-bind,cn=services,dc=kao,dc=family
uid=vaultwarden-bind,cn=services,dc=kao,dc=family
uid=pikvm-bind,cn=services,dc=kao,dc=family
uid=guacamole-bind,cn=services,dc=kao,dc=family
uid=homeassistant-bind,cn=services,dc=kao,dc=family
```

Do not reuse `authelia-bind` elsewhere. Separate accounts make access auditing and revocation possible.

## 3. Build a production OpenLDAP deployment

Replace the current single app-template deployment with two stable StatefulSet pods or two Deployments with persistent volumes. For maintenance balance, two pods are enough:

- `openldap-0`: writable provider
- `openldap-1`: read-only consumer

Use a pinned image digest. Do not use `latest`.

Required features:

- TLS on 636
- StartTLS on 389 or disable 389 entirely
- `cn=config`
- `ppolicy` module
- `syncrep` replication
- persistent Longhorn storage
- internal CA certificate
- resource limits
- liveness/readiness probes
- no Ingress
- no anonymous bind
- no default `LDAP_READONLY_USER`

Use a ConfigMap for schema/base LDIF and a SOPS Secret for administrative and service-account credentials.

### Example topology

```yaml
apiVersion: v1
kind: Service
metadata:
  name: openldap-write
  namespace: utilities
spec:
  clusterIP: None
  selector:
    app.kubernetes.io/name: openldap
    openldap.role: primary
  ports:
    - name: ldaps
      port: 636
      targetPort: 636
---
apiVersion: v1
kind: Service
metadata:
  name: openldap-read
  namespace: utilities
spec:
  selector:
    app.kubernetes.io/name: openldap
  ports:
    - name: ldaps
      port: 636
      targetPort: 636
```

The write Service must resolve only to the current primary. If using `osixia/openldap`, enable:

```yaml
LDAP_REPLICATION: "true"
LDAP_REPLICATION_HOSTS: "#SECRET_LDAP_REPLICATION_HOSTS#"
LDAP_REPLICATION_BASE: "dc=kao,dc=family"
```

Do not put replication hosts in a plain ConfigMap if the values are sensitive; a non-secret internal DNS name is fine.

## 4. TLS certificate

Create an internal cert-manager CA and certificate:

```yaml
apiVersion: cert-manager.io/v1
kind: Certificate
metadata:
  name: openldap
  namespace: utilities
spec:
  secretName: openldap-tls
  dnsNames:
    - openldap-write
    - openldap-write.utilities.svc.cluster.local
    - openldap-write.utilities.svc
    - openldap-read
    - openldap-read.utilities.svc.cluster.local
  issuerRef:
    name: internal-ca
    kind: ClusterIssuer
```

Mount the CA into consumers. The LDAP address must use a name in the certificate SAN; do not connect via an IP and disable verification.

```yaml
address: 'ldaps://openldap-write.utilities.svc.cluster.local:636'
start_tls: false
tls:
  server_name: openldap-write.utilities.svc.cluster.local
  skip_verify: false
  minimum_version: TLS1.2
```

## 5. LDIF import and password policy

Create:

- base/organizational entries
- groups
- users
- service accounts
- password policy overlay
- ACLs

Important ACL:

- service accounts can search/read their intended subtree;
- normal users can modify their own `userPassword` and mail attribute;
- service accounts can read entries but cannot delete users or modify groups;
- directory admin is separate from Authelia bind account.

Authelia must not bind as the directory administrator.

Password policy:

- minimum length 12
- reject common passwords
- reject user's username/email substring
- use a secret manager rather than calendar rotation
- lockout through Authelia, not solely OpenLDAP ppolicy, so user experience is consistent

Example policy object:

```ldif
dn: cn=ppolicy,ou=policies,dc=kao,dc=family
objectClass: pwdPolicy
pwdAttribute: userPassword
pwdMinLength: 12
pwdCheckQuality: 2
pwdLockout: TRUE
pwdMaxFailure: 5
pwdFailureCountInterval: 300
```

The exact OpenLDAP schema names depend on the selected image/build. Validate in the staging container first.

## 6. Authelia LDAP backend and password reset

Use the same account database as OpenLDAP.

```yaml
authentication_backend:
  password_reset:
    disable: false
    custom_url: ""

  refresh_interval: 5m

  ldap:
    implementation: custom
    address: ldaps://openldap-write.utilities.svc.cluster.local:636
    timeout: 5s
    base_dn: dc=kao,dc=family

    additional_users_dn: cn=users
    users_filter: (&({username_attribute}={input})(objectClass=posixAccount))

    additional_groups_dn: cn=groups
    groups_filter: (&(member={dn})(objectClass=posixGroup))

    attributes:
      username: uid
      group_name: cn
      display_name: displayName
      mail: mail

    user: uid=authelia-bind,cn=services,dc=kao,dc=family
    password:
      path: authentication.ldap.password.txt

password_policy:
  standard:
    enabled: true
    min_length: 12
    max_length: 0
    require_lowercase: true
    require_uppercase: true
    require_number: true
    require_special: false
    zxcvbn:
      enabled: true
      min_score: 3
```

`require_special: false` avoids a second compatibility problem for apps that mishandle symbols; enable it only after testing.

### Identity validation

```yaml
identity_validation:
  reset_password:
    valid_duration: 15m

    secret:
      path: identity_validation.reset_password.jwt.hmac.key
```

The secret already exists in `networking/authelia`; generate a new value after migration.

### SMTP notification

Use the in-cluster SMTP relay described in `07-in-cluster-smtp-relay.md`. Authelia must not receive the upstream provider credential.

```yaml
notifier:
  disable_startup_check: false

  smtp:
    address: submission://smtp-relay.networking.svc.cluster.local:587
    timeout: 10s
    identifier: authelia.thekao.cloud
    subject: "[TheKaoCloud] {title}"
    sender: no-reply@thekao.cloud
```

No username, password, or provider host belongs in the Authelia HelmRelease. The relay owns the one upstream credential.

## 7. Required LDAP capability test

Before enabling reset, test as a low-value account:

```bash
kubectl exec -n utilities sts/openldap-0 -- \
  ldapwhoami -H ldaps://openldap-write.utilities.svc.cluster.local:636 \
  -x -D 'uid=testuser,cn=users,dc=kao,dc=family'
```

Then test modifying one's own password through Authelia portal rather than raw LDAP. Confirm:

1. reset email arrives;
2. token expires after 15 minutes;
3. new password authenticates to Authelia;
4. old password fails;
5. password change is replicated to the read-only node;
6. account lockout works after five bad passwords.

If Authelia can read but cannot modify users, add an OpenLDAP ACL or use a dedicated password-modification account. Do not grant `authelia-bind` write access to groups or service accounts.

## 8. Migrate clients one at a time

Order:

1. Authelia staging
2. Home Assistant staging
3. Vaultwarden LDAP bridge
4. PiKVM
5. Guacamole
6. Jellyfin
7. remaining LDAP consumers

For each client:

- point address to `openldap-write` or `openldap-read`
- switch to LDAPS
- rotate its service account
- authenticate with a test account
- remove any local fallback user that has a copied password
- verify replication delay is acceptable
- update NetworkPolicy

Jellyfin should use the read-only endpoint:

```text
ldaps://openldap-read.utilities.svc.cluster.local:636
```

Jellyfin bind DN:

```text
uid=jellyfin-bind,cn=services,dc=kao,dc=family
```

Vaultwarden LDAP should stop embedding its admin token in the LDAP bridge TOML. Split the deployment into:

- `vaultwarden-ldap-config`
- `vaultwarden-ldap-bind-credentials`
- the existing `utilities/vaultwarden[ADMIN_TOKEN]`

The bridge should receive the bind DN and password through environment/file templates, not one TOML containing both a password and an admin token.

## 9. Decommission Synology LDAP

Only after all clients pass LDAP migration:

1. stop Synology LDAP service;
2. disable port 389/636 at the NAS firewall;
3. keep NAS DSM local admin account for storage administration;
4. disable NAS LDAP service permanently;
5. back up the exported LDIF as encrypted evidence;
6. re-key all LDAP service accounts created during migration;
7. remove `NAS_ADDR` from Authelia config.

Do not leave Synology as a fallback authentication provider; that defeats the single-password requirement and increases attack surface.

## 10. OpenLDAP backups

Export nightly:

```bash
kubectl exec -n utilities sts/openldap-0 -- \
  ldapsearch -x -H ldapi:/// -b dc=kao,dc=family -LLL \
  '(objectClass=*)' \
  > /tmp/openldap-backup.ldif
```

Include `userPassword`: the values are salted hashes, and a restore without them forces
a password reset for every user. The backup is encrypted (next step), which is the
appropriate control for hash confidentiality.

Encrypt the LDIF, upload to the backup bucket with object lock, and test restore monthly.

## Acceptance criteria

- two OpenLDAP pods on different nodes
- 389 closed or StartTLS-required; 636 TLS-only
- no anonymous bind
- no public LDAP Ingress
- service accounts isolated per application
- users/groups managed only in OpenLDAP
- Authelia password reset succeeds against a test account
- new password works in Authelia and all LDAP consumers
- OpenLDAP read replica is usable when primary is cordoned
- NAS is not used by normal login flow
- password reset email uses a rotated provider credential

## Rollback

Migration should be staged with dual-readable LDAP clients only for a short cutover period.

- keep the existing Synology LDAP entry intact during client cutover
- do not import duplicate user names
- keep each consumer config in its own commit
- to roll back one client, restore its previous LDAP address only; do not re-enable Synology for all clients at once
- decommission Synology only after 24 hours of successful login audits
