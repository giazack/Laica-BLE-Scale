"""Sensor platform for Laica BLE Scale."""

import logging

from homeassistant.components import bluetooth
from homeassistant.components.bluetooth import (
    BluetoothScanningMode,
    BluetoothChange,
    BluetoothServiceInfoBleak,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_UNKNOWN
from homeassistant.core import HomeAssistant, callback

from .const import (
    DOMAIN,
    YAML_PROFILES,
    COMPANY_ID_YOHEALTH,
    CONF_PROFILE_NAME,
    CONF_WEIGHT_MIN,
    CONF_WEIGHT_MAX,
    ATTR_CURRENT_USER,
    PAYLOAD_LENGTH,
    BYTE_PRODUCT_TYPE,
    BYTE_STATUS_STABLE,
    BYTE_FOOTER,
    WEIGHT_MIN,
    WEIGHT_MAX,
    IMPEDANCE_IDLE,
)

from .sensor_entities import (
    LaicaWeightSensor,
    LaicaImpedanceSensor,
    CurrentUserSensor,
    PROFILE_SENSOR_TYPES,
)

_LOGGER = logging.getLogger(__name__)


def _parse_payload(payload: bytes) -> dict | None:
    """Parse Laica scale payload (12 bytes)."""
    if len(payload) != PAYLOAD_LENGTH:
        return None

    if payload[0] != BYTE_PRODUCT_TYPE:
        return None

    if payload[11] != BYTE_FOOTER:
        return None

    if payload[1] != BYTE_STATUS_STABLE:
        return None

    weight_raw = int.from_bytes(payload[2:4], byteorder="big")
    if weight_raw < WEIGHT_MIN or weight_raw > WEIGHT_MAX:
        return None

    weight_kg = weight_raw / 10.0

    # Byte 6 = raw impedance (8-bit). 0xFF / 0x00 means not measured (with shoes).
    impedance = payload[6]
    if impedance in IMPEDANCE_IDLE:
        impedance = None

    return {
        "weight": weight_kg,
        "impedance": impedance,
        "raw": payload.hex(),
    }


def _find_matching_profile(profiles: list, weight_kg: float) -> str | None:
    """Find profile matching weight range (supports min-only, max-only, or both)."""
    for profile in profiles:
        w_min = profile.get(CONF_WEIGHT_MIN)
        w_max = profile.get(CONF_WEIGHT_MAX)
        if w_min is None and w_max is None:
            continue
        if w_min is not None and weight_kg < w_min:
            continue
        if w_max is not None and weight_kg > w_max:
            continue
        return profile[CONF_PROFILE_NAME]
    return None


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities):
    """Set up sensor platform from config entry."""
    _LOGGER.info("Setting up Laica BLE Scale sensor platform")

    name = entry.data.get("name", "Laica Scale")
    profiles = hass.data.get(DOMAIN, {}).get(YAML_PROFILES, [])
    _LOGGER.info("Loaded %d profiles from YAML", len(profiles))
    for p in profiles:
        _LOGGER.info("  Profile: %s (weight range: %s-%s)", 
                     p.get(CONF_PROFILE_NAME), 
                     p.get(CONF_WEIGHT_MIN), 
                     p.get(CONF_WEIGHT_MAX))

    entry_id = entry.entry_id

    # Raw sensors
    weight_sensor = LaicaWeightSensor(name, f"{entry_id}_weight")
    impedance_sensor = LaicaImpedanceSensor(f"{name} Impedance", f"{entry_id}_impedance")
    current_user_sensor = CurrentUserSensor(f"{name} Current User", f"{entry_id}_current_user")

    entities = [weight_sensor, impedance_sensor, current_user_sensor]

    # Profile sensors
    profile_sensors = {}
    for profile in profiles:
        pname = profile[CONF_PROFILE_NAME]
        profile_sensors[pname] = {}
        for skey, scls in PROFILE_SENSOR_TYPES.items():
            uid = f"{entry_id}_{pname}_{skey}"
            sensor = scls(pname, uid, profile)
            profile_sensors[pname][skey] = sensor
            entities.append(sensor)

    async_add_entities(entities)

    @callback
    def _async_discovered_device(
        service_info: BluetoothServiceInfoBleak,
        change: BluetoothChange,
    ) -> None:
        """Handle discovered BLE device."""
        if COMPANY_ID_YOHEALTH not in service_info.manufacturer_data:
            return

        payload = service_info.manufacturer_data[COMPANY_ID_YOHEALTH]
        scale_data = _parse_payload(payload)

        if scale_data is None:
            return

        _LOGGER.debug("Received scale data: %s", scale_data)

        weight_kg = scale_data["weight"]
        impedance = scale_data.get("impedance")

        # Update raw sensors
        weight_sensor._attr_native_value = weight_kg
        weight_sensor.async_write_ha_state()

        if impedance is not None:
            impedance_sensor._attr_native_value = impedance
        else:
            impedance_sensor._attr_native_value = None
        impedance_sensor.async_write_ha_state()

        # Determine user
        current_user = None

        # 1. Check manual selection (stored in hass.data[DOMAIN][entry.entry_id])
        entry_data = hass.data.get(DOMAIN, {}).get(entry.entry_id, {})
        manual_user = entry_data.get(ATTR_CURRENT_USER)
        if manual_user:
            current_user = manual_user
            _LOGGER.debug("Manual user active: %s", current_user)

        # 2. Fallback to auto-detect by weight range
        if not current_user and profiles:
            matched = _find_matching_profile(profiles, weight_kg)
            if matched:
                current_user = matched
                _LOGGER.debug("Auto-detected user: %s (weight %.1f)", current_user, weight_kg)
            else:
                _LOGGER.debug("No profile matches weight %.1f kg", weight_kg)

        # 3. Default: guest
        if not current_user:
            current_user = "guest"
            _LOGGER.debug("No user matched, defaulting to guest")

        # Update current_user sensor
        current_user_sensor._attr_native_value = current_user
        current_user_sensor.async_write_ha_state()

        # Update profile sensors
        if current_user in profile_sensors:
            _LOGGER.debug("Updating profile sensors for %s", current_user)
            for sensor in profile_sensors[current_user].values():
                sensor.update_weight(weight_kg)
        else:
            _LOGGER.debug("No profile sensors for %s, only raw sensors updated", current_user)

    cancel_callback = bluetooth.async_register_callback(
        hass,
        _async_discovered_device,
        {"manufacturer_ids": [COMPANY_ID_YOHEALTH]},
        BluetoothScanningMode.ACTIVE,
    )

    entry.async_on_unload(cancel_callback)

    return True
