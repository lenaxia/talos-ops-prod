# Plan 09 — Control-plane quorum restoration (Phase 0a)

**Date:** 2026-11-29
**Status:** runbook + live state (2026-11-30). cp-01 remains OUT of the cluster
since its RAM failure (2026-07 worklog); etcd is a 2-member set on cp-00 + cp-02 —
quorum tolerates ZERO further failures (INV-8 violated). Live facts:
`talosctl --nodes cp-00 etcd member list` → cp-00 98e7c58b91325baa (non-leader,
650MB DB, 224MB in use / 34% — defrag-reclaimable), leader on cp-02, etcd 3.6.7,
no alarms. cp-01 rejoins ONLY after its RAM is replaced. The detailed node-by-node
runbook still lives in the private master; this file carries the gated-work order.

**HARD GATE (2026-11-30):** at two members, quorum tolerates zero failures — do NOT
run `etcd defrag`, the all-Secrets rewrite, or any node-roll work until cp-01 has
rejoined and `etcd member list` shows three healthy members. Plan 09's earlier
"post-restore unblocked" wording applied to the cp-02 recovery only; the Phase 8
etcd work re-gates on full quorum.
**Prerequisite:** physical access to the cluster site
**Gates:** Phase 8 (secretbox rollout, secret rewrite, etcd defrag) and all node-roll work

## When this plan applies

INV-8 is violated — the control plane is below three etcd members. Quorum tolerates
zero further failures: one control-plane reboot is a full-cluster outage. This plan
restores the third member. Re-derive current state with `kubectl get nodes` and the
etcd member list before starting.

## Pre-session checklist

1. fresh off-cluster etcd snapshot, verified — snapshot from a healthy member, copied
   off-cluster, restore-tested in a VM if practical;
2. Talos config, talhelper state, and `talsecret` current in Git + escrow;
3. users warned of possible API blips during the window;
4. etcd status on a healthy member is clean (no alarms) before touching anything.

## Restore procedure (verify commands against the installed Talos version)

1. hardware: rebuild or replace the missing control-plane machine — same IP and
   hostname if the hardware allows;
2. if the old member object still lingers in etcd, remove it from a healthy member
   first: `talosctl -n <healthy-cp> etcd remove-member` (by member ID via etcdctl
   `member list` if by-name fails);
3. boot the new node from the Talos image and apply its machine config
   (talhelper generate → apply);
4. the node joins etcd as the third member automatically per its control-plane config;
5. verify: three Ready nodes, three etcd members, no alarms, API responsive, Flux
   reconciles, workload health checks pass.

## Post-restore gated work (now unblocked, in order)

1. etcd defrag on each member — purges old plaintext Secret bytes from the physical DB;
2. secretbox rollout + rewrite-all-Secrets + defrag again (plan 08);
3. control-plane failover test (plan 02 §7);
4. worker rolls if ever needed (wipe-on-decommission applies to any old disks).

## Acceptance criteria

- `kubectl get nodes` shows all three control planes Ready
- three etcd members, no alarms
- a one-node reboot does not lose quorum
- etcd defrag completed and verified
- INV-8 green; Phase 8 unblocked

## Rollback

If the new node cannot join: leave etcd at its current membership, investigate
config/PKI mismatch offline, re-snapshot before retrying. Never force-remove a healthy
member to "make room" for a join that is failing for another reason.
