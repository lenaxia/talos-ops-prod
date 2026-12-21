# =============================================================================
# HA automation test harness — shared fixtures
# =============================================================================
# Loads a package file from the GitOps tree into an in-process Home Assistant
# (pytest-homeassistant-custom-component), seeds the state machine with fake
# entities, and records light service calls. No cluster, no real integrations:
# automations only talk to the state machine and the service registry.
#
# The instance is pinned to the cluster's real location (Seattle, from
# kubernetes/flux/vars/cluster-settings.yaml) so sun conditions compute the
# same sunrise/sunset the deployed automations see.
#
# Adding tests for another package: copy the setup_<pkg> helper pattern and
# point it at the new file under
# kubernetes/apps/home/home-assistant/app/config/packages/.
# =============================================================================
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_fire_time_changed

PACKAGES_DIR = Path(__file__).parents[2] / "kubernetes/apps/home/home-assistant/app/config/packages"

# Entity IDs as deployed (keep in sync with the package under test).
# Bed presence is the ESP32 pressure strip `master_bedroom_bed_presence`
# (added 2026-12-20): Mike = left pad, Serena = right pad. These two constants
# used to name the retired Withings mats.
PIR = "binary_sensor.motion_sensor_gen2_motion_detection"
SERENA_MAT = "binary_sensor.master_bedroom_bed_presence_bed_occupied_right"
MIKE_MAT = "binary_sensor.master_bedroom_bed_presence_bed_occupied_left"
MAIN_LIGHTS = "light.master_bedroom_lights"
BLINDS = "cover.master_blinds"
# The master entity covers every segment; master_bed_wled.yaml drives this one.
WLED_MAIN = "light.master_bedroom_wled_master_bed_main"

LOCAL_TZ = ZoneInfo("America/Los_Angeles")


@pytest.fixture(autouse=True)
def expected_lingering_timers() -> bool:
    """Tolerate the sun entity platform's 30s update-interval timer.

    Every package test that evaluates sun triggers/conditions starts the
    sun integration; its EntityPlatform update loop re-arms an interval
    timer that survives hass.async_stop(), tripping phacc's strict
    cleanup check (31 passed / 31 teardown errors when strict). This is
    the same escape hatch HA core tests use via
    @pytest.mark.parametrize("expected_lingering_timers", [True]) —
    hoisted to the suite because the sun setup is shared.
    """
    return True


@pytest.fixture(autouse=True)
def mock_bluetooth_adapters() -> None:
    """Override phacc's bluetooth-adapter patching with a no-op.

    None of these automations touch bluetooth. phacc 0.13.373's autouse
    fixture patches habluetooth.util.recover_adapter, which newer
    habluetooth releases moved — the patch then raises AttributeError at
    SETUP for every test in the suite (2026-12-21, 37/37 errors, including
    previously-green packages). Remove this override when phacc is bumped
    past the drift and CI proves the real fixture works again.
    """
    return None


def local(hour: int, minute: int = 0, day: int = 5, month: int = 10) -> datetime:
    """Aware datetime in the cluster's timezone (Oct 2026 by default)."""
    return datetime(2026, month, day, hour, minute, tzinfo=LOCAL_TZ)


def targets(call: ServiceCall) -> set[str]:
    """Entity-id set targeted by a recorded service call."""
    eid = call.data["entity_id"]
    if isinstance(eid, str):
        eid = [eid]
    return set(eid)


@pytest.fixture
def light_calls(hass: HomeAssistant):
    """Record light.turn_on / light.turn_off service calls."""
    recorded: dict[str, list[ServiceCall]] = {"on": [], "off": []}

    async def turn_on(call: ServiceCall) -> None:
        recorded["on"].append(call)

    async def turn_off(call: ServiceCall) -> None:
        recorded["off"].append(call)

    hass.services.async_register("light", "turn_on", turn_on)
    hass.services.async_register("light", "turn_off", turn_off)
    return recorded


async def tick(hass: HomeAssistant, freezer, seconds: float) -> None:
    """Advance the frozen clock AND HA's timers by `seconds`.

    The freezer must move too: templates evaluate now() against freezegun's
    clock, while async_fire_time_changed only drains HA's timers. Moving one
    without the other makes last_changed deltas lie (harness lesson from the
    first run of this suite)."""
    freezer.tick(dt_util.dt.timedelta(seconds=seconds))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
