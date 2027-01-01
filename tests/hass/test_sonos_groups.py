# =============================================================================
# Behavioral tests for the sonos_groups package (whole-house join / unjoin
# preset scripts behind the media-gitops dashboard buttons).
#
# media_player.join semantics under test: TARGET = the group coordinator
# (Kitchen), data.group_members = the players pulled into that group.
# The harness stubs the media_player services (the integration is not
# loaded in-process) and records target + group_members verbatim.
# =============================================================================
import yaml
import pytest
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.setup import async_setup_component

from .conftest import PACKAGES_DIR

KITCHEN = "media_player.kitchen_kitchen"
MEMBERS = [
    "media_player.living_room_2_2",
    "media_player.dining_room_dining_room",
    "media_player.pool_room_pool_room",
    "media_player.bedroom_bedroom",
]


@pytest.fixture
def sonos_calls(hass: HomeAssistant):
    """Stub media_player.join / unjoin and record target + group_members."""
    recorded: dict[str, list] = {"join": [], "unjoin": []}

    async def join(call: ServiceCall) -> None:
        recorded["join"].append(
            {"target": set(call.data.get("entity_id", [])) if isinstance(call.data.get("entity_id"), list) else {call.data.get("entity_id")},
             "group_members": list(call.data.get("group_members", []))}
        )

    async def unjoin(call: ServiceCall) -> None:
        recorded["unjoin"].append(set(call.data.get("entity_id", [])) if isinstance(call.data.get("entity_id"), list) else {call.data.get("entity_id")})

    hass.services.async_register("media_player", "join", join)
    hass.services.async_register("media_player", "unjoin", unjoin)
    return recorded


async def load_scripts(hass: HomeAssistant) -> None:
    raw = yaml.safe_load((PACKAGES_DIR / "sonos_groups.yaml").read_text(encoding="utf-8"))
    pkg = raw["sonos_groups"]
    assert await async_setup_component(hass, "script", {"script": pkg["script"]})
    await hass.async_block_till_done()


async def call_script(hass: HomeAssistant, entity_id: str) -> None:
    await hass.services.async_call("script", "turn_on", {"entity_id": entity_id}, blocking=True)


async def test_both_scripts_registered(hass, sonos_calls):
    await load_scripts(hass)
    assert hass.states.is_state("script.sonos_speakers_join_all", "off")
    assert hass.states.is_state("script.sonos_speakers_unjoin_all", "off")


async def test_join_all_pulls_every_room_into_kitchen(hass, sonos_calls):
    await load_scripts(hass)
    await call_script(hass, "script.sonos_speakers_join_all")
    assert len(sonos_calls["join"]) == 1
    call = sonos_calls["join"][0]
    assert call["target"] == {KITCHEN}
    assert call["group_members"] == MEMBERS
    assert sonos_calls["unjoin"] == []


async def test_unjoin_all_returns_every_room_to_solo(hass, sonos_calls):
    await load_scripts(hass)
    await call_script(hass, "script.sonos_speakers_unjoin_all")
    assert len(sonos_calls["unjoin"]) == 1
    assert sonos_calls["unjoin"][0] == set(MEMBERS)
    assert sonos_calls["join"] == []
