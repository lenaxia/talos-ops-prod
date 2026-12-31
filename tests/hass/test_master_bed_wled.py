# =============================================================================
# Behavioral tests for the master_bed_wled package — the bedtime state machine.
#
# Four flows:
#   F1 walk-in:   motion + dark + EMPTY bed -> 20% orange-yellow (reacts the
#                 instant the pads clear — no HA-side debounce; the firmware's
#                 pressure hysteresis owns roll-over filtering)
#   F2 goodnight: blinds close + strip off after a 5-minute wind-down, via
#                 any of three paths — room lights off after 20+ min in bed
#                 (reading), 20 min of bed time elapsing in the dark (the
#                 settle clock only runs with the room lights off), or the
#                 21:00 re-arm for early bedtimes
#   F3a night run: past bedtime, a settled sleeper (pad occupied >= 10 min,
#                 single- or both-occupancy) gets up = 5% red; motion while
#                 lit = 10% red
#   F3b return:   that pad back on -> 1 min -> 5% red -> 2 min -> off
#
# The per-segment nightlight package was removed on 2026-12-21 (its gate and
# its tests went with it); this package is the strip's sole owner.
#
# Harness rules (learned in test_deck_wled / test_migrated_automations):
# seed entities BEFORE arming so triggers latch onto real states, move the
# frozen clock before seeding so last_changed lands on the frozen now, arm
# sun explicitly, and never jump backwards past an armed trigger. Script
# `delay` steps resolve against async_fire_time_changed, so tick() drives them.
# =============================================================================
import asyncio

import pytest
import yaml
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from .conftest import (
    BLINDS,
    MAIN_LIGHTS,
    MIKE_MAT,
    PACKAGES_DIR,
    PIR,
    SERENA_MAT,
    WLED_MAIN,
    drain,
    fire_step,
    local,
    targets,
    tick,
)

RED = [255, 0, 0]
GLOW = [255, 170, 50]


@pytest.fixture
def wled_calls(hass: HomeAssistant, light_calls):
    """Pin the instance to Seattle and return the recorded light calls."""
    hass.config.latitude = 47.678796
    hass.config.longitude = -122.374477
    hass.config.elevation = 500
    hass.config.time_zone = "America/Los_Angeles"
    dt_util.set_default_time_zone(dt_util.get_time_zone("America/Los_Angeles"))
    return light_calls


@pytest.fixture
def cover_calls(hass: HomeAssistant):
    """Record cover.close_cover service calls."""
    recorded: list[ServiceCall] = []

    async def close(call: ServiceCall) -> None:
        recorded.append(call)

    hass.services.async_register("cover", "close_cover", close)
    return recorded


async def arm(
    hass: HomeAssistant,
    freezer,
    start,
    *,
    serena_pad: str = "off",
    mike_pad: str = "off",
    wled_main: str = "off",
    main_lights: str = "off",
    blinds_position: int = 80,
) -> None:
    """Freeze the clock at `start`, seed the room, then arm sun + package."""
    freezer.move_to(start)
    hass.states.async_set(PIR, "off")
    hass.states.async_set(SERENA_MAT, serena_pad)
    hass.states.async_set(MIKE_MAT, mike_pad)
    hass.states.async_set(WLED_MAIN, wled_main)
    hass.states.async_set(MAIN_LIGHTS, main_lights)
    hass.states.async_set(
        BLINDS, "open" if blinds_position > 0 else "closed",
        {"current_position": blinds_position},
    )
    await hass.async_block_till_done()

    assert await async_setup_component(hass, "sun", {"sun": {}})
    await hass.async_block_till_done()

    raw = yaml.safe_load((PACKAGES_DIR / "master_bed_wled.yaml").read_text(encoding="utf-8"))
    pkg = raw["master_bed_wled"]
    assert await async_setup_component(hass, "automation", {"automation": pkg["automation"]})
    await hass.async_block_till_done()

    async_fire_time_changed(hass)  # let triggers latch onto the frozen now
    await hass.async_block_till_done()


async def fire_motion(hass: HomeAssistant) -> None:
    hass.states.async_set(PIR, "on")
    await hass.async_block_till_done()


async def walk_to(hass: HomeAssistant, freezer, when) -> None:
    """Jump the frozen clock to `when` and drain HA's timers."""
    freezer.move_to(when)
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


async def walk_step(hass: HomeAssistant, freezer, when) -> None:
    """walk_to() for steps that may START a script entering a delay: drain,
    don't block (block_till_done waits for the script task and deadlocks)."""
    freezer.move_to(when)
    async_fire_time_changed(hass)
    await drain(hass)


# ---------------------------------------------------------------------------
# Registration
# ---------------------------------------------------------------------------

async def test_four_automations_registered(hass, wled_calls, freezer):
    await arm(hass, freezer, local(15))
    assert len(hass.states.async_all("automation")) == 4


# ---------------------------------------------------------------------------
# F1 — walk-in
# ---------------------------------------------------------------------------

async def test_walkin_fires_on_motion_dark_empty_bed(hass, wled_calls, freezer):
    await arm(hass, freezer, local(15))  # Oct 5, 15:00 PDT (day)

    await walk_to(hass, freezer, local(21))  # dark
    await fire_motion(hass)
    await tick(hass, freezer, 2)

    assert len(wled_calls["on"]) == 1
    call = wled_calls["on"][0]
    assert targets(call) == {WLED_MAIN}
    assert call.data["brightness_pct"] == 20
    assert call.data["rgb_color"] == GLOW


async def test_walkin_blocked_in_daylight(hass, wled_calls, freezer):
    await arm(hass, freezer, local(15))

    await fire_motion(hass)
    await tick(hass, freezer, 2)

    assert wled_calls["on"] == []


async def test_walkin_blocked_when_someone_is_in_bed(hass, wled_calls, freezer):
    await arm(hass, freezer, local(15), serena_pad="on")

    await walk_to(hass, freezer, local(21))
    await fire_motion(hass)
    await tick(hass, freezer, 2)

    assert wled_calls["on"] == []


async def test_walkin_fires_after_the_2s_bounce(hass, wled_calls, freezer):
    """Pads clear -> motion: the 2 s bounce filter holds at first, then the
    room lights. Brief occupancy (< the night-run's 10-min settled bar) keeps
    the night-run out of the way, so this is purely the walk-in bounce."""
    await arm(hass, freezer, local(21), serena_pad="on")  # in bed at 21:00

    await walk_to(hass, freezer, local(21, 3))
    hass.states.async_set(SERENA_MAT, "off")  # out of bed at 21:03 (< 10 min)
    await drain(hass)
    await fire_motion(hass)                   # motion the same instant
    await tick(hass, freezer, 1)
    assert wled_calls["on"] == [], "inside the 2 s bounce window"

    hass.states.async_set(PIR, "off")
    await drain(hass)
    await tick(hass, freezer, 3)              # pads empty > 2 s
    await fire_motion(hass)
    await tick(hass, freezer, 2)

    assert len(wled_calls["on"]) == 1
    call = wled_calls["on"][0]
    assert targets(call) == {WLED_MAIN}
    assert call.data["brightness_pct"] == 20
    assert call.data["rgb_color"] == GLOW


async def test_walkin_treats_unavailable_pads_as_empty(hass, wled_calls, freezer):
    await arm(hass, freezer, local(15), serena_pad="unavailable", mike_pad="unavailable")

    await walk_to(hass, freezer, local(21))
    await fire_motion(hass)
    await tick(hass, freezer, 2)

    assert len(wled_calls["on"]) == 1


async def test_walkin_skipped_when_strip_already_on(hass, wled_calls, freezer):
    await arm(hass, freezer, local(21, 20), wled_main="on")

    await walk_to(hass, freezer, local(21, 30))  # pads cleared 10 min: bounce passes
    await fire_motion(hass)
    await tick(hass, freezer, 2)

    # With the 2 s bounce long past, the WALK-IN strip-on guard itself blocks
    # (this is the F1 strip-on coverage). The night-run motion escalation is
    # blocked too — it only escalates an ACTIVE night run (the strip RED),
    # and a strip lit without a night run in progress stays untouched
    # (2026-12-31 rgb guard).
    assert wled_calls["on"] == []


# ---------------------------------------------------------------------------
# F2 — goodnight (three entry paths, one sequence)
# ---------------------------------------------------------------------------

async def test_goodnight_lights_out_path(hass, wled_calls, cover_calls, freezer):
    """Reading in bed with the room lights on, settled 20+ min, lights off:
    blinds close immediately, strip fades out after the 5-minute wind-down."""
    await arm(hass, freezer, local(20, 30), serena_pad="on", main_lights="on")

    await walk_to(hass, freezer, local(21))
    hass.states.async_set(MAIN_LIGHTS, "off")  # lights out at 21:00
    await drain(hass)  # lights_out fires -> script starts, blinds close, 5m delay pending
    assert len(cover_calls) == 1
    assert targets(cover_calls[0]) == {BLINDS}
    assert wled_calls["off"] == []  # wind-down glow still running

    await tick(hass, freezer, 300)  # 5-minute wind-down
    await tick(hass, freezer, 2)
    assert len(wled_calls["off"]) == 1
    assert targets(wled_calls["off"][0]) == {WLED_MAIN}
    assert wled_calls["off"][0].data["transition"] == 3


async def test_goodnight_dark_settle_path(hass, wled_calls, cover_calls, freezer):
    """Got in bed in the dark (walk-in glow still on, room lights never on):
    the settle clock runs with the lights off — blinds at the 20-minute mark,
    strip off 5 minutes after that."""
    await arm(hass, freezer, local(20, 40), wled_main="on", main_lights="off")

    await walk_to(hass, freezer, local(21))
    hass.states.async_set(SERENA_MAT, "on")  # settle clock starts, target 21:20
    await drain(hass)
    await fire_step(hass, freezer, 1200)  # 21:20 — settle fires, blinds close,
    # 5-minute wind-down delay now pending
    assert len(cover_calls) == 1
    assert wled_calls["off"] == []  # wind-down glow still running (return-fade
    # offs carry no transition; only goodnight fades with transition=3)

    await tick(hass, freezer, 300)  # 21:25 — delay completes, strip off, script ends
    await tick(hass, freezer, 2)
    assert len(wled_calls["off"]) == 1
    assert targets(wled_calls["off"][0]) == {WLED_MAIN}
    assert wled_calls["off"][0].data["transition"] == 3


async def test_goodnight_settle_timer_blocked_while_lights_on(hass, wled_calls, cover_calls, freezer):
    """Room lights on = likely still awake: the settle clock does not fire
    while they are on. Hitting the light switch completes it immediately."""
    await arm(hass, freezer, local(20, 50), wled_main="on", main_lights="on")

    hass.states.async_set(SERENA_MAT, "on")  # settle clock target 21:10
    await drain(hass)  # night-run return also arms (strip seeded on): 1m delays pending
    await tick(hass, freezer, 1200)  # 21:10 — lights STILL on
    await tick(hass, freezer, 2)
    assert cover_calls == []
    assert not [c for c in wled_calls["off"] if c.data.get("transition") == 3]

    hass.states.async_set(MAIN_LIGHTS, "off")  # now they go dark
    await drain(hass)  # lights_out fires -> goodnight starts, blinds close
    assert len(cover_calls) == 1  # 20 min in bed -> goodnight immediately

    await tick(hass, freezer, 300)
    await tick(hass, freezer, 2)
    assert len(wled_calls["off"]) == 1


async def test_goodnight_rearm_after_early_bedtime(hass, wled_calls, cover_calls, freezer):
    """Bedtime at 19:30: the reading/settle timers complete before the window
    opens and are blocked; the 21:00 re-arm fires the goodnight instead."""
    await arm(hass, freezer, local(19, 30), serena_pad="on", main_lights="on")

    await tick(hass, freezer, 1200)  # 19:50 — settled trigger fires, lights on
    await tick(hass, freezer, 2)
    assert cover_calls == []

    # lights out at ~19:50 — outside the window, so nothing may fire
    hass.states.async_set(MAIN_LIGHTS, "off")
    await drain(hass)
    await tick(hass, freezer, 310)
    assert cover_calls == []
    assert wled_calls["off"] == []

    await walk_step(hass, freezer, local(21))  # 21:00 re-arm, still in bed
    assert len(cover_calls) == 1  # script started, wind-down delay pending

    await tick(hass, freezer, 300)
    await tick(hass, freezer, 2)
    assert len(wled_calls["off"]) == 1


async def test_goodnight_settles_for_either_pad(hass, wled_calls, cover_calls, freezer):
    await arm(hass, freezer, local(20, 30), mike_pad="on", main_lights="on")

    await walk_to(hass, freezer, local(21))
    hass.states.async_set(MAIN_LIGHTS, "off")  # lights out at 21:00
    await drain(hass)  # goodnight starts, blinds close, 5m delay pending
    assert len(cover_calls) == 1

    await tick(hass, freezer, 300)
    await tick(hass, freezer, 2)
    assert len(wled_calls["off"]) == 1
    assert wled_calls["off"][0].data["transition"] == 3


# ---------------------------------------------------------------------------
# F3a — night run: get-up + motion
# ---------------------------------------------------------------------------

async def test_night_run_getup_lights_5pct_red(hass, wled_calls, freezer):
    # Arm near the window: seeding pads at 15:00 makes the goodnight
    # automation fire incidentally during the 6.5h clock jump (rearm/settle
    # timers land mid-jump and abort on the unregistered cover service).
    # 21:20 keeps the settle for-timer (21:40) and the rearm (next day) out
    # of the walk, while the 10-min settled bar (>= 600 s) is still met.
    await arm(hass, freezer, local(21, 20), serena_pad="on", mike_pad="on")

    await walk_to(hass, freezer, local(21, 30))
    hass.states.async_set(SERENA_MAT, "off")
    await hass.async_block_till_done()
    await tick(hass, freezer, 2)

    assert len(wled_calls["on"]) == 1
    call = wled_calls["on"][0]
    assert targets(call) == {WLED_MAIN}
    assert call.data["brightness_pct"] == 5
    assert call.data["rgb_color"] == RED


async def test_night_run_getup_works_single_occupancy(hass, wled_calls, freezer):
    """Partner away / dog-house / with the kid: one settled sleeper getting
    up is enough for the glow."""
    await arm(hass, freezer, local(21, 20), serena_pad="on", mike_pad="off")

    await walk_to(hass, freezer, local(21, 30))
    hass.states.async_set(SERENA_MAT, "off")
    await hass.async_block_till_done()
    await tick(hass, freezer, 2)

    assert len(wled_calls["on"]) == 1
    assert wled_calls["on"][0].data["brightness_pct"] == 5


async def test_night_run_getup_requires_a_settled_sleeper(hass, wled_calls, freezer):
    """A pad that was only occupied briefly (sat down, got right up) does not
    arm the night-run glow — the sleeper must have been there >= 10 min."""
    await arm(hass, freezer, local(21, 20), serena_pad="off", mike_pad="off")

    await walk_to(hass, freezer, local(21, 30))
    hass.states.async_set(SERENA_MAT, "on")
    await hass.async_block_till_done()
    await tick(hass, freezer, 300)  # only 5 minutes of occupancy
    hass.states.async_set(SERENA_MAT, "off")
    await hass.async_block_till_done()
    await tick(hass, freezer, 2)

    assert wled_calls["on"] == []


async def test_night_run_getup_requires_strip_off(hass, wled_calls, freezer):
    await arm(hass, freezer, local(21, 20), serena_pad="on", mike_pad="on", wled_main="on")

    await walk_to(hass, freezer, local(21, 30))
    hass.states.async_set(SERENA_MAT, "off")
    await hass.async_block_till_done()
    await tick(hass, freezer, 2)

    assert wled_calls["on"] == []


async def test_night_run_motion_escalates_to_10pct(hass, wled_calls, freezer):
    await arm(hass, freezer, local(21, 20), serena_pad="on", mike_pad="on")

    await walk_to(hass, freezer, local(21, 30))
    hass.states.async_set(SERENA_MAT, "off")  # get-up -> 5% red
    await hass.async_block_till_done()
    await tick(hass, freezer, 2)
    assert len(wled_calls["on"]) == 1

    await fire_motion(hass)  # on their feet -> 10% red
    await tick(hass, freezer, 2)
    assert len(wled_calls["on"]) == 2
    assert wled_calls["on"][1].data["brightness_pct"] == 10
    assert wled_calls["on"][1].data["rgb_color"] == RED


async def test_night_run_motion_ignored_when_strip_off(hass, wled_calls, freezer):
    """Motion with both pads occupied and the strip off is an under-cover
    ghost — no escalation."""
    await arm(hass, freezer, local(21, 20), serena_pad="on", mike_pad="on")

    await walk_to(hass, freezer, local(21, 30))
    await fire_motion(hass)
    await tick(hass, freezer, 2)

    assert wled_calls["on"] == []


# ---------------------------------------------------------------------------
# F3b — night run return
# ---------------------------------------------------------------------------

async def test_night_run_return_fades_5pct_then_off(hass, wled_calls, freezer):
    await arm(hass, freezer, local(21, 20), serena_pad="on", mike_pad="on")

    await walk_to(hass, freezer, local(21, 30))
    hass.states.async_set(SERENA_MAT, "off")  # get-up -> 5% red
    await hass.async_block_till_done()
    await tick(hass, freezer, 2)
    assert len(wled_calls["on"]) == 1

    hass.states.async_set(SERENA_MAT, "on")  # back in bed
    await drain(hass)  # return script starts, 1-minute delay pending
    await fire_step(hass, freezer, 60)  # 1 min later -> back to 5% red
    assert len(wled_calls["on"]) == 2
    assert wled_calls["on"][1].data["brightness_pct"] == 5
    assert wled_calls["on"][1].data["rgb_color"] == RED

    await fire_step(hass, freezer, 60)  # 2 min after return -> off, script ends
    assert len(wled_calls["off"]) == 1
    assert targets(wled_calls["off"][0]) == {WLED_MAIN}


async def test_night_run_return_requires_active_run(hass, wled_calls, freezer):
    """A pad re-arming while the strip is off (no night run in progress) does
    nothing."""
    await arm(hass, freezer, local(21, 20), serena_pad="off", mike_pad="on")

    await walk_to(hass, freezer, local(21, 30))
    hass.states.async_set(SERENA_MAT, "on")
    await hass.async_block_till_done()
    await tick(hass, freezer, 120)
    await tick(hass, freezer, 2)

    assert wled_calls["on"] == []
    assert wled_calls["off"] == []


async def test_night_run_getup_bounce_filter(hass, wled_calls, freezer):
    """The 2 s bounce filter on the get-up edge: a real transition fires
    once the pad has been clear for 2 s; shorter flutter never lights."""
    await arm(hass, freezer, local(21, 20), serena_pad="on", mike_pad="on")

    await walk_to(hass, freezer, local(21, 30))
    hass.states.async_set(SERENA_MAT, "off")  # get-up edge
    await hass.async_block_till_done()
    await tick(hass, freezer, 1)              # inside the 2 s window
    assert wled_calls["on"] == []

    await tick(hass, freezer, 2)              # 2 s clear -> fires
    await tick(hass, freezer, 2)
    assert len(wled_calls["on"]) == 1
    assert wled_calls["on"][0].data["brightness_pct"] == 5


async def test_night_run_unavailable_pad_starts_nothing(hass, wled_calls, freezer):
    """A pad going unavailable mid-night is not a get-up transition."""
    await arm(hass, freezer, local(21, 20), serena_pad="on", mike_pad="on")

    await walk_to(hass, freezer, local(21, 30))
    hass.states.async_set(SERENA_MAT, "unavailable")
    await hass.async_block_till_done()
    await tick(hass, freezer, 120)
    await tick(hass, freezer, 2)

    assert wled_calls["on"] == []
