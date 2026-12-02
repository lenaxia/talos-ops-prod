# Plan 09 — Control-plane quorum restoration (Phase 0a)

**Date:** 2026-11-29
**Status 2026-12-02:** COMPLETE. cp-01's RAM was replaced; after one flap cycle
during bring-up (crashed ~2 min after first Ready — watch for recurrence), the
node came up stable but its disk held etcd data from the PRE-recovery cluster
(cluster-ID mismatch against the live cluster, which had been re-bootstrapped
after the 2026-07 quorum loss). Fix: pre-flight etcd snapshot off-cluster
(hash 45d5b938, rev 1101750883), then
`talosctl reset --graceful=false --system-labels-to-wipe EPHEMERAL --reboot`
(wipes /var/lib/etcd, keeps STATE/identity) — the node then auto-joined as a NEW
voting member (6ca942511e3a6ccc). Live state: three members (cp-00, cp-01,
cp-02), raft index/applied in sync, no alarms, all control-plane static pods
running, node Ready and schedulable. Post-restore step 1 EXECUTED same session:
etcd defrag on all three members, leader forfeited first (662 MB → 207 MB each,
100% in use) — the 1372 §5 plaintext-Secret-byte purge is done. FOLLOW-UP RESOLVED (2026-12-01): the "cluster ID mismatch" warnings (member
7b7739c522a256a5, foreign cluster d07cc8395f9feb0d — the PRE-cutover cluster)
were a TRANSIENT: cp-01's first boot after the RAM fix came up with its old
etcd data and hammered cp-00's peer port for ~1 minute (644 rejects) before
the wipe/rejoin. Zero warnings since; nothing to hunt. talosctl notes:
`etcd member list` does not exist on this client build (use `etcd members`);
etcd status/alarms need node IPs, not hostnames (gRPC name resolution fails). **The HARD GATE
below is LIFTED** — node-roll work, the plan 08 secretbox rollout + rewrite, and
the plan 05 Phase 4 offline escrow are unblocked.**Prerequisite:** physical access to the cluster site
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
