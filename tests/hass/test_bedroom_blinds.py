# =============================================================================
# Behavioral tests for the bedroom_blinds package (evening close on Serena
# going to bed).
#
# 2026-12-31: contiguity shortened 20 -> 10 minutes (user request). These
# tests lock the new timing: blinds close 10 min after Serena's pad goes
# on (inside the 21:00-07:00 window), the pre-window re-arm closes via the
# 21:00 time trigger when contiguity has already elapsed, sensor flaps
# reset the timer, an already-closed blind is left alone, and Mike's pad
# (not wired to this automation) does nothing.
#
# Harness notes: the automation has NO script delays — its sequence is a
# single cover.close_cover — so plain tick()/block_till_done is safe; the
# 10-minute for-timers and the 21:00 time trigger fire through
# async_fire_time_changed like every other _TrackPointUTCTime in this
# suite. Entity ids mirror the deployed registry (right pad = Serena).
# =============================================================================
import yaml
import pytest
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from .conftest import PACKAGES_DIR, SERENA_MAT, MIKE_MAT, drain, fire_step, local, targets

BLINDS = "cover.master_blinds"
BLINDS_POSITION = {"current_position": 100}


@pytest.fixture
def cover_calls(hass: HomeAssistant):
    """Record cover.close_cover calls (the automation's only action)."""
    recorded: list[ServiceCall] = []

    async def close(call: ServiceCall) -> None:
        recorded.append(call)

    hass.services.async_register("cover", "close_cover", close)
    return recorded


async def arm_blinds(hass: HomeAssistant, freezer, start, *, serena: str = "off",
                     mike: str = "off", blinds: str = "open") -> None:
    """Freeze the clock, seed the pads + blinds, arm the package."""
    freezer.move_to(start)
    hass.states.async_set(SERENA_MAT, serena)
    hass.states.async_set(MIKE_MAT, mike)
    hass.states.async_set(BLINDS, blinds, BLINDS_POSITION)
    await hass.async_block_till_done()

    raw = yaml.safe_load((PACKAGES_DIR / "bedroom_blinds.yaml").read_text(encoding="utf-8"))
    pkg = raw["bedroom_blinds"]
    assert await async_setup_component(hass, "automation", {"automation": pkg["automation"]})
    await hass.async_block_till_done()

    async_fire_time_changed(hass)  # latch triggers onto the frozen now
    await drain(hass)


# ---------------------------------------------------------------------------
# The 10-minute close
# ---------------------------------------------------------------------------

async def test_single_automation_registered(hass, cover_calls, freezer):
    await arm_blinds(hass, freezer, local(21))
    assert len(hass.states.async_all("automation")) == 1


async def test_closes_10min_after_serena_in_bed(hass, cover_calls, freezer):
    await arm_blinds(hass, freezer, local(21, 5))

    hass.states.async_set(SERENA_MAT, "on")  # 21:05
    await drain(hass)
    await fire_step(hass, freezer, 540)      # 21:14 — only 9 min contiguous
    assert cover_calls == []

    await fire_step(hass, freezer, 120)      # 21:16 — past the 10-minute mark
    assert len(cover_calls) == 1
    assert targets(cover_calls[0]) == {BLINDS}


# ---------------------------------------------------------------------------
# Pre-window bedtime: blocked, then the 21:00 re-arm closes
# ---------------------------------------------------------------------------

async def test_blocked_before_window_then_rearm_closes(hass, cover_calls, freezer):
    await arm_blinds(hass, freezer, local(20, 45))

    hass.states.async_set(SERENA_MAT, "on")  # 20:45 — before the window
    await drain(hass)
    await fire_step(hass, freezer, 600)      # 20:55 — timer elapses, window closed
    assert cover_calls == []

    await fire_step(hass, freezer, 330)      # 21:00:30 — the re-arm fires
    assert len(cover_calls) == 1             # 15 min contiguous >= 10


# ---------------------------------------------------------------------------
# Flap reset + guards
# ---------------------------------------------------------------------------

async def test_flap_resets_the_timer(hass, cover_calls, freezer):
    await arm_blinds(hass, freezer, local(21))

    hass.states.async_set(SERENA_MAT, "on")   # 21:00
    await drain(hass)
    hass.states.async_set(SERENA_MAT, "off")  # 21:02 — sensor glitch
    await drain(hass)
    hass.states.async_set(SERENA_MAT, "on")   # 21:03 — contiguity restarts
    await drain(hass)

    await fire_step(hass, freezer, 540)       # 21:12 — only 9 min since re-arm
    assert cover_calls == []

    await fire_step(hass, freezer, 120)       # 21:14 — 11 min since re-arm
    assert len(cover_calls) == 1


async def test_no_close_when_already_closed(hass, cover_calls, freezer):
    await arm_blinds(hass, freezer, local(21), blinds="closed")

    hass.states.async_set(SERENA_MAT, "on")
    await drain(hass)
    await fire_step(hass, freezer, 600)       # timer elapses, blinds already shut
    assert cover_calls == []


async def test_mike_in_bed_does_nothing(hass, cover_calls, freezer):
    """The automation keys on Serena's pad only (left pad deliberately not
    wired — see the package header's Tuning notes)."""
    await arm_blinds(hass, freezer, local(21, 5), mike="on")

    await fire_step(hass, freezer, 700)       # well past any 10-minute mark
    assert cover_calls == []


# ---------------------------------------------------------------------------
# Once-per-night guard (2027-01-01: observed a second close at 00:16 after a
# mid-night reopen + pad flap restarted the contiguity clock)
# ---------------------------------------------------------------------------

async def test_closes_only_once_per_night_even_if_reopened(hass, cover_calls, freezer):
    await arm_blinds(hass, freezer, local(21, 5))

    hass.states.async_set(SERENA_MAT, "on")   # 21:05
    await drain(hass)
    await fire_step(hass, freezer, 600)       # 21:15 — close #1
    assert len(cover_calls) == 1

    # mid-night reopen + a pad flap restarts contiguity -> the for-trigger
    # fires again 10 minutes later; the once-per-night guard must block it
    hass.states.async_set(BLINDS, "open", BLINDS_POSITION)
    await drain(hass)
    hass.states.async_set(SERENA_MAT, "off")
    await drain(hass)
    hass.states.async_set(SERENA_MAT, "on")   # 21:17 — contiguity restarts
    await drain(hass)
    await fire_step(hass, freezer, 600)       # 21:27 — trigger fires again
    assert len(cover_calls) == 1              # guard blocks close #2


async def test_reclose_after_midnight_reopen_blocked(hass, cover_calls, freezer):
    """The reported incident, replayed: close at 23:36, blinds reopened at
    00:01, pad flap restarts contiguity, re-close attempt at 00:16 — the
    after-midnight rollback branch of the guard (window start rolls back a
    day) must block it."""
    await arm_blinds(hass, freezer, local(23, 30))

    hass.states.async_set(SERENA_MAT, "on")   # 23:30
    await drain(hass)
    await fire_step(hass, freezer, 600)       # 23:40 — close #1
    assert len(cover_calls) == 1

    hass.states.async_set(BLINDS, "open", BLINDS_POSITION)   # 00:01 reopen
    await drain(hass)
    hass.states.async_set(SERENA_MAT, "off")
    await drain(hass)
    hass.states.async_set(SERENA_MAT, "on")   # 00:06 — contiguity restarts
    await drain(hass)
    freezer.move_to(local(0, 16, day=6))      # 00:16 next day — trigger fires
    await drain(hass)
    assert len(cover_calls) == 1              # guard's rollback branch blocks


async def test_next_night_allows_close_again(hass, cover_calls, freezer):
    await arm_blinds(hass, freezer, local(21, 5))

    hass.states.async_set(SERENA_MAT, "on")   # 21:05
    await drain(hass)
    await fire_step(hass, freezer, 600)       # 21:15 — close #1
    assert len(cover_calls) == 1

    # next evening: blinds opened in the day, Serena goes to bed again
    hass.states.async_set(BLINDS, "open", BLINDS_POSITION)
    hass.states.async_set(SERENA_MAT, "off")
    await drain(hass)
    freezer.move_to(local(21, 30, day=6))     # Oct 6 21:30 — a fresh night
    hass.states.async_set(SERENA_MAT, "on")
    await drain(hass)
    await fire_step(hass, freezer, 600)       # 21:40 — close #2 is allowed
    assert len(cover_calls) == 2
