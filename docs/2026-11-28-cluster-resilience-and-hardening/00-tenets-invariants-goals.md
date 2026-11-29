# Plan 00 — Tenets, invariants, and goals

**Date:** 2026-11-29
**Status:** accepted decision framework; where this document conflicts with the README's ordering, this document wins
**Companion context:** incident and rotation worklogs (private); README-LLM.md (repo rules)

**Sanitized public copy.** The private master of this plan set retains the live
violations register and incident evidence. This copy keeps the framework itself;
re-derive current violations by running the invariant checks below.

**Purpose:** every proposal in this plan set — and every future hardening idea — competes
for one operator's attention. This document defines how proposals are weighed, so that
"worth doing" is a testable question rather than a mood. It is derived from the 2026-11-25
incident evidence, not from generic best practice.

## How to use this document

Three categories with different decision roles:

| Category | Role | What happens on conflict |
|---|---|---|
| **Invariants** | Constraints. Violation = open incident, today. | Never traded. Repair first. |
| **Goals** | Measurable end-states. | Every work item must serve at least one. |
| **Tenets** | Preferences for choosing between alternatives. | Rankable; the weaker tenet yields. |

### The weighing test (apply to any proposal)

1. Does it violate any invariant? → fix or reject, regardless of benefit.
2. Which goal does it serve? None → park or reject.
3. Which tenets does it strain (recurring toil, new dependency, availability risk)?
   Which does it strengthen?
4. When the new control itself fails, is the failure graceful and local?

A proposal that passes 1 and 2 but strains T1 (attention budget) must be reshaped to a
smaller version that still serves the goal — or deferred with a written reason.

---

## Tenets

1. **Operator attention is the scarcest resource.** A control whose recurring maintenance
   exceeds its risk reduction is net-negative. Unmaintained complexity decays into
   insecurity faster than no control at all.
2. **We will not prevent initial compromise; we bound what it reaches.** The 2026-11-25
   actor used only our own identities — perimeter/outsider detection already failed once.
   Containment, revocation, and rotation outrank hardening.
3. **Machine credentials are the real attack surface.** The actor never logged in; PATs
   and App keys mint push-capable tokens with no 2FA. Rank work by the power of a
   credential, not by the likability of its abuse.
4. **Assume the repo is public and any secret may already be known.** SOPS-in-Git is a
   convenience, not a vault; a single age key gated every secret in the repository.
   Value comes from making secrets cheap to rotate, not hard to read.
5. **Every credential is a liability with a carrying cost.** If rotation is not scripted,
   it will not happen — the values that went unrotated longest were precisely the ones
   that hurt to rotate.
6. **New moving parts must pay rent.** A new component (ESO, Sentinel, a second
   directory) is justified only by a named pain it removes, and must fail gracefully and
   locally when it breaks.
7. **The cluster is derived state.** Git + escrow + Talos rebuild everything; anything
   live-only is drift waiting to revert (Flux reverts live patches in ~2 minutes).
8. **Family UX degrades gracefully.** Re-login after failover: acceptable. Lost data or
   week-long migrations: not. Controls that buy security by risking data or availability
   (sync replication, aggressive HA) need conscious justification.

---

## Invariants

Violations are open incidents, not backlog items.

| # | Invariant | Check |
|---|---|---|
| INV-1 | No plaintext secret in Git; every `*.sops.yaml` is encrypted | `grep -c "ENC\[" file` + `sops:` block present |
| INV-2 | No secret value in logs, transcripts, or command output | blind helpers only; lengths/hashes/results. Past rotations leaked values through command output — treat every near-miss as evidence |
| INV-3 | Every credential inventoried with consumers + rotation path | consumer-enumeration helper; uninventoried ⇒ unrotatable |
| INV-4 | GitOps is the only writer of cluster state | live-only patch = drift, not a fix |
| INV-5 | Rotations move Git and the server as a pair, verified by real auth | per-service auth-check helpers; "matches Git" proves nothing |
| INV-6 | Recovery paths never depend on the thing being recovered | Vaultwarden ≠ behind Authelia; admin DNS ≠ behind the cluster; auth directory ≠ behind the NAS |
| INV-7 | Containment levers stay tested: runner scale-to-zero, RBAC revoke, repo-private — machine identities revocable ≤30 min | quarterly drill (plan 06 §7) |
| INV-8 | Quorum floors: etcd ≥3 members; HA-critical workloads not pinned below their failure floor | `kubectl get nodes`; etcd member list |
| INV-9 | A backup exists only if restore-tested; a secret is only rotated when auth is verified end-to-end; a dumped secret is neutralized only by rotation/wipe | restore drill + auth checks |
| INV-10 | No unauthenticated ingress to anything holding data or directory contents | ingress audit vs Authelia bypass list |

A live violations register is maintained in the private worklog set. Re-derive it any
time by running the checks above; anything red is Phase 0 work (see the implementation
order at the end of this document).

---

## Goals

Measurable end-states. A work item that serves none of these is rejected or parked.

| # | Goal | Verification |
|---|---|---|
| G1 | **Bounded blast radius:** no single key decrypts all SOPS; no SA has cluster-wide Secret read; no web-tier path reaches the kube-apiserver | query-based audit (plan 04), not inspection |
| G2 | **Revocability:** all machine credentials revoked/rotated ≤30 min | drill-proven |
| G3 | **Authentication survivability:** login survives loss of one pod/node; directory survives NAS loss; admin access survives total cluster loss | plan 02 §7 failover tests + plan 03 access drill |
| G4 | **Rotation economics:** every credential class scriptable-rotatable ≤1 hour; human-only steps documented | rotation scripts per class |
| G5 | **Rebuildability:** full cluster from Git + escrow ≤1 day | restore drill |
| G6 | **Detection floor:** age-key reads, RBAC/ClusterPolicy changes, privileged pods, runner anomalies alert with ≥90-day retention | alert rules + audit pipeline |
| G7 | **Fits the calendar:** recurring security work fits the plan 06 §8 schedule; if it does not fit, it is simplified — never silently skipped | quarterly review evidence |

---

## Non-goals (explicit risk acceptations)

- Zero-downtime for family/media workloads.
- Defending against physical/radio proximity (Z-Wave keys are a standing, risk-accepted deferral).
- Running a SOC; no 24/7 response.
- Preventing initial compromise of the workstation.
- Chasing attribution beyond the recorded candidate channels — controls must work
  regardless of which channel leaked the age key.

---

## Recorded decisions (precedents for future weighing)

| Proposal | Verdict | Deciding rule |
|---|---|---|
| 12 age-key scopes | Reshape: 3–4 scopes (talos/bootstrap, databases, apps, CI) | T1, T6 — 12 ceremonies, 12 escrow copies, per-`ks.yaml` secretRef failure modes; G1 satisfied at 4 |
| Split central `flux/vars/secret.sops.yaml` | **Do** — the vars file is decrypted at the root `apps` Kustomization, so without decomposition the key split delivers nothing | G1 unreachable otherwise |
| NetworkPolicy default-deny everywhere | Tier: `databases`, `networking`, `flux-system`, `monitoring`, `actions-runner-system` + pod→apiserver deny first; app namespaces later | T1 — ~60 apps of recurring toil; INV-6/10 gives the API block directly |
| CNPG sync replicas + supervised updates | Async replication + tested backups (decide consciously if RPO-0 is ever required) | T8 — sync blocks writes when degraded; supervised gates every update on manual action |
| Valkey Sentinel | Single Valkey + fast restart; sessions are ephemeral (worst case: re-login). Reintroduce Sentinel only if failover tests justify it | T6 — this exact component caused the prior login outage; G3 needs login survival, not session survival |
| ESO + Bitwarden Secrets Manager | Optional, last | T1, T6 — new dependency, weakly serves G1 vs. scoped keys + private repo |
| Break-glass Authelia with 1FA | Accept with IP restriction and documented tradeoff | T2, T8 — recovery beats MFA purity when the primary is down |
| Exposed MFA material | Wipe + re-enroll, immediately | INV-9 — exposed TOTP seeds/WebAuthn credentials are neutralized only by wipe + re-enroll, never by rotation |
| Control-plane quorum repair | First, ahead of all plan work, whenever the floor is violated | INV-8 |
| OpenLDAP backup without password hashes | Include (already-salted) hashes in the encrypted backup | T8 — restore-without-passwords = forced family-wide reset, worse than the residual risk |
| Node-disk/LUKS + volume encryption | Defer; wipe-on-decommission instead | T1, T8 — full node rebuilds vs a physical-theft-only threat; secretbox + encrypted backups cover the data paths |
| CNPG→Longhorn storage migration | Defer | G3 met via replica failover; restock-from-backup covers the lost-node case |
| Runner revival | gokore-ci E2E set only | T1, G1 — each live runner set is standing RBAC surface |
| Kyverno secret cloning | Namespace allowlist in Git, not a settable label; ESO cannot replicate cluster-local Secrets | G1 — the label was the incident's amplifier |
| Runtime detection stack (Falco/Tetragon/kube-bench) | Defer; audit-log alerting meets the G6 floor | T1 — each agent is a daemonset plus rule tuning |
| Cosign verification | Drop | T1 — inconsistent upstream coverage, low benefit at this scale |
| Pre-rotation backup pruning | Do, after rotations complete | INV-9 — stale credentials must not persist in multiple places |

---

## Implementation order (recut against this framework)

The original README order (01 → 08) starts with identity work. Under this framework,
open invariant violations come first, then goals in blast-radius order, with tenets
trimming scope at each step.

```text
Phase 0 — close open invariant violations (parallelizable):
   0a  restore control-plane/etcd quorum                (INV-8; new plan doc required)
   0b  close unauthenticated ingress exposure           (INV-10; plan 01 §3 + bypass audit)
   0c  MFA re-enrollment; finish pending provider
       rotations (PAT, App keys, SMTP); GitHub GC
       ticket for the incident's dangling commit        (INV-9, G2)
   0d  root-cause closure, timeboxed: GitHub security
       log push IPs, workstation access review,
       Guacamole SSH key history                        (non-goal 5 bounds the effort)
        ↓
Phase 1 — plan 04: RBAC, runner isolation, Grafana,
       pod→apiserver network deny                     (G1; the incident's actual vectors)
        ↓
Phase 2 — plan 07: SMTP relay                         (small, standalone; unblocks 01)
        ↓
Phase 3 — plan 01: identity/OpenLDAP migration        (INV-6; includes 0b completion)
        ↓
Phase 4 — plan 02 (scoped): Authelia topology/PDB,
       single Valkey, async CNPG                       (G3)
        ↓
Phase 5 — plan 03: recovery access paths              (INV-6, G3)
        ↓
Phase 6 — plan 05 (reshaped): 3–4 age scopes +
       central vars decomposition + private repo +
       values-from cleanup; ESO optional              (G1, G4)
        ↓
Phase 7 — plan 06 (tiered): network policies,
       backups, detection pipeline, calendar           (G6, G7)
        ↓
Phase 8 — plan 08: encryption at rest,
       secret rewrite + etcd defrag                    (gated on 0a)
```

**Phase 0a note (2026-11-29): deferred until physical cluster access is available.**
It gates only etcd-dependent work (defrag, the encryption rollout, node rolls, and
control-plane failover testing); all other phases proceed in the meantime. General rule
whenever operating below the quorum floor: no control-plane restarts, Talos upgrades,
or etcd operations; keep a verified off-cluster etcd snapshot; Flux-level application
changes remain safe.

The incident rotation queue (private worklog) runs in parallel throughout; the runner
`maxRunners` restore stays gated on its completion.

### Reassessment edits (applied 2026-11-29)

| Doc | Change |
|---|---|
| 02 | default to single Valkey (Sentinel only after failover tests justify it); fix the session-Redis snippet to the Authelia 4.39 schema; make CNPG async+backups the stated default; add headless Service if Sentinel is later adopted |
| 03 | correct the Traefik `automountServiceAccountToken: false` recommendation — Traefik watches Ingress/Middleware CRDs via the API; scope RBAC instead of removing the token |
| 04 | add the explicit pod→apiserver network deny; clarify the "remove plaintext from Git history" acceptance criterion (history-rewrite of a public repo vs. detection) |
| 05 | reduce to 3–4 age scopes; add the `flux/vars/secret.sops.yaml` decomposition task; keep the repo-private sequencing as written |
| 06 | fix the Cilium FQDN example (`toFQDNs`, not the proxy-visibility label); PSA `baseline` for `media`; tier the NetworkPolicy rollout; add an ingress/bypass-list audit task |
| 07 | remove the draft fragment in the Kustomization section; verify Mailpit flags against the pinned release; make 24h message expiry mandatory |
| 08 | add rewrite-all-Secrets and etcd defrag steps after enabling encryption; make Phase 0a a hard prerequisite |
| 09 | control-plane quorum restoration + etcd health — stub created (Phase 0a owner) |
| 10 | workstation boundary — stub created |
