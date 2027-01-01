# =============================================================================
# Structural tests for the GitOps-managed Lovelace dashboards.
#
# The lovelace `dashboards` payload has a strict HA schema (components/
# lovelace CONFIG_SCHEMA, verified at 2026.9.4/2026.10.2): a MAPPING keyed
# by url-slug (letters/digits/hyphens — no underscores), each entry with
# `mode: yaml` + `filename`. A wrong shape does not fail the package — it
# fails the lovelace component at boot and takes every dashboard down with
# it, including the storage-mode Overview (PR #3004 round 1, finding
# lovelace-dashboards-payload-shape). These tests pin the shape and keep
# the dashboard files and their entity references honest.
# =============================================================================
import re
import yaml
from pathlib import Path

from .conftest import PACKAGES_DIR

DASHBOARDS_DIR = Path(__file__).parents[2] / "kubernetes/apps/home/home-assistant/app/config/dashboards"


def _dashboards_package():
    path = PACKAGES_DIR / "lovelace_dashboards.yaml"
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    return raw["lovelace_dashboards"]["lovelace"]


def test_dashboards_is_a_mapping_keyed_by_url_slug():
    """CONFIG_SCHEMA: dashboards is schema_with_slug_keys — a mapping keyed
    by url-slug. The list form (round-0 mistake) fails lovelace setup at
    boot and takes the storage Overview down with it."""
    lovelace = _dashboards_package()
    dashboards = lovelace["dashboards"]
    assert isinstance(dashboards, dict) and dashboards, "dashboards must be a non-empty mapping"
    for slug, entry in dashboards.items():
        # HA _validate_url_slug requires a hyphen in every slug except the
        # literal "lovelace" (PR #3004 round 2)
        assert re.fullmatch(r"lovelace|[a-zA-Z0-9]+(-[a-zA-Z0-9]+)+", slug), \
            f"url-slug '{slug}' must contain a hyphen (or be the literal 'lovelace')"


def test_every_dashboard_entry_has_yaml_mode_and_filename():
    lovelace = _dashboards_package()
    for slug, entry in lovelace["dashboards"].items():
        assert entry["mode"] == "yaml", f"{slug}: entries must declare mode: yaml"
        assert entry.get("filename"), f"{slug}: entries must declare filename"
        # the global lovelace mode must stay storage so the UI Overview
        # strategy dashboard keeps working
        assert lovelace["mode"] == "storage"


def test_dashboard_files_exist_and_are_valid_lovelace():
    lovelace = _dashboards_package()
    for slug, entry in lovelace["dashboards"].items():
        path = DASHBOARDS_DIR / Path(entry["filename"]).name
        assert path.exists(), f"{slug}: {entry['filename']} missing from config/dashboards"
        doc = yaml.safe_load(path.read_text(encoding="utf-8"))
        assert isinstance(doc.get("views"), list) and doc["views"], f"{slug}: dashboard must carry a views list"
        for view in doc["views"]:
            assert view.get("type") == "sections", f"{slug}: views must be sections (this repo's dashboard convention)"
            assert view.get("path") == slug, f"{slug}: view path must match the dashboard url slug"


def test_dashboard_entities_exist_in_the_config_tree():
    """Every entity referenced by a dashboard must be known to the repo —
    either it is a live-sensor entity the weather station/GW3000B provides
    (verified against the live instance when these tests were written) or a
    deliberately-declared integration entity (weather.forecast_home from
    Met.no). A typo here renders silently as 'entity unavailable' on the
    dashboard. Git cannot see live entities, so this asserts the reference
    syntax and that each entity is explicitly allow-listed below."""
    lovelace = _dashboards_package()
    known = {
        # GW3000B weather station
        "sensor.gw3000b_outdoor_temperature",
        "sensor.gw3000b_humidity",
        "sensor.gw3000b_wind_speed",
        "sensor.gw3000b_wind_gust",
        "sensor.gw3000b_max_daily_wind_gust",
        "sensor.gw3000b_wind_direction_10m_avg",
        "sensor.gw3000b_feels_like_temperature",
        "sensor.gw3000b_windchill",
        "sensor.gw3000b_dewpoint",
        "sensor.gw3000b_relative_pressure",
        "sensor.gw3000b_uv_index",
        "sensor.gw3000b_solar_radiation",
        "sensor.gw3000b_rain_rate_piezo",
        "sensor.gw3000b_hourly_rain_piezo",
        "sensor.gw3000b_24h_rain_piezo",
        "sensor.gw3000b_daily_rain_piezo",
        "sensor.gw3000b_event_rain_piezo",
        "sensor.gw3000b_weekly_rain_piezo",
        "sensor.gw3000b_monthly_rain_piezo",
        "sensor.gw3000b_yearly_rain_piezo",
        "sensor.gw3000b_indoor_temperature",
        "sensor.gw3000b_indoor_humidity",
        "sensor.gw3000b_indoor_dewpoint",
        # interior room sensors
        "sensor.living_room_firefly_livingroom_living_room_sensor_temperature",
        "sensor.living_room_firefly_livingroom_living_room_sensor_humidity",
        "sensor.kitchen_firefly_livingroom_livingroom_sensor_temperature",
        "sensor.kitchen_firefly_livingroom_livingroom_sensor_humidity",
        "sensor.water_valve_actuator_air_temperature",
        # Sonos speakers + group coordinator (verified live 2027-01-01)
        "media_player.kitchen_kitchen",
        "media_player.living_room_2_2",
        "media_player.dining_room_dining_room",
        "media_player.pool_room_pool_room",
        "media_player.bedroom_bedroom",
        "media_player.living_room_pair_living_room_pair",
        # music source (Spotify integration; available during Connect sessions)
        "media_player.spotify",
        # TV: SHIELD Android TV + Plex client players (verified live 2027-01-01)
        "media_player.shield",
        "media_player.plex_plex_for_android_tv_firetv_stick_4k_max",
        "media_player.plex_plex_for_android_tv_shield_android_tv",
        "media_player.plex_plex_for_roku_roku_ultra",
        "media_player.plex_bananie_plex_for_roku_bananiieeroku",
        "media_player.plex_bananie_plex_for_apple_tv_apple_tv",
        "media_player.plex_plex_for_ios_iphone",
        "media_player.plex_bananie_plex_for_ios_iphone",
        "media_player.plex_plex_for_windows_hitagi",
        # voice satellites + tablet (present on the dashboard's player set)
        "media_player.respeaker_kitchen_media_player",
        "media_player.home_assistant_voice_0a18d2_media_player",
        "media_player.tablet_media_player",
        # forecast source (Met.no — added via UI, see PR #3004)
        "weather.forecast_home",
    }
    referenced = set()
    for slug, entry in lovelace["dashboards"].items():
        path = DASHBOARDS_DIR / Path(entry["filename"]).name
        doc = yaml.safe_load(path.read_text(encoding="utf-8"))
        blob = yaml.safe_dump(doc.get("views", []))
        referenced |= set(re.findall(r"entity: ([a-zA-Z0-9_.]+)", blob))
    assert referenced, "dashboard references no entities"
    unknown = referenced - known
    assert not unknown, f"dashboard references unknown entities: {sorted(unknown)}"
