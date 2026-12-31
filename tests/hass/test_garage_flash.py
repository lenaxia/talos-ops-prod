# =============================================================================
# Behavioral tests for the garage_flash_light package (front door exterior
# light flash while the garage door motor is running).
#
# The 2026-12-31 fix under test: the FIRST flash action is the OPPOSITE of
# the light's current state (light off -> on first, light on -> off first).
# Before the fix the loop always opened with switch.turn_on, so a light that
# was already on (the typical dusk-schedule state) showed no visible change
# for the first 1 s interval and the flash appeared to start late.
#
# Harness rules for THIS automation (differs from the other package tests):
#   - The flash is an INFINITE repeat loop while the motor is on. The script
#     task never completes, so a bare hass.async_block_till_done() mid-flash
#     deadlocks (it waits for the script task, which is suspended on its next
#     1 s delay). Every interaction therefore uses drain() — asyncio.sleep(0)
#     spins that let the trigger callback, the script step and the stubbed
#     service call settle — and block_till_done is only used AFTER the loop
#     has exited and the script has actually finished.
#   - Each 1 s delay is fired via async_fire_time_changed after a freezer
#     tick (the _TrackPointUTCTime dual mechanism: frozen monotonic means the
#     real loop timer never fires; the time-change listener path does).
#   - The switch stub MIRRORS a real switch (state flips on every call).
#     That is what makes the restart-mid-flash test meaningful: mode: restart
#     re-captures was_on from the live state, and with the mirror the new
#     run must open by flipping whatever the light currently is.
# =============================================================================
import asyncio
from datetime import timedelta

import yaml
import pytest
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from .conftest import PACKAGES_DIR, local, targets

MOTOR = "binary_sensor.garage_garage_door_opener_ratgdo_motor"
FLASH = "switch.on_off_switch"


@pytest.fixture
def switch_calls(hass: HomeAssistant):
    """Record switch.turn_on / turn_off calls, in order, and mirror the
    recorded state into the state machine like a real (optimistic) switch."""
    recorded: dict[str, list] = {"on": [], "off": [], "seq": []}

    async def _flip(call: ServiceCall, new_state: str) -> None:
        recorded[new_state].append(call)
        recorded["seq"].append(new_state)
        for eid in targets(call):
            hass.states.async_set(eid, new_state)

    async def turn_on(call: ServiceCall) -> None:
        await _flip(call, "on")

    async def turn_off(call: ServiceCall) -> None:
        await _flip(call, "off")

    hass.services.async_register("switch", "turn_on", turn_on)
    hass.services.async_register("switch", "turn_off", turn_off)
    return recorded


async def drain(hass: HomeAssistant, spins: int = 12) -> None:
    """Let pending callbacks, script steps and service tasks settle WITHOUT
    waiting for the flash script itself (which stays suspended on its delay
    while the motor is on — block_till_done would deadlock)."""
    for _ in range(spins):
        await asyncio.sleep(0)


async def arm_automation(hass: HomeAssistant, freezer, light_on: bool) -> None:
    """Freeze the clock, seed the motor (stopped) and light, then arm the
    package's automation. Seed order follows the harness rules: entities
    exist BEFORE async_setup_component so state triggers arm. Safe to
    block_till_done here: no trigger has fired, no script is running."""
    freezer.move_to(local(12))  # no sun conditions; any fixed time works
    hass.states.async_set(MOTOR, "off")
    hass.states.async_set(FLASH, "on" if light_on else "off")

    raw = yaml.safe_load((PACKAGES_DIR / "garage_flash_light.yaml").read_text(encoding="utf-8"))
    pkg = raw["garage_flash_light"]
    assert await async_setup_component(hass, "automation", {"automation": pkg["automation"]})
    await hass.async_block_till_done()
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


async def start_flash(hass: HomeAssistant) -> None:
    """The door starts moving: the trigger fires and the first flip lands."""
    hass.states.async_set(MOTOR, "on")
    await drain(hass)


async def flash_seconds(hass, freezer, seconds: int) -> None:
    """Advance the flash by `seconds`: one 1 s script delay per second, each
    fired and fully drained before the next (one flip per step)."""
    for _ in range(seconds):
        freezer.tick(dt_util.dt.timedelta(seconds=1))
        async_fire_time_changed(hass)
        await drain(hass)


async def stop_flash(hass, freezer) -> None:
    """The door stops moving: fire one more delay so the while-check fails,
    the loop exits and the deterministic restore runs. The script ENDS here,
    so the final block_till_done is safe."""
    hass.states.async_set(MOTOR, "off")
    await drain(hass)
    freezer.tick(dt_util.dt.timedelta(seconds=1))
    async_fire_time_changed(hass)
    await drain(hass)
    await hass.async_block_till_done()


# ---------------------------------------------------------------------------
# Registration + first-flip behavior (the fix)
# ---------------------------------------------------------------------------

async def test_single_automation_registered(hass, switch_calls, freezer):
    await arm_automation(hass, freezer, light_on=False)
    assert len(hass.states.async_all("automation")) == 1


async def test_first_flip_is_on_when_light_starts_off(hass, switch_calls, freezer):
    await arm_automation(hass, freezer, light_on=False)
    await start_flash(hass)
    assert switch_calls["seq"] == ["on"]
    assert targets(switch_calls["on"][0]) == {FLASH}
    await stop_flash(hass, freezer)


async def test_first_flip_is_off_when_light_starts_on(hass, switch_calls, freezer):
    """The regression this fix exists for: a light that is already on must
    show a change immediately, not after the first 1 s interval."""
    await arm_automation(hass, freezer, light_on=True)
    await start_flash(hass)
    assert switch_calls["seq"] == ["off"]
    assert targets(switch_calls["off"][0]) == {FLASH}
    await stop_flash(hass, freezer)


# ---------------------------------------------------------------------------
# Duty cycle + alternation while the door keeps moving
# ---------------------------------------------------------------------------

async def test_flash_alternates_on_1s_intervals(hass, switch_calls, freezer):
    await arm_automation(hass, freezer, light_on=True)
    await start_flash(hass)
    await flash_seconds(hass, freezer, 5)
    # Initial flip + one flip per second, strictly alternating.
    assert switch_calls["seq"] == ["off", "on", "off", "on", "off", "on"]
    assert all(targets(c) == {FLASH} for c in switch_calls["on"] + switch_calls["off"])
    await stop_flash(hass, freezer)


# ---------------------------------------------------------------------------
# Restore to pre-flash state when the motor stops
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("light_on", [False, True])
async def test_restores_pre_flash_state_when_motor_stops(hass, switch_calls, freezer, light_on):
    await arm_automation(hass, freezer, light_on=light_on)
    await start_flash(hass)
    await flash_seconds(hass, freezer, 3)
    assert len(switch_calls["seq"]) == 4  # initial flip + 3 one-second flips

    await stop_flash(hass, freezer)
    seq = switch_calls["seq"]
    assert len(seq) == 5  # 4 flash flips + 1 deterministic restore
    assert seq[-1] == ("on" if light_on else "off")


# ---------------------------------------------------------------------------
# mode: restart (motor flap / obstruction reversal)
# ---------------------------------------------------------------------------

async def test_restart_mid_flash_flips_from_current_state(hass, switch_calls, freezer):
    """A restart re-captures was_on from the live state; the new run must
    still open with a VISIBLE flip — the opposite of whatever the light is
    at that moment, not of what it was before the first run."""
    await arm_automation(hass, freezer, light_on=False)
    await start_flash(hass)
    await flash_seconds(hass, freezer, 2)
    # Mirror stub: light is now ON mid-flash (on -> off -> on).
    assert switch_calls["seq"] == ["on", "off", "on"]

    # Motor flap: off -> on restarts the automation (mode: restart).
    hass.states.async_set(MOTOR, "off")
    await drain(hass)
    hass.states.async_set(MOTOR, "on")
    await drain(hass)

    # The restarted run's first action flips the CURRENT (on) state -> off.
    assert switch_calls["seq"][-1] == "off"

    await stop_flash(hass, freezer)
    # Restore matches the restart run's captured pre-flash state (on).
    assert switch_calls["seq"][-1] == "on"
