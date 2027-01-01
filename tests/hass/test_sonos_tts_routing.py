# =============================================================================
# Contract tests for the voice-satellite TTS -> Sonos routing chain.
#
# The chain (see ../VOICE-SATELLITE.md and PR #1987):
#   ESPHome firmware fires `esphome.tts_uri` {uri: ...} when the pipeline
#   produces TTS  ->  the voice_intents automation maps the event's
#   device_id to the room's Sonos and plays it with announce: true.
#
# The 2027-01-01 outage this suite guards against: HA's device registry
# split the ReSpeaker's unified device into per-integration devices when
# 2026.9.4 deployed. The automation filtered on the DEAD pre-split
# device_id and never fired again — the Dining Room Sonos went silent for
# weeks with no automation error (only a generic event-trigger warning
# about the device split).
# =============================================================================
import yaml
from pathlib import Path

from .conftest import PACKAGES_DIR


class _EsphomeLoader(yaml.SafeLoader):
    """SafeLoader that tolerates ESPHome tags (!secret etc.) by keeping the
    raw scalar — the base config uses secrets the test only needs structurally."""


_EsphomeLoader.add_multi_constructor("!", lambda loader, suffix, node: loader.construct_scalar(node))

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


def _voice_intents_automation():
    raw = yaml.safe_load((PACKAGES_DIR / "voice_intents.yaml").read_text(encoding="utf-8"))
    pkg = raw["voice_intents"]
    for automation in pkg["automation"]:
        if automation["id"] == "1783706489856":
            return automation
    raise AssertionError("ReSpeaker Kitchen -> Sonos TTS automation missing from voice_intents")


def _esphome_base():
    return yaml.load(ESPHOME_BASE.read_text(encoding="utf-8"), Loader=_EsphomeLoader)


def test_trigger_filters_on_the_live_esphome_device_id():
    """The trigger's device_id must be the LIVE esphome device id — and must
    never regress to the dead pre-split id the outage shipped with."""
    automation = _voice_intents_automation()
    trigger = automation["triggers"][0]
    assert trigger["trigger"] == "event"
    assert trigger["event_type"] == "esphome.tts_uri"
    assert trigger["event_data"]["device_id"] == REPEAKER_KITCHEN_ESPHOME_DEVICE_ID
    blob = str(trigger)
    assert DEAD_DEVICE_ID not in blob, "the dead pre-split device_id is back in the trigger"


def test_response_plays_on_the_room_sonos_with_announce():
    automation = _voice_intents_automation()
    action = automation["actions"][0]
    assert action["action"] == "media_player.play_media"
    assert action["target"]["entity_id"] == "media_player.dining_room_dining_room"
    assert action["data"]["announce"] is True
    media = action["data"]["media"]
    assert media["media_content_id"] == "{{ trigger.event.data.uri }}"
    assert media["media_content_type"] == "music"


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
