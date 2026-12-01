# Plan 10 — Operator workstation boundary

**Date:** 2026-11-29
**Status:** runbook + live state (2026-11-30). The workstation is the only holder
of cluster-admin credentials and bootstrap material; everything secret-bearing is
vault- or key-backed, nothing plaintext on disk. Live tooling inventory:
- CLIs via mise: kubectl, flux, helm, talosctl, yq, bws; talosconfig at
  ~/.talos/config; kubeconfig admin certs (~1y expiry — renew per plan 09 §admin).
- sops: three builds installed (brew 3.13.3 keeps --set/--unset flag form;
  /usr/local/bin 3.13.3 does NOT) — scripts pin via SOPS_BIN resolution
  (scripts/rotate-*.sh). Age keys are NOT on disk: `sops-key <scope>` pulls
  BWS-first (machine token — no unlock prompt) with password-vault fallback
  into a /dev/shm TTL file (talos/database/apps/ci scopes; plan 05 §1B).
  ~/.config/direnv/direnvrc (copy of scripts/direnvrc.example) exports
  SOPS_KEY_* per scope, so the per-scope .envrc files select the right key
  on every cd — the daily workflow has zero manual steps.
- Bitwarden: workstation BWS access token at ~/.config/bws/bws-talos-ops-prod.token
  (BWS is the source of truth for ESO-managed provider secrets; break-glass store).
- Rotation dispatch: scripts/rotate-secret.sh (+catalog) is the only sanctioned
  path for secret rotation; blind helpers (set-relay-upstream.sh, rotate-oidc)
  keep values off argv/history/transcripts.
- Boundary rules that bit us before (plan 04): no broad Secret reads for runner/web
  RBAC; kube-state-metrics secrets collector off; audit log alerts on unexpected
  secret reads (SecretReadsUnexpected / SopsAgeKeyRead).
**Status 2026-12-01:** Items 1 (no plaintext age key on any disk — BWS + vault
escrow, local wiped), 3 (Guacamole SSH key scoped and source-restricted), and 6
(transcript hygiene — log redaction covers the cluster side) are done. Remaining:
item 2 (SSH access inventory + re-key) and item 5 (sshd hardening verification).
**Why this exists:** workstation-side leak channels (SSH access from other machines, a
Guacamole-held SSH key, unlogged secret reads) are the plausible path by which the
SOPS age key left the operator environment. Plans 05/08 move the keys off the box; this
plan hardens the box itself so the same channels cannot re-leak the next key.

## Target

1. delete the repo-root `age.key` and the standard SOPS key-file location once
   Bitwarden-based retrieval works (plan 08 §2) — the acceptance criterion is "no
   permanent plaintext age key on any workstation disk";
2. inventory every SSH key with workstation access; revoke all but a named few
   (operator laptop, one recovery key in escrow); re-key anything whose exposure window
   is uncertain;
3. rotate and scope the Guacamole SSH key (plan 03 §D): dedicated workstation user,
   from-address restriction, restricted command/PTY policy if the use case allows;
   treat Guacamole session history as a detection source;
4. rotate workstation user credentials if any appeared in transcripts or history;
5. sshd hardening: key auth only (verify password auth is off), `AllowUsers` for the
   operator and guacamole accounts, source-IP allowlisting on the management network;
6. transcript hygiene (plan 04 §5) applies on the workstation itself: history rotation
   after sensitive operations, shred temporary decrypted files, no secret values in
   AI/LLM tool transcripts;
7. record the root-cause closure items (from the private incident worklog) as executed
   or explicitly accepted-unresolved.

## Acceptance criteria

- no plaintext age key on any workstation disk
- SSH access enumerated, minimized, and re-keyed
- the Guacamole path is scoped, rotated, and treated as a detection source
- root-cause items recorded as closed or accepted-unresolved
- the checks above are repeatable (a small audit script or documented commands)
