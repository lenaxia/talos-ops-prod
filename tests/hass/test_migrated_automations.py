# =============================================================================
# Guards + behaviour for the automations migrated out of the UI store
# (/config/automations.yaml) on 2026-12-20.
#
# Two jobs:
#   1. Guards. The migration was meant to be a pure relocation, so the digest
#      test turns any later edit of those 8 automations into a written-down
#      decision instead of silent drift. The id-uniqueness test is the cutover
#      guard: a package automation sharing an id with a surviving UI automation
#      is exactly the bug that double-fires notifications.
#   2. Behaviour for four of the migrated automations, now that git is the only
#      writer and the UI copies are gone.
#
# Harness rules learned the hard way (see conftest.py / test_deck_wled.py):
# seed entities BEFORE async_setup_component so state triggers arm, move the
# freezer clock BEFORE seeding so last_changed lands on the frozen now, set the
# sun component up explicitly (automation setup only loads it), and stub the
# *service* rather than the integration.
# =============================================================================
import hashlib
import json
from datetime import timedelta

import pytest
import yaml
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from .conftest import PACKAGES_DIR, drain, fire_step, local, targets, tick

# automation id -> (package that now owns it, digest of the automation as it
# existed in the UI store). Change a digest only when the edit is intended.
MIGRATED = {
    "1725206826847": ("door_alerts", "e551956709d8"),
    "1764545816552": ("door_alerts", "77bf48fd6047"),
    "1762547876019": ("kitchen_plug_alerts", "de70ea28ad5a"),
    "1764546635805": ("laundry_motion", "aa5a47a9b05b"),
    "1783726000001": ("rf_remote_wled", "dbeecb9e2fa2"),
    "1726631234652": ("garage_watchdog", "15540d59dca2"),
    "1762235354881": ("exterior_lights", "4443480651e1"),
    "1783706489856": ("voice_intents", "96025256d601")  # 2027-01-01: device_id updated after the HA device-registry split (was 9696a6677e25),
}

FRONT_DOOR = "binary_sensor.front_door_intrusion"
PHONES = {"notify.device_phone_app_serena", "notify.rosebud_8_ha_app"}
MOTION = "binary_sensor.laundry_motion_detected"
LAUNDRY_LIGHT = "switch.laundry_light"
EXTERIOR_SWITCHES = {
    "switch.on_off_switch",
    "switch.s2_on_off_switch",
    "switch.exterior_lights_2",
}
SATELLITE = "3f4efb344dc8da57babde1fb3627754b"  # live esphome device id (registry split the unified device, 2026.9.x)
SONOS = "media_player.dining_room_dining_room"

STUBBED_SERVICES = (
    ("switch", "turn_on"),
    ("switch", "turn_off"),
    ("notify", "send_message"),
    ("media_player", "play_media"),
)


def _packages() -> dict:
    """Every git-deployed package, keyed by package name."""
    return {
        path.stem: yaml.safe_load(path.read_text(encoding="utf-8"))
        for path in sorted(PACKAGES_DIR.glob("*.yaml"))
    }


def _package_bodies() -> list:
    """Each package's inner section map ({domain: config}). A package file is
    `{<name>: {<domain>: ...}}`, so the sections live under the file's own key
    (asserted by test_every_package_is_valid_yaml_keyed_by_its_name)."""
    return [next(iter(body.values())) for body in _packages().values()]


def _all_ids() -> list:
    """Flat list of automation ids across every package (duplicates kept)."""
    ids: list = []
    for section in _package_bodies():
        for domain, entries in section.items():
            if domain != "automation" or not isinstance(entries, list):
                continue
            ids.extend(a["id"] for a in entries)
    return ids


def _automations() -> dict:
    """automation id -> config. Duplicates are surfaced by the uniqueness
    guard, so collapsing here is safe."""
    return {
        automation["id"]: automation
        for section in _package_bodies()
        for automation in section.get("automation") or []
    }


def _digest(automation: dict) -> str:
    raw = json.dumps(automation, sort_keys=True)
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:12]


@pytest.fixture
def service_calls(hass: HomeAssistant):
    """Stub the core-domain services these automations drive, keyed by
    '<domain>.<service>', so no real integration is required."""
    recorded: dict[str, list] = {}

    for domain, service in STUBBED_SERVICES:
        key = f"{domain}.{service}"
        recorded[key] = []

        async def handler(call, _key: str = key) -> None:
            recorded[_key].append(call)

        hass.services.async_register(domain, service, handler)
    return recorded


async def seed(hass: HomeAssistant, states: dict) -> None:
    for entity, state in states.items():
        hass.states.async_set(entity, state)


async def load_package(hass: HomeAssistant, name: str) -> None:
    """Set up the package's helper domains, then its automations.

    A package file is `{<name>: {<domain>: ...}}`, so the domain sections live
    one level below the package key — the same shape HA's
    `!include_dir_merge_named packages` merges.
    """
    body = _packages()[name][name]
    for domain, section in body.items():
        if domain != "automation" and isinstance(section, (dict, list)):
            assert await async_setup_component(hass, domain, {domain: section})
            await hass.async_block_till_done()
    assert await async_setup_component(hass, "automation", {"automation": body["automation"]})
    await hass.async_block_till_done()


async def use_seattle(hass: HomeAssistant) -> None:
    hass.config.latitude = 47.678796
    hass.config.longitude = -122.374477
    hass.config.elevation = 500
    hass.config.time_zone = "America/Los_Angeles"
    dt_util.set_default_time_zone(dt_util.get_time_zone("America/Los_Angeles"))


async def at(hass: HomeAssistant, freezer, when) -> None:
    """Move the frozen clock to `when` and drain HA's timers."""
    freezer.move_to(when)
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


def sun_times(hass: HomeAssistant) -> tuple:
    sun = hass.states.get("sun.sun")
    return (
        dt_util.as_local(dt_util.parse_datetime(sun.attributes["next_setting"])),
        dt_util.as_local(dt_util.parse_datetime(sun.attributes["next_rising"])),
    )


# ---------------------------------------------------------------------------
# Guards
# ---------------------------------------------------------------------------

def test_every_package_is_valid_yaml_keyed_by_its_name():
    """kubeconform validates the ConfigMap wrapper, never its contents."""
    packages = _packages()
    assert len(packages) >= 17, "a new package is not reachable from this suite"
    for name, body in packages.items():
        assert list(body) == [name], f"{name}.yaml must be keyed by its own name"


def test_automation_ids_are_unique():
    """Two automations with one id contend for one entity id — the failure
    mode of a half-finished UI-to-GitOps cutover."""
    ids = _all_ids()
    duplicates = {i for i in ids if ids.count(i) > 1}
    assert not duplicates, f"duplicate automation ids: {sorted(duplicates)}"


def test_ui_mirror_file_is_gone():
    """The hand-kept copy of /config/automations.yaml rotted by construction.
    Automations live in packages/ only."""
    assert not (PACKAGES_DIR.parent / "automations.yaml").exists()


def test_migrated_automations_match_the_ui_store():
    """Each migrated automation must stay identical to what it replaced; a
    digest change means behaviour moved — intended, or a bug from the move."""
    found = _automations()
    for auto_id, (package, digest) in MIGRATED.items():
        assert auto_id in found, f"{auto_id} should live in packages/{package}.yaml"
        actual = _digest(found[auto_id])
        assert actual == digest, (
            f"{auto_id} in {package}.yaml drifted from the UI store it was "
            f"migrated from (expected {digest}, got {actual})"
        )


# ---------------------------------------------------------------------------
# door_alerts — front door notifications to both phones
# ---------------------------------------------------------------------------

async def test_front_door_open_notifies_both_phones(hass, service_calls):
    await seed(hass, {FRONT_DOOR: "off"})
    await load_package(hass, "door_alerts")

    hass.states.async_set(FRONT_DOOR, "on")
    await hass.async_block_till_done()

    calls = service_calls["notify.send_message"]
    assert len(calls) == 2, "one push per phone, no duplicates"
    assert {c.data["message"] for c in calls} == {"🚪 Front Door is OPEN"}
    assert set().union(*(targets(c) for c in calls)) == PHONES

    hass.states.async_set(FRONT_DOOR, "off")
    await hass.async_block_till_done()
    assert {c.data["message"] for c in service_calls["notify.send_message"][2:]} == {
        "✅ Front Door is CLOSED"
    }


# ---------------------------------------------------------------------------
# exterior_lights — the sunset/sunrise baseline, now in the same file as the
# night rules that assume it keeps the fixtures lit from dusk
# ---------------------------------------------------------------------------

async def test_exterior_baseline_arms_at_sunset_minus_30(hass, service_calls, freezer):
    await use_seattle(hass)
    freezer.move_to(local(15))  # Oct 5 15:00 PDT, before that day's sunset
    await seed(hass, dict.fromkeys(EXTERIOR_SWITCHES, "off"))
    assert await async_setup_component(hass, "sun", {"sun": {}})
    await hass.async_block_till_done()
    await load_package(hass, "exterior_lights")

    sunset, _ = sun_times(hass)

    await at(hass, freezer, sunset - timedelta(minutes=31))
    assert service_calls["switch.turn_on"] == [], "one minute early is one minute early"

    await at(hass, freezer, sunset - timedelta(minutes=29))
    calls = service_calls["switch.turn_on"]
    assert len(calls) == 1
    assert targets(calls[0]) == EXTERIOR_SWITCHES
    assert service_calls["switch.turn_off"] == []


async def test_exterior_baseline_off_at_sunrise_plus_15(hass, service_calls, freezer):
    await use_seattle(hass)
    freezer.move_to(local(5, 0, day=6))  # Oct 6 05:00 PDT, before sunrise
    await seed(hass, dict.fromkeys(EXTERIOR_SWITCHES, "on"))
    assert await async_setup_component(hass, "sun", {"sun": {}})
    await hass.async_block_till_done()
    await load_package(hass, "exterior_lights")

    _, sunrise = sun_times(hass)

    await at(hass, freezer, sunrise + timedelta(minutes=14))
    assert service_calls["switch.turn_off"] == []

    await at(hass, freezer, sunrise + timedelta(minutes=16))
    calls = service_calls["switch.turn_off"]
    assert len(calls) == 1
    assert targets(calls[0]) == EXTERIOR_SWITCHES


# ---------------------------------------------------------------------------
# laundry_motion — the 2m30s hold that mode: restart re-arms
# ---------------------------------------------------------------------------

async def test_laundry_light_hold_resets_on_new_motion(hass, service_calls, freezer):
    """Wait-for-trigger harness note: once the script enters its
    `wait_for_trigger` (motion off held 2m30s) it stays suspended until the
    hold completes, so block_till_done would deadlock — every interaction
    after the first turn_on uses drain()/fire_step() (see conftest.drain)."""
    await seed(hass, {MOTION: "off", LAUNDRY_LIGHT: "off"})
    await load_package(hass, "laundry_motion")

    hass.states.async_set(MOTION, "on")
    await drain(hass)  # turn_on recorded, script suspends inside wait_for_trigger
    on_calls = service_calls["switch.turn_on"]
    assert len(on_calls) == 1
    assert targets(on_calls[0]) == {LAUNDRY_LIGHT}

    # Motion clears, then returns inside the hold: the light stays on.
    hass.states.async_set(MOTION, "off")
    await drain(hass)  # hold timer arms at +150s
    await fire_step(hass, freezer, 100)
    hass.states.async_set(MOTION, "on")
    await drain(hass)  # hold cancelled, wait re-arms
    await fire_step(hass, freezer, 100)
    assert service_calls["switch.turn_off"] == []

    # Let it stay clear past the hold and the light goes off.
    hass.states.async_set(MOTION, "off")
    await drain(hass)  # hold timer arms at +150s
    await fire_step(hass, freezer, 170)  # hold completes -> turn_off, script ends
    off_calls = service_calls["switch.turn_off"]
    assert len(off_calls) == 1
    assert targets(off_calls[0]) == {LAUNDRY_LIGHT}


# ---------------------------------------------------------------------------
# voice_intents — satellite device_id selects the room's speaker
# ---------------------------------------------------------------------------

async def test_voice_tts_routes_by_satellite_device_id(hass, service_calls):
    await seed(hass, {SONOS: "playing"})
    await load_package(hass, "voice_intents")

    hass.bus.async_fire(
        "esphome.tts_uri",
        {"device_id": SATELLITE, "uri": "http://hass.local:8123/api/tts/1.mp3"},
    )
    await hass.async_block_till_done()

    calls = service_calls["media_player.play_media"]
    assert len(calls) == 1
    call = calls[0]
    assert targets(call) == {SONOS}
    assert call.data["announce"] is True
    uri = call.data["media"]["media_content_id"]
    # Sonos announce rejects FLAC silently, which is why the ESPHome base
    # advertises mp3 first (VOICE-SATELLITE.md).
    assert uri.endswith(".mp3")
    assert uri == "http://hass.local:8123/api/tts/1.mp3"

    # Another satellite must not drive this room's speaker.
    hass.bus.async_fire(
        "esphome.tts_uri",
        {"device_id": "deadbeefdeadbeefdeadbeefdeadbeef", "uri": "http://x/2.mp3"},
    )
    await hass.async_block_till_done()
    assert len(service_calls["media_player.play_media"]) == 1
