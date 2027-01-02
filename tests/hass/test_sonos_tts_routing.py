# =============================================================================
# Contract + behavioral tests for the voice-satellite TTS -> Sonos routing
# (the map-based automation in voice_intents.yaml).
#
# The chain (see ../VOICE-SATELLITE.md and PR #1987):
#   ESPHome firmware fires `esphome.tts_uri` {uri: ...} when the pipeline
#   produces TTS  ->  ONE map-based automation resolves the satellite's
#   device_id to its room's Sonos via a device_id -> media_player MAP and
#   plays it with announce: true (ducking).
#
# The 2027-01-01 outage this suite guards against (two layers):
#   1. HA's device registry split the ReSpeaker's unified device into
#      per-integration devices when 2026.9.4 deployed — the old
#      per-satellite automation filtered on the DEAD pre-split device_id
#      and never fired again; the Dining Room Sonos went silent for weeks.
#      The map contains the LIVE device id; the dead id is asserted never
#      to return.
#   2. Silent failures: unknown device ids and non-MP3 URIs (Sonos announce
#      rejects other codecs) now raise persistent notifications instead of
#      doing nothing.
# =============================================================================
import yaml
from pathlib import Path

import pytest

from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from .conftest import PACKAGES_DIR, drain, local

ESPHOME_BASE = (
    Path(__file__).parents[2]
    / "kubernetes/apps/home/esphome/app/config/common/respeaker-satellite-base.yaml"
)

# The LIVE esphome-integration device id for ReSpeaker Kitchen. Re-check in
# Settings -> Devices after any device-registry migration (the registry has
# split unified devices once already — that split caused the outage).
REPEAKER_KITCHEN_ESPHOME_DEVICE_ID = "3f4efb344dc8da57babde1fb3627754b"

# The dead pre-split device id — assert it never comes back.
DEAD_DEVICE_ID = "03eff58ab24c18db7ddb45320e7770a7"

SONOS = "media_player.dining_room_dining_room"
TEST_URI = "http://hass.local:8123/api/tts_producer/1.mp3"


def _voice_intents():
    raw = yaml.safe_load((PACKAGES_DIR / "voice_intents.yaml").read_text(encoding="utf-8"))
    return raw["voice_intents"]


def _esphome_base():
    # the ESPHome base uses !secret tags — parse with a loader that
    # tolerates unknown tags (the secret name is kept as a plain string)
    class _TagTolerantLoader(yaml.SafeLoader):
        pass

    def _unknown(loader, suffix, node):
        if isinstance(node, yaml.ScalarNode):
            return loader.construct_scalar(node)
        if isinstance(node, yaml.SequenceNode):
            return loader.construct_sequence(node, deep=True)
        return loader.construct_mapping(node, deep=True)

    _TagTolerantLoader.add_multi_constructor("!", _unknown)
    return yaml.load(ESPHOME_BASE.read_text(encoding="utf-8"), Loader=_TagTolerantLoader)


# ---------------------------------------------------------------------------
# Static contract: the map and its contents
# ---------------------------------------------------------------------------

def test_routing_automation_exists_with_map():
    pkg = _voice_intents()
    assert pkg["automation"], "voice_intents must carry the routing automation"
    automation = pkg["automation"][0]
    assert automation["id"] == "voice_satellite_tts_to_sonos_map"
    variables = automation["actions"][0]["variables"]
    device_map = variables["device_sonos_map"]
    assert isinstance(device_map, dict) and device_map, "device map must be a non-empty mapping"
    assert device_map[REPEAKER_KITCHEN_ESPHOME_DEVICE_ID] == SONOS
    all_values = str(device_map) + str(automation["triggers"])
    assert DEAD_DEVICE_ID not in all_values, "the dead pre-split device_id is back"


def test_trigger_is_the_unfiltered_tts_uri_event():
    """The trigger must NOT filter on device_id — the map resolves routing,
    and an unfiltered trigger means an unknown device raises the
    self-diagnosis notification instead of silently doing nothing."""
    pkg = _voice_intents()
    trigger = pkg["automation"][0]["triggers"][0]
    assert trigger["trigger"] == "event"
    assert trigger["event_type"] == "esphome.tts_uri"
    assert "event_data" not in trigger or "device_id" not in (trigger.get("event_data") or {})


# ---------------------------------------------------------------------------
# Behavioral: routing, self-diagnosis
# ---------------------------------------------------------------------------

@pytest.fixture
async def routing(hass: HomeAssistant):
    """Stub media_player.play_media + persistent_notification.create, arm
    the routing automation, return the recorded calls + notifications."""
    recorded = {"play_media": [], "notify": []}

    async def play_media(call: ServiceCall) -> None:
        recorded["play_media"].append(call)

    async def notify(call: ServiceCall) -> None:
        recorded["notify"].append(call)

    hass.services.async_register("media_player", "play_media", play_media)
    hass.services.async_register("persistent_notification", "create", notify)

    raw = yaml.safe_load((PACKAGES_DIR / "voice_intents.yaml").read_text(encoding="utf-8"))
    pkg = raw["voice_intents"]
    assert await async_setup_component(hass, "automation", {"automation": pkg["automation"]})
    await hass.async_block_till_done()
    return recorded


async def _fire_tts_uri(hass: HomeAssistant, device_id: str, uri: str) -> None:
    hass.bus.async_fire("esphome.tts_uri", {"device_id": device_id, "uri": uri})
    await drain(hass)


async def test_known_device_routes_to_its_room_sonos(hass, routing, freezer):
    freezer.move_to(local(21, 30))
    async_fire_time_changed(hass)
    await drain(hass)

    await _fire_tts_uri(hass, REPEAKER_KITCHEN_ESPHOME_DEVICE_ID, TEST_URI)
    assert len(routing["play_media"]) == 1
    call = routing["play_media"][0]
    assert call.data["announce"] is True
    assert call.data["media"]["media_content_id"] == TEST_URI
    assert call.data["media"]["media_content_type"] == "music"
    assert routing["notify"] == []


async def test_unknown_device_raises_self_diagnosis_notification(hass, routing, freezer):
    """The outage class: a device-registry change re-keys the device_id and
    the old automation silently died. The map-based version must make that
    visible immediately instead of doing nothing."""
    freezer.move_to(local(21, 30))
    async_fire_time_changed(hass)
    await drain(hass)

    await _fire_tts_uri(hass, "deadbeefdeadbeefdeadbeefdeadbeef", TEST_URI)
    await _fire_tts_uri(hass, "deadbeefdeadbeefdeadbeefdeadbeef", TEST_URI)
    assert routing["play_media"] == []
    assert len(routing["notify"]) == 2
    assert "no Sonos route" in routing["notify"][0].data["message"]
    assert "deadbeef" in routing["notify"][0].data["message"]
    # stable per-device notification_id: repeat events update in place
    # instead of spamming one notification per voice command
    ids = [c.data.get("notification_id") for c in routing["notify"]]
    assert len(set(ids)) == 1
    assert ids[0] == "voice-tts-route-deadbeefdeadbeefdeadbeefdeadbeef"


async def test_non_mp3_uri_raises_codec_notification(hass, routing, freezer):
    """Sonos announce silently rejects FLAC/other codecs — a URI that is
    not MP3 must surface as a notification, not a silent no-op."""
    freezer.move_to(local(21, 30))
    async_fire_time_changed(hass)
    await drain(hass)

    await _fire_tts_uri(hass, REPEAKER_KITCHEN_ESPHOME_DEVICE_ID, "http://hass.local:8123/api/tts_producer/1.flac")
    assert routing["play_media"] == []
    assert len(routing["notify"]) == 1
    assert ".mp3" in routing["notify"][0].data["message"]


# ---------------------------------------------------------------------------
# Firmware contract: the ESPHome base half of the chain
# ---------------------------------------------------------------------------

def test_esphome_base_fires_the_tts_uri_event():
    """Firmware <-> automation contract: the base must fire esphome.tts_uri
    with a `uri` payload, or the automation above has nothing to catch."""
    base = _esphome_base()
    scripts = base["script"]
    scripts = scripts.values() if isinstance(scripts, dict) else scripts
    sender = next(s for s in scripts if s.get("id") == "send_tts_uri_event")
    event_step = sender["then"][0]["homeassistant.event"]
    assert event_step["event"] == "esphome.tts_uri"
    assert "tts_uri" in sender["parameters"]
    assert "uri" in event_step["data"]


def test_announcement_pipeline_advertises_mp3_for_sonos():
    """Sonos's AudioClip announce API silently rejects FLAC — the satellite
    must advertise MP3 as its announcement format so Piper generates an
    MP3 the Sonos will play (PR #1987's multi-hour root cause)."""
    base = _esphome_base()
    players = [p for p in base["media_player"] if p.get("platform") == "speaker_source"]
    assert players, "satellite media_player (speaker_source) missing from the ESPHome base"
    announce = players[0]["announcement_pipeline"]
    assert announce["format"] == "MP3"


def test_satellite_sendspin_media_pipeline_present():
    """The media (non-announcement) pipeline is what lets the satellite play
    music from HA; keep it wired alongside the announcement pipeline."""
    base = _esphome_base()
    players = [p for p in base["media_player"] if p.get("platform") == "speaker_source"]
    media = players[0]["media_pipeline"]
    assert media["format"] == "FLAC"
    sources = media["sources"]
    assert any("sendspin" in s for s in sources)
    assert any("http" in s for s in sources)
