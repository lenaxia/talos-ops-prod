# Operator workflows — day-to-day runbook

The working set of commands for running this cluster as one operator.
Tooling: `bw` (Bitwarden CLI), `kore-sops-key` (scripts/), `direnv`,
`sops`, `flux`/`kubectl`, `talosctl`. Cluster access is
`./kubeconfig` from the repo root; Talos via `~/.talos/config`.

## 0. Daily session setup (once per shell or ~8h)

```bash
export BW_SESSION="$(bw unlock --raw)"   # master password + MFA
```

That's it. Everything below auto-resolves keys: `cd` into any scope
directory and direnv points `SOPS_AGE_KEY_FILE` at the right key
(materialized from the vault into `/dev/shm`, RAM-only, TTL 8h —
nothing at rest on disk). If a key expired, the next `cd` re-pulls it.

## 1. Edit an existing secret (the most common workflow)

```bash
cd kubernetes/apps/utilities/vaultwarden/app     # any scope dir
sops edit secret.sops.yaml                       # $EDITOR opens PLAINTEXT
# ... edit values, save — the file re-encrypts on save
git add -A && git commit -m "chore(vaultwarden): rotate X" && git push
```

Flux picks it up within 5m. To force it:

```bash
flux --kubeconfig ../../../../kubeconfig reconcile ks cluster-utilities-vaultwarden --with-source
```

(or `scripts/force-flux-sync.sh` for everything). Verify:

```bash
kubectl --kubeconfig ./kubeconfig get pods -n utilities
kubectl --kubeconfig ./kubeconfig get hr -n utilities
```

Rollback is `git revert` + push — flux reconverges.

## 2. Add a new secret file

```bash
cd kubernetes/apps/<app>/app
sops edit mysecret.sops.yaml     # creation rules pick the key from the path
# fill apiVersion/kind/metadata/stringData, save
```

Then register it in the app's `kustomization.yaml` and reference it in
the HelmRelease (`envFrom.secretRef` or `valuesFrom`), commit, push.
**Never** paste the value into the HelmRelease itself — it's a public
repo.

## 3. Deploy a change and verify

```bash
git push                          # that IS the deploy
flux --kubeconfig ./kubeconfig get ks -A        # all green?
kubectl --kubeconfig ./kubeconfig get pods -A | grep -v Running
```

For a specific app: `kubectl describe hr -n <ns> <name>` shows the
last upgrade error if any. Logs: `kubectl logs -n <ns> deploy/<name>`.

## 4. Cluster health check (morning glance)

```bash
kubectl --kubeconfig ./kubeconfig get ks -A                 # flux: all Ready
kubectl --kubeconfig ./kubeconfig get pods -A | grep -vE 'Running|Completed' | head
kubectl --kubeconfig ./kubeconfig get hr -A | grep -v True   # helmreleases
```

Alerts live in the VMRule `critical-services` (Grafana/vmalert UI);
the same queries work via a vmsingle port-forward:

```bash
kubectl --kubeconfig ./kubeconfig port-forward -n monitoring svc/vmsingle-victoria-metrics 18428:8428
curl -s 'localhost:18428/api/v1/query?query=ALERTS{alertstate="firing"}' | jq '.data.result[].metric'
```

## 5. Rotate a credential

Full reference: docs/secret-rotation-runbook.md.

- **Authelia OIDC client secret** → one command:
  `scripts/rotate-oidc-secret.sh <client-id>` (generates, updates both
  sides, pushes, reconciles).
- **sops-held secret** → workflow 1 (edit + push). Pods using it via
  env/envFrom restart automatically (Stakater Reloader + the central
  `reloader-auto-annotate` Kyverno policy).
- **operator-generated (CNPG/mariadb/redis)** → let the operator do it,
  or trigger it explicitly, e.g. CNPG: annotate the Cluster with
  `postgresql.cnpg.io/forceNewPassword: "true"`. Never hand-edit the
  generated Secret — the operator owns it.

## 6. Emergency / break-glass

- **SSO down:** port-forward the break-glass Authelia
  (`networking/authelia-bg`, 1FA, no OIDC/notifier) and authenticate
  directly: `kubectl port-forward -n networking svc/authelia-bg 9091:9091`.
- **Workstation dead, need to edit secrets:** any machine with `bw` +
  `scripts/kore-sops-key` + `direnv` + the repo. Vault unlock is the
  only gate. (Offline escrow copy: pending plan 05 Phase 4.)
- **Cluster dead:** rebuild = Talos bootstrap + this repo + the four
  age keys (vault/offline). Flux decrypts everything else itself —
  no SaaS dependency.
- **LDAP admin commands:** `kubectl exec -n utilities openldap-0 -- sh`
  then `LDAPTLS_CACERT=/container/services/openldap/assets/certs/ca.crt
  ldapsearch -x -H ldaps://openldap-0.openldap-headless.utilities.svc.cluster.local:6360
  -D "cn=admin,dc=kao,dc=family" -w "$LDAP_ADMIN_PASSWORD" ...`
  (the replica answers too — mirror-mode pair).

## 7. As a user (day to day)

- **Apps/SSO:** browse to any `*.thekao.family` service → Authelia
  login → 2FA. Session persists via Valkey; losing a Valkey pod does
  not log you out.
- **Passwords:** your Bitwarden vault (SaaS) + the in-cluster
  Vaultwarden for the family. Admin panel: `/admin` behind the
  critical-admin chain (LAN/Tailscale only).
- **Admin credentials** for panels (Grafana, pgadmin, Vaultwarden
  admin token): reference copies in the vault, labeled with their
  source file in this repo (git is the source of truth).

## 8. Backups (verify before worrying)

- **Postgres:** `kubectl get backups.postgresql.cnpg.io -n databases | tail`
  — every cluster should show a completed backup from today; barman
  objects land in MinIO `s3://cnpg-*/…`.
- **Kopia (NAS, /volume1/backups/kopia):** check the web UI behind
  Authelia; repo auth = vault item. The snapshot *client* pipeline is
  currently stopped (open item).
- **Vaultwarden:** nightly backup job + restore runbook in
  docs/kopia-restore-runbook.md (restore test pending).

## Common failure modes

| Symptom | First check |
|---|---|
| Change "didn't deploy" | `flux get ks -A` — did the source fetch? `git status` — did you push? |
| helm upgrade stuck/failing on a stateful app | helm refuses upgrades while pods crashloop — fix or teardown+reinstall the HR (see 1377 lessons) |
| `sops` can't decrypt | `echo $SOPS_AGE_KEY_FILE` (direnv loaded?), `bw status` (session alive?) |
| Secret edited but app still has old value | envFrom apps auto-restart via Reloader (policy live since 2026-11-30); volume mounts hot-reload — check `kubectl get pods` for a stuck rollout |
| OIDC login fails after rotation | runbook: docs/secret-rotation-runbook.md — both sides (hash + plaintext) must reconcile |
