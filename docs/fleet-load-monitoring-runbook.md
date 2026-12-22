# Fleet Load Monitoring Runbook — goKore fleet vs vLLM classifier

**Date:** 2026-12-22 · **Companion to:** goKore rebuild blueprint §4.3 (A/B harness, gate A1) and the 100-bot fleet validation runs.

## The capacity model (declared, from GitOps manifests)

| Component | Deployment | Declared capacity |
|---|---|---|
| goKore fleet | `ragnarok/gokore` HelmRelease, 1 replica, `ghcr.io/lenaxia/gokore:v1.5.0` | `bot_count: 100` (`configmap.yaml`), spawn delay 3 s |
| vLLM classifier | `home/vllm-classifier`, model `classifier` (palmfuture GPTQ-Int4, ~25 GiB + ~41 GiB PLE per card), 2 GPUs (one model per card — model card forbids sliced-TP) | **`--max-num-seqs 16` per GPU → 32 concurrent sequences total**; `--max-model-len 500000`; `gpu-memory-utilization 0.94` |
| rathena target | `ragnarok/rathena/renewal` | Validated at 100 concurrent bot sessions (work log 0891); ~50-session SIGSEGV ceiling applies to LOCAL single-host rathena, not this pod |

**The load shape that matters:** goKore routes ALL THREE LLM tiers (`strong`/`medium`/`weak`) to this single endpoint (`configmap.yaml`: model `classifier` for every tier). At 100 bots: ~5 strategic planner calls/min sustained (20-min cycle), plus reactive chat bursts, plus weak-classifier calls. 32 slots is the ceiling — saturation shows up as *waiting* requests, then fleet-side submit rejections (`FleetWorkSubmitter` PolicyDrop), then "sporadically unresponsive" agents (the Project Sid failure shape at scale).

## What to watch during a fleet run (in priority order)

1. **vLLM queue pressure** — the first thing to saturate:
   ```bash
   kubectl -n home port-forward svc/vllm-classifier 8000:8000 &
   curl -s localhost:8000/metrics | grep -E 'vllm:num_requests_(running|waiting)|vllm:gpu_cache_usage_perc|vllm:request_queue_time_seconds'
   ```
   - `num_requests_running` pinned at 16 per replica + `num_requests_waiting > 0` sustained ⇒ saturated.
   - `gpu_cache_usage_perc > 0.90` ⇒ KV-cache pressure (long contexts will evict; 500k max-model-len means one runaway prompt can eat a card).
2. **Fleet-side drops** (goKore /metrics on port 9090):
   ```bash
   kubectl -n ragnarok port-forward svc/gokore 9090:9090 &
   curl -s localhost:9090/metrics | grep -iE 'llm|submit|drop|queue'
   ```
   - Any sustained submit-drop counter ⇒ the fleet semaphore is rejecting work; the run is measuring starvation, not behavior. Stop and fix capacity first.
3. **Per-bot responsiveness** — `/healthz` readyz gates on packet recency; agents going unresponsive = classifier latency exceeded the game-loop budget.
4. **Pod health**: `kubectl -n home top pod` (vLLM GPU memory vs 0.94 reservation), `kubectl -n ragnarok top pod` (goKore), restarts (`kubectl -n home get pods --sort-by=.status.containerStatuses[0].lastState`).
5. **rathena renewal** during 100-bot runs: `kubectl -n ragnarok logs deploy/rathena-renewal -c server --tail=50` for the deferred-free race signature (see work log 0890 — remote pod is validated to 100, but watch it).

## Population sizing for the A/B runs

- **Meaningful minimum: 30 agents per arm** (below ~100 agents, emergence effects are absent per the OASIS data; 30 also gives the behavior-variance metric enough samples).
- **Meaningful target: 100 agents** — matches `bot_count`, the validated rathena-renewal ceiling, and the production config; no capacity headroom questions.
- **Do not exceed 100 without capacity work first**: raising `--max-num-seqs`, adding a GPU replica, or splitting tiers (weak → a small local model) are the levers, in that order.
- LLM-free (threshold) arm runs offline and needs no cluster — cluster capacity only gates the LLM arm and live fleet runs.

## Alerts (map to Epic 60 observability when wired)

| Signal | Threshold | Action |
|---|---|---|
| vLLM `num_requests_waiting` | > 0 for > 60 s | Reduce fleet size or raise concurrency |
| vLLM `gpu_cache_usage_perc` | > 0.90 sustained | Cap `max-model-len` or prompt sizes |
| goKore submit-drops | > 0 in any window | Stop run — measurement invalid |
| goKore agent unresponsive | > 5% of fleet | Stop run — classifier latency budget blown |
| rathena renewal SIGSEGV | any | Stop run — server-side race (work log 0890) |

## Access note

This runbook assumes kubectl access from the ops environment (talos-ops-prod agents have `kubectl*` allow-listed). The blueprint session's sandbox has no cluster route — capacity numbers above are the *declared* GitOps values; live values need the commands above from an ops session.
