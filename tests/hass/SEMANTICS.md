# Harness semantic-parity audit

The harness pins HA **2026.10.2** (the exact version pytest-homeassistant-
custom-component 0.13.373 requires) while the cluster runs **2026.9.4**
(`ghcr.io/lenaxia/home-assistant`, helm-release.yaml). This audit verifies
the HA behaviors the test suite depends on are identical between the two,
so version skew cannot silently invalidate test results.

Audit date: 2026-10-05, performed against tag **2026.9.4** (all five audited
files are also byte-identical between 2026.9.3 and 2026.9.4, so conclusions
carry across patch releases in that series). **Re-run this audit whenever
either version changes.** Method: fetch the deployed tag's source from
`home-assistant/core` and diff against the installed harness copy.

Re-audit 2026-12-03 (harness 2026.2.3 -> 2026.10.2, against deployed
**2026.9.4**): all five semantics unchanged. 2026.10.2 migrates schema
validation from voluptuous to `probatio` (marker/schema renames only) and
adds a `CONFIGURATION_ERRORS` classification in `helpers/script.py` (stops
scripts under `continue_on_error` for config-type errors) — neither touches
the audited behaviors. Row 1's OR-case sits at L127 in 2026.10.2 with an
explicit comment; row 5's mechanism is unchanged (`_ConditionFail(_HaltScript)`
raised at L824, caught per-branch at L524).

| # | Semantic | File(s) | 2026.2.3 | 2026.9.3 | Verdict |
|---|---|---|---|---|---|
| 1 | `condition: sun` with `after: sunset` + `before: sunrise` in ONE condition OR-s the midnight wrap | `components/sun/condition.py` | OR-case at L85 | OR-case at L127 | identical |
| 2 | `numeric_state` evaluates an `attribute` (covers expose position only as attribute) | `helpers/condition.py` | attribute supported | attribute supported | identical |
| 3 | State-identical write (same state+attributes, no `force_update`) emits no `state_changed` and preserves `last_changed` — debounce and watchdog tests hinge on this | `core.py` StateMachine | `same_state`/`same_attr`/`last_changed` logic | same, verbatim | identical |
| 4 | State-trigger `for:` timer resets on re-edge | `components/homeassistant/triggers/state.py` | for-timer attach/cancel logic | diff clean | identical |
| 5 | A condition inside `if/then` halts only that branch (`_ConditionFail`), not the parent sequence | `helpers/script.py` | `_ConditionFail` subclass of `_HaltScript`, caught per-branch | same mechanism (L419/L511) | identical |

Known gap NOT testable at state-machine level: a bed mat stuck **on** while
its owner is actually up is indistinguishable from "in bed" — the nightlight
correctly lights nothing for that person. Fix is physical (bedside sensors),
not logical; see the package header's notes on `side_debounce`.
