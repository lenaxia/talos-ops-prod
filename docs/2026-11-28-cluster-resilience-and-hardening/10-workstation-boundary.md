# Plan 10 — Operator workstation boundary

**Date:** 2026-11-29
**Status:** stub — generic; live-state detail lives in the private master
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
