# SOPS age-key ceremony secrets (plan 05)

Each `*-age-key.sops.yaml` here is a `flux-system` Secret carrying one
scoped SOPS age private key, **encrypted with the key it carries** (that is
why each file has its own exact-name creation rule at the top of
`.sops.yaml`).

Scopes and their Flux consumers:

| Secret | Scope | Used by |
|---|---|---|
| `talos-age-key` | bootstrap, Talos, flux root (`kubernetes/flux/`, `kubernetes/bootstrap/`, `kubernetes/apps/flux-system/`) | root `cluster` KS, `cluster-apps` talos-scoped patch |
| `database-age-key` | `kubernetes/apps/databases/` | `cluster-apps` databases-scoped patch |
| `apps-age-key` | everything else under `kubernetes/apps/` | `cluster-apps` default patch |
| `ci-age-key` | `kubernetes/apps/actions-runner-system/` | `cluster-apps` ci-scoped patch |

## Why these are not applied by Flux

Chicken-and-egg: Flux needs these keys to decrypt anything, so the keys
cannot be applied through a Kustomization that itself needs decryption.
They are applied manually (like the pre-2026-11 `sops-age` secret, which
was never in git at all — putting them here at least makes a bare-metal
rebuild possible from this repo).

## Bootstrap procedure (rebuild from scratch)

After cloning this repo with the operator escrow keys available:

```bash
for s in talos database apps ci; do
  sops -d kubernetes/flux/config/keys/$s-age-key.sops.yaml | kubectl apply -f -
done
```

Each file decrypts only with its own scope key (escrow). Then reconcile
Flux; every Kustomization's `decryption.secretRef` points at one of these
secrets.

## Operator/escrow keys (workstation)

The scoped private keys live in `~/.config/sops-age/` on the operator
workstation. Each repo scope directory carries a `.envrc` that sets
`SOPS_AGE_KEY_FILE` for that tree (this directory gets the concatenation
of all four, since every file here uses its own key). The variables
honor a `KORE_SOPS_KEY_<SCOPE>` override so a workstation can source
keys from a secret manager instead of disk. Install
`scripts/kore-sops-key` (this repo) to `~/.local/bin` and
`scripts/direnvrc.example` to `~/.config/direnv/direnvrc` — they fill the
overrides on demand from the vault. The escrow plan:
keys move to the vault, workstation copies get shredded after escrow is
verified, and the vault becomes the only at-rest copy outside the
self-encrypted files in this directory. Rotation procedure is
add-then-remove, one scope at a time (plan 05 §1B).
