# =============================================================================
# Behavioral tests for the deck_wled package (xmas lights dusk schedule).
#
# One automation, two triggers: dusk-on at sunset-30m, hard off at 03:00.
# Sunset is computed live from the sun integration (Seattle coords from
# conftest), so the tests derive the exact trigger time from sun.sun's
# next_setting instead of hardcoding a civil time.
#
# Harness note: triggers arm against the clock AT SETUP — so every test
# moves the frozen clock to its scenario day FIRST, then arms sun +
# automation, then walks time forward. Never jump backwards past an
# armed trigger; it keeps its original target.
# =============================================================================
from datetime import timedelta

import pytest
import yaml
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from .conftest import PACKAGES_DIR, local, targets, tick

WLED_DECK = "light.wled"


async def arm_scenario(hass: HomeAssistant, freezer, start) -> None:
    """Move the frozen clock to `start`, then arm sun + the package's
    automations so every trigger targets an occurrence after `start`."""
    freezer.move_to(start)
    assert await async_setup_component(hass, "sun", {"sun": {}})
    await hass.async_block_till_done()

    raw = yaml.safe_load((PACKAGES_DIR / "deck_wled.yaml").read_text(encoding="utf-8"))
    pkg = raw["deck_wled"]
    assert await async_setup_component(hass, "automation", {"automation": pkg["automation"]})
    await hass.async_block_till_done()

    async_fire_time_changed(hass)  # let triggers latch onto the frozen now
    await hass.async_block_till_done()


@pytest.fixture
def deck_wled(hass: HomeAssistant, light_calls):
    """Pin the instance to Seattle and return the recorded light calls."""
    hass.config.latitude = 47.678796
    hass.config.longitude = -122.374477
    hass.config.elevation = 500
    hass.config.time_zone = "America/Los_Angeles"
    dt_util.set_default_time_zone(dt_util.get_time_zone("America/Los_Angeles"))
    return light_calls


def dusk_on_time(hass: HomeAssistant):
    """The automation's on-point: next sunset minus the 30m offset."""
    next_setting = hass.states.get("sun.sun").attributes["next_setting"]
    return dt_util.as_local(dt_util.parse_datetime(next_setting)) - timedelta(minutes=30)


async def fire_at(hass: HomeAssistant, freezer, when) -> None:
    """Jump the frozen clock to `when` and drain HA's timers."""
    freezer.move_to(when)
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


# ---------------------------------------------------------------------------
# Dusk-on trigger
# ---------------------------------------------------------------------------

async def test_single_automation_registered(hass, deck_wled, freezer):
    await arm_scenario(hass, freezer, local(15))
    assert len(hass.states.async_all("automation")) == 1


async def test_no_on_before_dusk_window(hass, deck_wled, freezer):
    await arm_scenario(hass, freezer, local(15))  # Oct 5 15:00 PDT

    await fire_at(hass, freezer, dusk_on_time(hass) - timedelta(minutes=1))
    assert deck_wled["on"] == []


async def test_on_fires_30min_before_sunset(hass, deck_wled, freezer):
    await arm_scenario(hass, freezer, local(15))

    await fire_at(hass, freezer, dusk_on_time(hass))
    await tick(hass, freezer, 2)  # fully drain anything deferred

    assert len(deck_wled["on"]) == 1
    call = deck_wled["on"][0]
    assert targets(call) == {WLED_DECK}
    assert call.data.get("brightness") == 255
    assert deck_wled["off"] == []


async def test_on_does_not_refire_through_sunset(hass, deck_wled, freezer):
    await arm_scenario(hass, freezer, local(15))

    await fire_at(hass, freezer, dusk_on_time(hass))
    await tick(hass, freezer, 90)  # across sunset itself
    assert len(deck_wled["on"]) == 1


# ---------------------------------------------------------------------------
# 03:00 off trigger
# ---------------------------------------------------------------------------

async def test_no_off_before_3am(hass, deck_wled, freezer):
    await arm_scenario(hass, freezer, local(2, 55, day=6))  # Oct 6 02:55 PDT
    await tick(hass, freezer, 4 * 60)  # 02:59 — still nothing
    assert deck_wled["off"] == []
    assert deck_wled["on"] == []


async def test_off_fires_at_3am(hass, deck_wled, freezer):
    await arm_scenario(hass, freezer, local(2, 58, day=6))

    await tick(hass, freezer, 3 * 60)  # cross 03:00:00
    assert len(deck_wled["off"]) == 1
    assert targets(deck_wled["off"][0]) == {WLED_DECK}
    assert deck_wled["on"] == []
