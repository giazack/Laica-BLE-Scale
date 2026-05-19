"""Laica BLE Scale integration for Home Assistant."""

import logging

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers import config_validation as cv


from .const import (
    DOMAIN,
    YAML_PROFILES,
    ATTR_CURRENT_USER,
    SERVICE_SET_USER,
    SERVICE_CLEAR_USER,
    CONF_PROFILES,
    CONF_PROFILE_NAME,
    CONF_HEIGHT,
    CONF_BIRTH_YEAR,
    CONF_GENDER,
    CONF_WEIGHT_MIN,
    CONF_WEIGHT_MAX,
    GENDER_MALE,
    GENDER_FEMALE,
    USER_TIMEOUT_MINUTES,
)

_LOGGER = logging.getLogger(__name__)

PLATFORMS = [Platform.SENSOR]

PROFILE_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_PROFILE_NAME): cv.string,
        vol.Required(CONF_HEIGHT): vol.All(vol.Coerce(int), vol.Range(min=50, max=250)),
        vol.Required(CONF_BIRTH_YEAR): vol.All(vol.Coerce(int), vol.Range(min=1920, max=2100)),
        vol.Required(CONF_GENDER): vol.In([GENDER_MALE, GENDER_FEMALE]),
        vol.Optional(CONF_WEIGHT_MIN): vol.All(vol.Coerce(float), vol.Range(min=10, max=300)),
        vol.Optional(CONF_WEIGHT_MAX): vol.All(vol.Coerce(float), vol.Range(min=10, max=300)),
    }
)

CONFIG_SCHEMA = vol.Schema(
    {
        DOMAIN: vol.Schema(
            {
                vol.Optional(CONF_PROFILES, default=[]): vol.All(
                    cv.ensure_list, [PROFILE_SCHEMA]
                ),
            }
        ),
    },
    extra=vol.ALLOW_EXTRA,
)

SET_USER_SCHEMA = vol.Schema(
    {
        vol.Required("name"): cv.string,
    }
)


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    """Set up the integration from YAML."""
    if DOMAIN not in config:
        return True

    yaml_profiles = config[DOMAIN].get(CONF_PROFILES, [])
    _LOGGER.info("Loaded %d profiles from configuration.yaml", len(yaml_profiles))

    hass.data.setdefault(DOMAIN, {})
    hass.data[DOMAIN][YAML_PROFILES] = yaml_profiles

    return True


def _get_entry_data(hass: HomeAssistant) -> dict | None:
    """Get data dict from the first active config entry."""
    domain_data = hass.data.get(DOMAIN, {})
    for entry_id, data in domain_data.items():
        if entry_id == YAML_PROFILES:
            continue
        if isinstance(data, dict) and ATTR_CURRENT_USER in data:
            return data
    return None


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Laica BLE Scale from a config entry."""
    _LOGGER.info("Setting up Laica BLE Scale integration")

    yaml_profiles = hass.data.get(DOMAIN, {}).get(YAML_PROFILES, [])

    hass.data.setdefault(DOMAIN, {})
    hass.data[DOMAIN][entry.entry_id] = {
        ATTR_CURRENT_USER: None,
        "unsub_timer": None,
        "timer_gen": 0,
    }
    hass.data[DOMAIN][YAML_PROFILES] = yaml_profiles


    async def handle_set_user(call: ServiceCall) -> None:
        """Handle set_user service call."""
        name = call.data["name"]
        entry_data = _get_entry_data(hass)
        if entry_data is None:
            _LOGGER.warning("No active Laica Scale entry found")
            return

        # Cancel any pending timer
        if entry_data.get("unsub_timer"):
            entry_data["unsub_timer"].cancel()

        entry_data[ATTR_CURRENT_USER] = name
        entry_data["timer_gen"] += 1
        gen = entry_data["timer_gen"]

        async def _timer_done(generation: int) -> None:
            if entry_data.get("timer_gen") == generation:
                entry_data[ATTR_CURRENT_USER] = None

        entry_data["unsub_timer"] = hass.loop.call_later(
            USER_TIMEOUT_MINUTES * 60,
            lambda: hass.async_create_task(_timer_done(gen)),
        )

    async def handle_clear_user(call: ServiceCall) -> None:
        """Handle clear_user service call."""
        entry_data = _get_entry_data(hass)
        if entry_data is None:
            _LOGGER.warning("No active Laica Scale entry found")
            return
        entry_data[ATTR_CURRENT_USER] = None
        if entry_data.get("unsub_timer"):
            entry_data["unsub_timer"].cancel()
            entry_data["unsub_timer"] = None

    # Register services once at domain level
    if not hass.services.has_service(DOMAIN, SERVICE_SET_USER):
        hass.services.async_register(
            DOMAIN, SERVICE_SET_USER, handle_set_user, schema=SET_USER_SCHEMA
        )
    if not hass.services.has_service(DOMAIN, SERVICE_CLEAR_USER):
        hass.services.async_register(DOMAIN, SERVICE_CLEAR_USER, handle_clear_user)

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    _LOGGER.info("Unloading Laica BLE Scale integration")

    data = hass.data[DOMAIN].get(entry.entry_id)
    if data and data.get("unsub_timer"):
        data["unsub_timer"].cancel()

    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)

    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id, None)

    # Clean up domain-level services when the last entry is removed
    remaining = [k for k in hass.data.get(DOMAIN, {}) if k != YAML_PROFILES]
    if not remaining:
        hass.services.async_remove(DOMAIN, SERVICE_SET_USER)
        hass.services.async_remove(DOMAIN, SERVICE_CLEAR_USER)
        hass.data.pop(DOMAIN, None)

    return unload_ok
