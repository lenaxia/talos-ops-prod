# =============================================================================
# Behavioral tests for the going_to_bed package — the motion-tied bedtime
# sequence (stage 1 arrival, stage 2 wind-down, stage 3 lights out).
#
# All three stages key on the master bedroom PIR inside the 21:00-07:00
# window; stage 1 additionally needs the bed empty and the room lights off,
# stages 2/3 need a pad ON and the lights ON (stage 2 dims at 10 min of
# stillness, stage 3 kills the lights at 20 min — escalating escalation).
#
# Harness notes: stages 2/3 arm on the PIR's off-edge, so each test walks
# the PIR on->off and then ticks through the for-windows with fire_step().
# The light stub mirrors state AND attributes, so the dim step's 10%
# brightness lands in the state machine and stage 3 sees the lights "on"
# all the way through. No script delays in this package — plain tick() is
# safe everywhere; fire_step is used for uniformity.
# =============================================================================
import yaml
import pytest
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from .conftest import (
    MAIN_LIGHTS,
    MIKE_MAT,
    PACKAGES_DIR,
    PIR,
    SERENA_MAT,
    drain,
    fire_step,
    local,
    targets,
)


@pytest.fixture
def bed_calls(hass: HomeAssistant, light_calls):
    """Pin the instance to Seattle and return the recorded light calls."""
    return light_calls


async def arm_package(hass: HomeAssistant, freezer, start, *,
                      serena: str = "off", mike: str = "off",
                      lights: str = "off", pir: str = "off") -> None:
    """Freeze the clock, seed the room, arm the package's automations."""
    freezer.move_to(start)
    hass.states.async_set(PIR, pir)
    hass.states.async_set(SERENA_MAT, serena)
    hass.states.async_set(MIKE_MAT, mike)
    hass.states.async_set(MAIN_LIGHTS, lights)
    await hass.async_block_till_done()

    raw = yaml.safe_load((PACKAGES_DIR / "going_to_bed.yaml").read_text(encoding="utf-8"))
    pkg = raw["going_to_bed"]
    assert await async_setup_component(hass, "automation", {"automation": pkg["automation"]})
    await hass.async_block_till_done()

    async_fire_time_changed(hass)  # latch triggers onto the frozen now
    await drain(hass)


# ---------------------------------------------------------------------------
# Registration
# ---------------------------------------------------------------------------

async def test_three_stages_registered(hass, bed_calls, freezer):
    await arm_package(hass, freezer, local(21, 30))
    assert len(hass.states.async_all("automation")) == 3


# ---------------------------------------------------------------------------
# Stage 1 — arrival
# ---------------------------------------------------------------------------

async def test_stage1_lights_room_on_night_motion_empty_bed(hass, bed_calls, freezer):
    await arm_package(hass, freezer, local(21, 30), lights="off")

    await fire_step(hass, freezer, 30)  # pads' seeded off-edge ages past the 2 s bounce
    hass.states.async_set(PIR, "on")
    await drain(hass)

    assert len(bed_calls["on"]) == 1
    call = bed_calls["on"][0]
    assert targets(call) == {MAIN_LIGHTS}
    assert call.data["brightness_pct"] == 30


async def test_stage1_blocked_in_daylight(hass, bed_calls, freezer):
    await arm_package(hass, freezer, local(15))

    hass.states.async_set(PIR, "on")
    await drain(hass)
    assert bed_calls["on"] == []


async def test_stage1_blocked_when_bed_occupied(hass, bed_calls, freezer):
    """A settled sleeper's partner moving around is night_run territory —
    stage 1 must not blast the room lights."""
    await arm_package(hass, freezer, local(21, 30), serena="on")

    hass.states.async_set(PIR, "on")
    await drain(hass)
    assert bed_calls["on"] == []


async def test_stage1_blocked_when_lights_already_on(hass, bed_calls, freezer):
    await arm_package(hass, freezer, local(21, 30), lights="on")

    hass.states.async_set(PIR, "on")
    await drain(hass)
    assert bed_calls["on"] == []


# ---------------------------------------------------------------------------
# Stage 2 — wind-down dim at 10 min of stillness
# ---------------------------------------------------------------------------

async def test_stage2_dims_to_10pct_after_10min_still_in_bed(hass, bed_calls, freezer):
    await arm_package(hass, freezer, local(21, 30), lights="on")

    hass.states.async_set(SERENA_MAT, "on")   # in bed
    await drain(hass)
    hass.states.async_set(PIR, "on")          # last movement
    await drain(hass)
    hass.states.async_set(PIR, "off")         # stillness starts
    await drain(hass)

    await fire_step(hass, freezer, 540)       # 9 min — not yet
    assert bed_calls["on"] == []

    await fire_step(hass, freezer, 120)       # 11 min — dim
    assert len(bed_calls["on"]) == 1
    call = bed_calls["on"][0]
    assert targets(call) == {MAIN_LIGHTS}
    assert call.data["brightness_pct"] == 10
    assert call.data["transition"] == 2


async def test_stage2_blocked_when_bed_empty(hass, bed_calls, freezer):
    """Stillness with nobody in bed is just an empty room — lights are off
    anyway and stage 2 must never fire."""
    await arm_package(hass, freezer, local(21, 30), lights="on")

    hass.states.async_set(PIR, "on")
    await drain(hass)
    hass.states.async_set(PIR, "off")
    await drain(hass)
    await fire_step(hass, freezer, 660)
    assert bed_calls["on"] == []


# ---------------------------------------------------------------------------
# Stage 3 — lights out at 20 min of stillness
# ---------------------------------------------------------------------------

async def test_stage3_lights_out_after_20min_still_in_bed(hass, bed_calls, freezer):
    await arm_package(hass, freezer, local(21, 30), lights="on")

    hass.states.async_set(SERENA_MAT, "on")
    await drain(hass)
    hass.states.async_set(PIR, "on")
    await drain(hass)
    hass.states.async_set(PIR, "off")
    await drain(hass)

    await fire_step(hass, freezer, 660)      # past the 10-minute mark: stage 2 dims
    assert len(bed_calls["on"]) == 1
    dim = [c for c in bed_calls["on"] if c.data.get("brightness_pct") == 10]
    assert len(dim) == 1
    assert dim[0].data["transition"] == 2

    # fire the 20-minute mark SEPARATELY: a single 1200 s fire delivers both
    # for-timers in nondeterministic listener order (on CI stage 3 ran first,
    # turning the lights off before stage 2's conditions were evaluated), so
    # the escalation is asserted stepwise
    await fire_step(hass, freezer, 600)      # the full 20-minute stillness
    assert len(bed_calls["off"]) == 1
    off = bed_calls["off"][0]
    assert targets(off) == {MAIN_LIGHTS}
    assert off.data["transition"] == 3


async def test_stage2_does_not_redispatch_at_target(hass, bed_calls, freezer):
    """A room already sitting at the wind-down level must not be re-dimmed by
    a fresh stillness episode: HA rounds brightness_pct 10 to brightness 26,
    and the stage 2 guard blocks at exactly that level (the re-dim would
    re-light group members individually switched off after the dim)."""
    await arm_package(hass, freezer, local(21, 30), lights="on")

    hass.states.async_set(SERENA_MAT, "on")
    await drain(hass)
    hass.states.async_set(PIR, "on")
    await drain(hass)
    hass.states.async_set(PIR, "off")
    await drain(hass)
    await fire_step(hass, freezer, 660)
    assert len(bed_calls["on"]) == 1            # first dim fires

    hass.states.async_set(PIR, "on")            # a fresh stillness episode
    await drain(hass)
    hass.states.async_set(PIR, "off")
    await drain(hass)
    await fire_step(hass, freezer, 660)
    assert len(bed_calls["on"]) == 1            # no re-dim at the target level


async def test_stage3_blocked_when_lights_off(hass, bed_calls, freezer):
    """The lights-out stage has nothing to do when the room is already dark."""
    await arm_package(hass, freezer, local(21, 30), lights="off")

    hass.states.async_set(SERENA_MAT, "on")
    await drain(hass)
    hass.states.async_set(PIR, "on")
    await drain(hass)
    hass.states.async_set(PIR, "off")
    await drain(hass)
    await fire_step(hass, freezer, 1260)
    assert bed_calls["off"] == []
    assert bed_calls["on"] == []
