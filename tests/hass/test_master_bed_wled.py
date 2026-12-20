# =============================================================================
# Behavioral tests for the master_bed_wled package.
#
# Spec: motion in the dark + EMPTY bed -> soft orange-yellow glow on the
# whole strip (WLED_MAIN, the master light); the FIRST pad to read occupied
# continuously for 20 minutes turns it off. The package stands down when the
# nightlight auto toggle is on (that package owns the strip then).
#
# Harness rules (learned in test_deck_wled / test_migrated_automations):
# seed entities BEFORE arming so triggers latch onto real states, move the
# frozen clock before seeding so last_changed lands on the frozen now, arm
# sun explicitly, and never jump backwards past an armed trigger.
# =============================================================================
import pytest
import yaml
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from .conftest import (
    AUTO_TOGGLE,
    MIKE_MAT,
    PACKAGES_DIR,
    PIR,
    SERENA_MAT,
    WLED_MAIN,
    local,
    targets,
    tick,
)

SIDE_DEBOUNCE = 15  # keep equal to the package's roll-over debounce


@pytest.fixture
def wled_calls(hass: HomeAssistant, light_calls):
    """Pin the instance to Seattle and return the recorded light calls."""
    hass.config.latitude = 47.678796
    hass.config.longitude = -122.374477
    hass.config.elevation = 500
    hass.config.time_zone = "America/Los_Angeles"
    dt_util.set_default_time_zone(dt_util.get_time_zone("America/Los_Angeles"))
    return light_calls


async def arm(
    hass: HomeAssistant,
    freezer,
    start,
    *,
    serena_pad: str = "off",
    mike_pad: str = "off",
    auto: str = "off",
    wled_main: str = "off",
) -> None:
    """Freeze the clock at `start`, seed the room, then arm sun + package."""
    freezer.move_to(start)
    hass.states.async_set(PIR, "off")
    hass.states.async_set(SERENA_MAT, serena_pad)
    hass.states.async_set(MIKE_MAT, mike_pad)
    hass.states.async_set(AUTO_TOGGLE, auto)
    hass.states.async_set(WLED_MAIN, wled_main)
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


# ---------------------------------------------------------------------------
# Registration
# ---------------------------------------------------------------------------

async def test_two_automations_registered(hass, wled_calls, freezer):
    await arm(hass, freezer, local(15))
    assert len(hass.states.async_all("automation")) == 2


# ---------------------------------------------------------------------------
# On: motion in the dark, bed empty
# ---------------------------------------------------------------------------

async def test_on_fires_on_motion_dark_empty_bed(hass, wled_calls, freezer):
    await arm(hass, freezer, local(15))  # Oct 5, 15:00 PDT (day)

    await walk_to(hass, freezer, local(21))  # dark
    await fire_motion(hass)
    await tick(hass, freezer, 2)

    assert len(wled_calls["on"]) == 1
    call = wled_calls["on"][0]
    assert targets(call) == {WLED_MAIN}
    assert call.data["brightness_pct"] == 20
    assert call.data["rgb_color"] == [255, 170, 50]


async def test_on_blocked_in_daylight(hass, wled_calls, freezer):
    await arm(hass, freezer, local(15))

    await fire_motion(hass)
    await tick(hass, freezer, 2)

    assert wled_calls["on"] == []


async def test_on_blocked_when_someone_is_in_bed(hass, wled_calls, freezer):
    await arm(hass, freezer, local(15), serena_pad="on")

    await walk_to(hass, freezer, local(21))
    await fire_motion(hass)
    await tick(hass, freezer, 2)

    assert wled_calls["on"] == []


async def test_on_blocked_during_roll_over_debounce(hass, wled_calls, freezer):
    """A pad that flipped off < SIDE_DEBOUNCE ago counts as still occupied
    (roll-over), so motion does not light the room."""
    await arm(hass, freezer, local(15), serena_pad="on")

    await walk_to(hass, freezer, local(21))
    hass.states.async_set(SERENA_MAT, "off")  # Serena got up moments ago
    await hass.async_block_till_done()
    await tick(hass, freezer, SIDE_DEBOUNCE - 1)
    await fire_motion(hass)
    await tick(hass, freezer, 2)
    assert wled_calls["on"] == [], "pad off for < 15s is still 'in bed'"

    # once the debounce passes, the same walk lights the room
    await tick(hass, freezer, 1)
    hass.states.async_set(PIR, "off")
    await hass.async_block_till_done()
    await fire_motion(hass)
    await tick(hass, freezer, 2)
    assert len(wled_calls["on"]) == 1


async def test_on_treats_unavailable_pads_as_empty(hass, wled_calls, freezer):
    """A dead pad must not wedge the room dark (same convention as the
    nightlight: unavailable = out of bed)."""
    await arm(hass, freezer, local(15), serena_pad="unavailable", mike_pad="unavailable")

    await walk_to(hass, freezer, local(21))
    await fire_motion(hass)
    await tick(hass, freezer, 2)

    assert len(wled_calls["on"]) == 1


async def test_on_skipped_when_strip_already_on(hass, wled_calls, freezer):
    await arm(hass, freezer, local(15), wled_main="on")

    await walk_to(hass, freezer, local(21))
    await fire_motion(hass)
    await tick(hass, freezer, 2)

    assert wled_calls["on"] == []


async def test_on_gated_by_nightlight_auto(hass, wled_calls, freezer):
    await arm(hass, freezer, local(15), auto="on")

    await walk_to(hass, freezer, local(21))
    await fire_motion(hass)
    await tick(hass, freezer, 2)

    assert wled_calls["on"] == []


# ---------------------------------------------------------------------------
# Off: first person in bed for 20 continuous minutes
# ---------------------------------------------------------------------------

async def test_off_fires_20min_after_serena_settles(hass, wled_calls, freezer):
    await arm(hass, freezer, local(15), wled_main="on")

    await walk_to(hass, freezer, local(21))
    hass.states.async_set(SERENA_MAT, "on")
    await hass.async_block_till_done()
    await tick(hass, freezer, 1200)
    await tick(hass, freezer, 2)

    assert len(wled_calls["off"]) == 1
    call = wled_calls["off"][0]
    assert targets(call) == {WLED_MAIN}
    assert call.data["transition"] == 3


async def test_off_fires_20min_after_mike_settles(hass, wled_calls, freezer):
    await arm(hass, freezer, local(15), wled_main="on")

    await walk_to(hass, freezer, local(21))
    hass.states.async_set(MIKE_MAT, "on")
    await hass.async_block_till_done()
    await tick(hass, freezer, 1200)
    await tick(hass, freezer, 2)

    assert len(wled_calls["off"]) == 1


async def test_off_pad_flap_resets_the_20min_timer(hass, wled_calls, freezer):
    """The 'for' timer requires CONTINUOUS occupancy: a mid-timer flap (a
    roll-over that momentarily lifts the pad) restarts the 20 minutes."""
    await arm(hass, freezer, local(15), wled_main="on")

    await walk_to(hass, freezer, local(21))
    hass.states.async_set(SERENA_MAT, "on")  # timer starts, target 21:20
    await hass.async_block_till_done()
    await tick(hass, freezer, 900)  # 21:15 — not yet
    assert wled_calls["off"] == []

    hass.states.async_set(SERENA_MAT, "off")  # flap cancels the timer
    await hass.async_block_till_done()
    await tick(hass, freezer, 5)
    hass.states.async_set(SERENA_MAT, "on")  # timer restarts, target 21:35:05
    await hass.async_block_till_done()
    await tick(hass, freezer, 600)  # 21:25 — first 10 min of the new run
    assert wled_calls["off"] == []

    await tick(hass, freezer, 600)  # 21:35 — 20 continuous minutes
    await tick(hass, freezer, 2)
    assert len(wled_calls["off"]) == 1


async def test_off_skipped_when_strip_already_off(hass, wled_calls, freezer):
    await arm(hass, freezer, local(15), wled_main="off")

    await walk_to(hass, freezer, local(21))
    hass.states.async_set(SERENA_MAT, "on")
    await hass.async_block_till_done()
    await tick(hass, freezer, 1200)
    await tick(hass, freezer, 2)

    assert wled_calls["off"] == []


async def test_off_stays_put_when_pad_unavailable(hass, wled_calls, freezer):
    """A pad going unavailable never fires the off trigger — a dead sensor
    leaves the lights on rather than going dark."""
    await arm(hass, freezer, local(15), wled_main="on")

    await walk_to(hass, freezer, local(21))
    hass.states.async_set(SERENA_MAT, "unavailable")
    hass.states.async_set(MIKE_MAT, "unavailable")
    await hass.async_block_till_done()
    await tick(hass, freezer, 3600)
    await tick(hass, freezer, 2)

    assert wled_calls["off"] == []


async def test_off_gated_by_nightlight_auto(hass, wled_calls, freezer):
    await arm(hass, freezer, local(15), auto="on", wled_main="on")

    await walk_to(hass, freezer, local(21))
    hass.states.async_set(SERENA_MAT, "on")
    await hass.async_block_till_done()
    await tick(hass, freezer, 1200)
    await tick(hass, freezer, 2)

    assert wled_calls["off"] == []
