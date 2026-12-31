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

import asyncio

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
    """Record light.turn_on / light.turn_off service calls and MIRROR the
    recorded state (with the call's light attributes) into the state machine.

    The mirror matters: packages read light state AND attributes in
    conditions (the master bed strip gates walk-in on strip-off, and
    night-run escalation/return on the strip being RED — rgb_color carries
    the night-run-vs-walk-in distinction). A record-only stub leaves the
    seeded state frozen forever and every state-gated branch after the
    first call evaluates against a lie. (The switch stub in
    test_garage_flash.py already did this — 2026-12-31.)

    rgb_color is coerced to a TUPLE in the mirror: real HA light entities
    store rgb_color as a tuple (homeassistant/components/light/__init__.py
    does tuple(...) at both 2026.9.4 and 2026.10.2) and state_attr returns
    it raw. Storing the write-side list here made every rgb-gated branch
    pass against a representation production cannot produce (PR #3000
    round 1, finding conftest-stub-list-representation). Conditions that
    compare colors must use the `state_attr(...) | list == [...]` idiom
    (rf_remote_wled.yaml:77).

    Likewise, brightness is DERIVED from brightness_pct in the mirror
    (round(255 * pct / 100), light/helper.py): production entities report
    brightness, not the call-side brightness_pct — without the derivation,
    brightness-gated conditions (going_to_bed stage 2) run against a
    representation production cannot produce (PR #3002 round 1)."""
    recorded: dict[str, list[ServiceCall]] = {"on": [], "off": []}
    LIGHT_ATTR_KEYS = ("brightness", "brightness_pct", "rgb_color", "transition", "color_temp")

    async def turn_on(call: ServiceCall) -> None:
        recorded["on"].append(call)
        attrs = {k: v for k, v in call.data.items() if k in LIGHT_ATTR_KEYS}
        if "brightness_pct" in attrs:
            # production light entities report brightness (0-255), not the
            # call-side brightness_pct — derive it the way HA does
            attrs.setdefault("brightness", round(255 * attrs["brightness_pct"] / 100))
        if "rgb_color" in attrs:
            attrs["rgb_color"] = tuple(attrs["rgb_color"])
        for eid in targets(call):
            hass.states.async_set(eid, "on", attrs)

    async def turn_off(call: ServiceCall) -> None:
        recorded["off"].append(call)
        for eid in targets(call):
            hass.states.async_set(eid, "off")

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


async def drain(hass: HomeAssistant, spins: int = 12) -> None:
    """Let pending callbacks, script steps and service tasks settle WITHOUT
    waiting for running scripts.

    block_till_done waits for the script task, and a script suspended on a
    `delay:` or `wait_for_trigger:` never completes until a later
    async_fire_time_changed fires its timer — so ANY interaction that starts
    or continues such a script must drain instead of block, or the test
    deadlocks until the per-test timeout (this burned six 6h CI job caps
    between 2026-12-20 and 2026-12-31; see test_garage_flash.py and
    tests/hass/pytest.ini for the full story)."""
    for _ in range(spins):
        await asyncio.sleep(0)


async def fire_step(hass: HomeAssistant, freezer, seconds: float) -> None:
    """tick() for mid-flight scripts: advance the clock, fire HA's timers,
    drain — but never block on a script that just entered a new delay."""
    freezer.tick(dt_util.dt.timedelta(seconds=seconds))
    async_fire_time_changed(hass)
    await drain(hass)
