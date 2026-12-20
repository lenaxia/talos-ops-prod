# Worklog — litellm auth-storm guard (#2420 class 3, tsk-inky-nectar-squeals)

**Dates:** 2026-12-20

Naming note: the task charter's "NNNN_ sentinel" worklog is filed under THIS
repo's worklog convention (`docs/worklog-YYYYMMDD-topic.md`) — the literal
`NNNN_` prefix is the LLMSafeSpaces `worklogs/` discipline (a bot assigns
numbers post-merge there; this repo has no numbering bot). Renamed from the
first attempt's invented `docs/0001_2026-12-20_…` series so no later lane
mistakes it for an existing convention.

Lane: issue #2420 item 3 — "litellm auth storms via traefik ingress
(unattributed principal)". Lane key `litellm-storm`; worktree
`/workspace/wt-2420-litellm` on `fix/2420-litellm-storm-guard` off
`origin/main`. Vehicle: the design 0080 Lane A phase plan
(design/0080_2026-12-19_2420-stability-residual-classes.md, merged via
LLMSafeSpaces #2422).

## Salvage handoff — verified and REFUSED (foreign state)

The deposition pointer carried `fix/2420-liveness-renewal` @ `d69ed9ab1c06`.
First-hand verification: that branch exists in the **llmsafespaces** repo,
its tip commit claims the "#2420 class-2 lane (liveness-renewal retry/
backoff, tsk-tranquil-sleeper-sweeps)" in COORDINATE.md, and its uncommitted
changes are all `pkg/board/*` liveness files — L2's state, not this lane's.
The issue's own comment (item 5 addendum 2, 2026-12-20) documents exactly
this contamination: the deposition router broadcast L2's exhaustion salvage
onto other rows; workers must verify-and-refuse. This lane's real worktree
was clean at `origin/main` — no litellm-side work existed to inherit. Refused
and recorded here; no foreign files touched (`wt-2420-liveness-renewal` left
untouched).

## Attribution (the evidence chain, all from this repo's own config)

1. **Route walk** — `kubernetes/apps/home/localai/litellm/helm-release.yaml`:
   ingress `ai.${SECRET_DEV_DOMAIN}` (traefik class, ns `home`) → middleware
   chain `networking-chain-authelia@kubernetescrd` → service litellm:4000
   (LoadBalancer, 2 replicas). The chain
   (`networking/traefik/middlewares/middlewares-chains.yaml:46-56`) =
   `middlewares-rate-limit` (avg 500/s burst 1000 — flood scale,
   `middlewares.yaml:73-78`) + `middlewares-secure-headers` +
   `middlewares-authelia` forwardAuth.
2. **Principal inventory** on the public route: authelia-authenticated
   browser users (litellm UI + OIDC); litellm virtual keys
   (`sk-…`, SpendLogs-attributed per key — mamahuhu, librechat, open-webui,
   llmsafespaces-org, Terraform/CI/personal per the rotation runbook); the
   master key; **dead/unknown bearers — unattributed by construction** (no
   VerificationToken row → `401 token_not_found_in_db`, no spend row).
   In-cluster consumers (`litellm.home.svc.cluster.local:4000` — subgen
   dispatcher, the rotator itself) bypass traefik and cannot be the
   traefik-visible storm (design 0080 §1.3 fact 2).
3. **The storming principal, identified from the repo's own incident
   record** (`kubernetes/apps/monitoring/alerts/vmrule.yaml`,
   `LitellmAuthFailureBurst` comment): **external IPs replaying dead keys
   against `ai.thekao.cloud/v1`** — 2026-12-14: ~250 auth exceptions over
   2.5h from **9 IPs**, `GET /v1/models` key-validation loops + `POST
   /v1/chat/completions` spend attempts, all 401, keys killed by the
   leaked-key rotation.
4. **Timing correlation** (the issue's "correlated with model-tier
   application during the #2307 probe window"): the leaked-key rotation ran
   2026-12-13/14 — inside the model-hierarchy probe window (litellm config
   comments: the /mcp `allow_all_keys` hardening "verified live
   post-rotation", dated 2026-12-14; the dead workspace-injected key's
   `token_not_found_in_db` follow-up, same window). The same window carried
   the 0.44.45 model-tier application roll (#2307/#2328) — the fleet's
   scaled provider usage and the credential churn that made replayed keys
   dead share the window, hence the observed correlation. The unattributed
   principal is the replaying external source behind a hash that no longer
   resolves; `GET /v1/models` key-validation loops are the "retrying
   consumer WITHOUT bounded backoff" the charter names (hours-long, no
   backoff, per the alert's own record).
5. **Why "ingress log correlation" alone can't attribute**: accessLog drops
   headers by policy (plan 03, `defaultMode: drop`) and litellm can't
   attribute an auth failure — the design's fix shape (authelia log ↔
   SpendLogs join) is runbooked, not just claimed (see the runbook's new
   section).

## Changes (this worktree)

1. `kubernetes/apps/networking/traefik/middlewares/middlewares.yaml` — NEW
   `middlewares-litellm-rate-limit` (rateLimit avg 10/s, burst 20/s,
   per-source via the default requester-IP keying; real client IP restored
   from Cloudflare through the trustedIPs forwardedHeaders). Sizing note
   in-file: ~2x the Z.AI account-wide ceiling (~8 rps), 100x+ any legit
   per-source peak; the slow replay class (~0.03 rps/IP) is deliberately
   not rate-limitable and is bounded by the armed join + WAF instead.
2. `kubernetes/apps/networking/traefik/middlewares/middlewares-chains.yaml`
   — NEW `chain-authelia-litellm` (both limiters → secure-headers →
   authelia; limiters first to protect authelia too). Additive; one-line
   rollback (revert the ingress annotation).
3. `kubernetes/apps/home/localai/litellm/helm-release.yaml` — the ingress
   annotation swaps to `networking-chain-authelia-litellm@kubernetescrd`
   with the incident citation + rollback lever in-line.
4. `kubernetes/apps/monitoring/alerts/vmrule.yaml` — NEW
   `LitellmEdgeRateLimitShed` (router-level 429s on `router=~".*litellm.*"`,
   same >20/15m threshold): the correlation window stays ARMED after the
   guard lands — a shed storm never reaches the service, so the existing
   service-401 alert goes quiet exactly when the guard works; this arm
   replaces its signal. `addRoutersLabels` is enabled (traefik
   helm-release), so the router label exists.
5. `docs/litellm-key-rotation-runbook.md` — NEW section "Auth-storm
   attribution join (#2420 class 3)": the three-source join (traefik
   accessLog ClientHost ↔ authelia verdicts ↔ litellm SpendLogs/
   `token_not_found` fingerprint), the correlation rule, the WAF hand-off,
   and the 5-step live-verification checklist (also mirrored in the PR
   body as the operator runbook).

## The consumer-side bound (charter leg 2) — why no llmsafespaces change

Design 0080's lane map (owner-approved) marks class 3 as **talos-ops-prod
only**: "Repo A (llmsafespaces): none required for attribution; optional
follow-up if the storming principal is a workspace leg". The verification
walk confirms the workspace legs are already bounded and, per the design's
mechanism analysis, in-cluster provider traffic bypasses this route:

- relay-router per-workspace quota (llmsafespaces
  `helm/templates/llm-relay-router.yaml`): 120 requests / 60s window per
  workspace, already wired via `relayOnlyKeyDelivery.router.quota`.
- the harness-agnostic provider-429 loop (`pkg/agent/provider429.go`):
  bounded 5 attempts, backoff base 2s cap 60s, instructed waits capped
  600s (PR #2314 family).
- auth-class provider errors: fail-fast typed verdict in the B1
  send/settle contract (`tests/harness/sendsettle/suite_test.go`,
  `auth_failure_typed_verbatim` — one attempt, verbatim reason, no loop).
- board failed-attempt re-dispatch: `failureBackoffSeconds` 60 doubling,
  capped 1h, `attemptsCap` 3.

The storming consumer identified by the repo's own incident record is
EXTERNAL (dead-key replay from outside the cluster), so its retries are
bounded at the edge by the new limiter (an unbounded loop sheds into
429-backoff) and at the identity level by the WAF hand-off in the runbook.
No llmsafespaces branch/worktree was needed; `COORDINATE.md` was not
touched.

## Validation (config-simulation — kubectl unavailable, MCP channel revoked)

- YAML parse: all four edited manifests parse clean (python3+pyyaml,
  `yaml.safe_load_all`, 0 errors; documents count as expected).
- Cross-file wiring check (grep-level): the chain's four member names all
  resolve to Middleware CRs declared in `middlewares.yaml`/
  `middlewares-chains.yaml` in namespace `networking`; the ingress
  annotation uses the namespace-prefixed `@kubernetescrd` form this repo
  uses for every cross-namespace Ingress-annotation reference (the
  cross-namespace trap documented in
  `llmsafespaces/app/middleware-preview-ratelimit.yaml` applies to
  IngressRoute `defaultNamespace` refs, not the namespace-prefixed
  annotation form this route already used).
- CI equivalence: the repo's kubeconform lane
  (`.github/workflows/kubeconform.yaml` → `scripts/kubeconform.sh`) runs
  kustomize+`-strict` kubeconform on `kubernetes/**` — the exact surfaces
  touched here are plain `traefik.io/v1alpha1 Middleware` CRs already
  validated by the same lane (the local toolchain lacks kubeconform/
  kustomize/yq, so the strict-schema pass rides CI; parse + structural
  checks done locally).
- Retry-math bound (the "bounded" evidence): limiter worst case per source
  = burst 20 immediately + refill at 10/s (token bucket) — an unbounded
  loop's arrival rate is capped at the edge; downstream (authelia
  forward-auth + litellm auth) sees ≤10 rps per source. Slow-replay class
  unaffected by design (documented in-file + runbook).

## Handoff

- PR to `lenaxia/talos-ops-prod`, Refs #2420 (the issue lives on
  lenaxia/LLMSafeSpaces; the PR body carries the attribution + the
  operator's live-verification runbook). AI reviewer to APPROVED; never
  self-merge (orchestrator merges).
- Phase-2 gate status per design 0080 Lane A: "the storming principal
  identified OR the correlation window armed" — both legs delivered
  (principal class identified from the repo's incident record; the window
  re-armed post-guard via `LitellmEdgeRateLimitShed`). The live-join dry
  run (one real storm walked end-to-end) remains the operator's
  first post-deploy pass — the runbook's checklist is the entry point.

## Review round 0 (AI reviewer, PR #2975)

Verdict CHANGES_REQUESTED, ONE finding (`localai-ks59-robustness`), all
other load-bearing claims verified against the repo's own config (the
reviewer independently confirmed: trustedIPs real-client-IP sourcing,
`addRoutersLabels` metric prerequisite, chain-member resolution, the
8-rps sizing anchor, the vmrule storm record, no secrets hygiene issues).

**The finding (accepted):** `cluster-home-litellm` (kubernetes/apps/home/
localai/ks.yaml:59) declared no dependency on
`cluster-networking-traefik-middlewares`, so an ordering-unlucky sync could
land the swapped ingress annotation BEFORE the chain's Middleware CRs exist
— Traefik errors the router ("middleware does not exist") and the ai. route
404s until the middlewares ks applies. Transient (minutes-scale) but real,
and unacknowledged under an "all additive" framing. The repo's own
precedent (`cluster-networking-traefik-ingresses` dependsOn both
`cluster-networking-traefik` and `cluster-networking-traefik-middlewares`,
networking/traefik/ks.yaml:54-56) already encodes the intended pattern.

**Fix forward (this commit):** `cluster-home-litellm.dependsOn` gains
`cluster-networking-traefik-middlewares`, with the finding cited in-file.

**Recorded follow-up (NOT in this PR):** the reviewer's fix_cost sketch
also names a CI preflight (fail when an ingress annotation references a
middleware chain whose defining Kustomization is not a declared dependency
of the consuming ks). This is a good cross-cutting check but is
scope-inappropriate for a one-lane guard PR — it changes CI semantics for
every ingress in the repo and needs its own false-positive pass (IngressRoute
same-namespace refs, @default forms, health-check-only consumers). Filed
here as the follow-up candidate; the round-0 risk is closed by the
dependsOn fix alone.

**Machinery note:** the first two `review / review` runs cancelled in the
debounce/concurrency legs (exit 127 on the vacuous "Verify review
submitted" leg after a cancelled debounce — the same review-lane machinery
class recorded in llmsafespaces worklog 1424 §7b); the third run completed
clean and posted the round-0 verdict. No review content was lost.

## Review round 1 (AI reviewer, PR #2975)

Verdict **APPROVED** (reviewDecision APPROVED at head `253e9181`; ledger
round 0→status fixed for `localai-ks59-robustness`, no open findings).
The reviewer verified the fix end-to-end: the dependsOn name resolves to
the real ks, both Kustomizations share the `flux-system` namespace
(name-only dependsOn is valid Flux semantics), the middlewares ks depends
on `cluster-networking-traefik` (ordering traefik → middlewares → litellm,
no cycle), and Flux v1's default health assessment gates the dependency on
actual Middleware READINESS, not apply-only. All round-0 verifications
reconfirmed; the workstation (generic-linux) 403 infra flake recovered on
the re-triggered run — final check state 9/9 pass incl. Kubeconform, Flux
Diff ×2, gitleaks, review/approve. The CI-preflight regression-test idea
is ledgered by the reviewer as "recorded as scoped follow-up" (this
worklog's follow-up section above). Handoff: in_review, PR #2975, the
orchestrator merges (never self-merge).
