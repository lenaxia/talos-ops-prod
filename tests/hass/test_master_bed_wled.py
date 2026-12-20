# =============================================================================
# Behavioral tests for the master_bed_wled package (ambient sunset-on,
# bedtime-off mirroring the blinds' trigger set).
#
# The strip is driven as ONE entity (WLED_MAIN, the master light) — the
# per-segment split belongs to the nightlight package, which this package
# stands down for via the AUTO_TOGGLE gate.
#
# Harness rules (learned in test_deck_wled / test_migrated_automations):
# seed entities BEFORE arming so triggers latch onto real states, move the
# frozen clock before seeding so last_changed lands on the frozen now, arm
# sun explicitly, and never jump backwards past an armed trigger.
# =============================================================================
from datetime import timedelta

import pytest
import yaml
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from .conftest import AUTO_TOGGLE, PACKAGES_DIR, SERENA_MAT, WLED_MAIN, local, targets, tick


@pytest.fixture
def wled_calls(hass: HomeAssistant, light_calls):
    """Pin the instance to Seattle and return the recorded light calls."""
    hass.config.latitude = 47.678796
    hass.config.longitude = -122.374477
    hass.config.elevation = 500
    hass.config.time_zone = "America/Los_Angeles"
    dt_util.set_default_time_zone(dt_util.get_time_zone("America/Los_Angeles"))
    return light_calls


def sunset_time(hass: HomeAssistant):
    """The automation's on-point: the next sunset, no offset."""
    next_setting = hass.states.get("sun.sun").attributes["next_setting"]
    return dt_util.as_local(dt_util.parse_datetime(next_setting))


async def arm(
    hass: HomeAssistant,
    freezer,
    start,
    *,
    serena_pad: str = "off",
    auto: str = "off",
    wled_main: str = "off",
) -> None:
    """Freeze the clock at `start`, seed the room, then arm sun + package."""
    freezer.move_to(start)
    hass.states.async_set(SERENA_MAT, serena_pad)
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


async def fire_at(hass: HomeAssistant, freezer, when) -> None:
    """Jump the frozen clock to `when` and drain HA's timers."""
    freezer.move_to(when)
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


# ---------------------------------------------------------------------------
# Sunset-on
# ---------------------------------------------------------------------------

async def test_two_automations_registered(hass, wled_calls, freezer):
    await arm(hass, freezer, local(15))
    assert len(hass.states.async_all("automation")) == 2


async def test_on_fires_at_sunset(hass, wled_calls, freezer):
    await arm(hass, freezer, local(15))  # Oct 5, 15:00 PDT

    await fire_at(hass, freezer, sunset_time(hass))
    await tick(hass, freezer, 2)  # drain anything deferred

    assert len(wled_calls["on"]) == 1
    call = wled_calls["on"][0]
    assert targets(call) == {WLED_MAIN}
    assert call.data["brightness_pct"] == 30
    assert call.data["rgb_color"] == [255, 160, 0]


async def test_on_stands_down_when_nightlight_auto_enabled(hass, wled_calls, freezer):
    await arm(hass, freezer, local(15), auto="on")

    await fire_at(hass, freezer, sunset_time(hass))
    await tick(hass, freezer, 2)

    assert wled_calls["on"] == [], "the nightlight owns the strip when auto is on"


async def test_on_skipped_when_strip_already_on(hass, wled_calls, freezer):
    await arm(hass, freezer, local(15), wled_main="on")

    await fire_at(hass, freezer, sunset_time(hass))
    await tick(hass, freezer, 2)

    assert wled_calls["on"] == []


# ---------------------------------------------------------------------------
# Bedtime-off (mirrors the blinds' trigger set)
# ---------------------------------------------------------------------------

async def test_off_fires_20min_after_serena_in_bed(hass, wled_calls, freezer):
    await arm(hass, freezer, local(15), wled_main="on")

    # 20:50 bedtime: 20-min timer completes at 21:10, inside the window
    await fire_at(hass, freezer, local(20, 50))
    hass.states.async_set(SERENA_MAT, "on")
    await hass.async_block_till_done()

    await tick(hass, freezer, 1200)
    await tick(hass, freezer, 2)

    assert len(wled_calls["off"]) == 1
    call = wled_calls["off"][0]
    assert targets(call) == {WLED_MAIN}
    assert call.data["transition"] == 3


async def test_off_waits_for_the_21h_rearm_when_bedtime_early(hass, wled_calls, freezer):
    await arm(hass, freezer, local(15), wled_main="on")

    # 20:00 bedtime: the 20-min timer fires at 20:20, BEFORE the window
    await fire_at(hass, freezer, local(20, 0))
    hass.states.async_set(SERENA_MAT, "on")
    await hass.async_block_till_done()
    await tick(hass, freezer, 1200)
    assert wled_calls["off"] == [], "the 21:00 window gate must hold at 20:20"

    # the 21:00 re-arm re-checks contiguity (in bed for a full hour by then)
    await fire_at(hass, freezer, local(21, 0))
    await tick(hass, freezer, 2)
    assert len(wled_calls["off"]) == 1


async def test_off_skipped_when_strip_already_off(hass, wled_calls, freezer):
    await arm(hass, freezer, local(15), wled_main="off")

    await fire_at(hass, freezer, local(20, 50))
    hass.states.async_set(SERENA_MAT, "on")
    await hass.async_block_till_done()
    await tick(hass, freezer, 1200)
    await tick(hass, freezer, 2)

    assert wled_calls["off"] == []


async def test_off_stays_put_when_pad_unavailable(hass, wled_calls, freezer):
    """An unavailable right pad must never turn the lights off (deliberate
    asymmetry with the nightlight, which treats unavailable as out-of-bed):
    a dead sensor leaves the ambient lights on rather than going dark."""
    await arm(hass, freezer, local(15), wled_main="on")

    await fire_at(hass, freezer, local(20, 50))
    hass.states.async_set(SERENA_MAT, "unavailable")
    await hass.async_block_till_done()
    await tick(hass, freezer, 1200)
    await tick(hass, freezer, 2)

    assert wled_calls["off"] == []


async def test_off_gated_by_nightlight_auto(hass, wled_calls, freezer):
    await arm(hass, freezer, local(15), auto="on", wled_main="on")

    await fire_at(hass, freezer, local(20, 50))
    hass.states.async_set(SERENA_MAT, "on")
    await hass.async_block_till_done()
    await tick(hass, freezer, 1200)
    await tick(hass, freezer, 2)

    assert wled_calls["off"] == []
