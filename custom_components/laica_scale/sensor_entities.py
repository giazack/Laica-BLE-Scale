"""Sensor entities for Laica BLE Scale."""

from homeassistant.components.sensor import (
    SensorEntity,
    SensorDeviceClass,
    SensorStateClass,
)
from homeassistant.const import UnitOfMass
from homeassistant.helpers.restore_state import RestoreEntity

from .const import (
    CONF_HEIGHT,
    CONF_BIRTH_YEAR,
    CONF_GENDER,
    calc_age,
    calc_bmi,
    calc_body_fat,
    calc_bmr,
    calc_body_water,
    calc_muscle_mass,
    calc_bone_mass,
)


class LaicaWeightSensor(SensorEntity, RestoreEntity):
    """Raw weight sensor."""

    _attr_device_class = SensorDeviceClass.WEIGHT
    _attr_native_unit_of_measurement = UnitOfMass.KILOGRAMS
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:scale-bathroom"
    _attr_should_poll = False

    def __init__(self, name: str, unique_id: str) -> None:
        self._attr_name = name
        self._attr_unique_id = unique_id

    async def async_added_to_hass(self) -> None:
        state = await self.async_get_last_state()
        if state and state.state not in (None, "unknown", "unavailable"):
            self._attr_native_value = float(state.state)


class LaicaImpedanceSensor(SensorEntity, RestoreEntity):
    """Raw impedance sensor."""

    _attr_icon = "mdi:flash"
    _attr_native_unit_of_measurement = "Ω"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_should_poll = False

    def __init__(self, name: str, unique_id: str) -> None:
        self._attr_name = name
        self._attr_unique_id = unique_id

    async def async_added_to_hass(self) -> None:
        state = await self.async_get_last_state()
        if state and state.state not in (None, "unknown", "unavailable"):
            self._attr_native_value = float(state.state)


class CurrentUserSensor(SensorEntity, RestoreEntity):
    """Shows current active user."""

    _attr_icon = "mdi:account"
    _attr_should_poll = False

    def __init__(self, name: str, unique_id: str) -> None:
        self._attr_name = name
        self._attr_unique_id = unique_id
        self._attr_native_value = "guest"

    async def async_added_to_hass(self) -> None:
        state = await self.async_get_last_state()
        if state and state.state not in (None, "unknown", "unavailable"):
            self._attr_native_value = state.state


class ProfileSensorEntity(SensorEntity, RestoreEntity):
    """Base class for profile-based sensors."""

    _attr_should_poll = False

    def __init__(self, profile_name: str, unique_id: str, profile_data: dict) -> None:
        self._attr_name = f"{profile_name} {self._sensor_label}"
        self._attr_unique_id = unique_id
        self._profile = profile_data
        self._attr_native_value = None

    async def async_added_to_hass(self) -> None:
        state = await self.async_get_last_state()
        if state and state.state not in (None, "unknown", "unavailable"):
            try:
                self._attr_native_value = self._value_type(float(state.state))
            except (ValueError, TypeError):
                pass

    @property
    def _age(self) -> int:
        """Calculate age from birth_year in profile (required by schema)."""
        if CONF_BIRTH_YEAR in self._profile:
            return calc_age(self._profile[CONF_BIRTH_YEAR])
        return 0

    @property
    def _value_type(self):
        return float

    def update_weight(self, weight_kg: float) -> None:
        """Recalculate and update with new weight."""
        self._attr_native_value = self._calculate(weight_kg)
        self.async_write_ha_state()

    def _calculate(self, weight_kg: float):
        raise NotImplementedError


class ProfileWeightSensor(ProfileSensorEntity):
    _sensor_label = "Weight"
    _attr_device_class = SensorDeviceClass.WEIGHT
    _attr_native_unit_of_measurement = UnitOfMass.KILOGRAMS
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:scale-bathroom"

    def _calculate(self, weight_kg: float):
        return round(weight_kg, 1)


class ProfileBMISensor(ProfileSensorEntity):
    _sensor_label = "BMI"
    _attr_icon = "mdi:human"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = "kg/m²"

    def _calculate(self, weight_kg: float):
        return calc_bmi(weight_kg, self._profile[CONF_HEIGHT])


class ProfileBodyFatSensor(ProfileSensorEntity):
    _sensor_label = "Body Fat"
    _attr_icon = "mdi:human"
    _attr_native_unit_of_measurement = "%"
    _attr_state_class = SensorStateClass.MEASUREMENT

    def _calculate(self, weight_kg: float):
        return calc_body_fat(
            weight_kg,
            self._profile[CONF_HEIGHT],
            self._age,
            self._profile[CONF_GENDER],
        )


class ProfileFatMassSensor(ProfileSensorEntity):
    _sensor_label = "Fat Mass"
    _attr_device_class = SensorDeviceClass.WEIGHT
    _attr_icon = "mdi:human"
    _attr_native_unit_of_measurement = UnitOfMass.KILOGRAMS
    _attr_state_class = SensorStateClass.MEASUREMENT

    def _calculate(self, weight_kg: float):
        bf = calc_body_fat(
            weight_kg,
            self._profile[CONF_HEIGHT],
            self._age,
            self._profile[CONF_GENDER],
        )
        return round(weight_kg * bf / 100.0, 1)


class ProfileBmrSensor(ProfileSensorEntity):
    _sensor_label = "BMR"
    _attr_icon = "mdi:lightning-bolt"
    _attr_native_unit_of_measurement = "kcal"
    _attr_state_class = SensorStateClass.MEASUREMENT

    def _calculate(self, weight_kg: float):
        return calc_bmr(
            weight_kg,
            self._profile[CONF_HEIGHT],
            self._age,
            self._profile[CONF_GENDER],
        )

    @property
    def _value_type(self):
        return int


class ProfileBodyWaterSensor(ProfileSensorEntity):
    _sensor_label = "Body Water"
    _attr_device_class = SensorDeviceClass.WEIGHT
    _attr_icon = "mdi:water"
    _attr_native_unit_of_measurement = UnitOfMass.KILOGRAMS
    _attr_state_class = SensorStateClass.MEASUREMENT

    def _calculate(self, weight_kg: float):
        return calc_body_water(
            weight_kg,
            self._profile[CONF_HEIGHT],
            self._age,
            self._profile[CONF_GENDER],
        )


class ProfileMuscleMassSensor(ProfileSensorEntity):
    _sensor_label = "Muscle Mass"
    _attr_device_class = SensorDeviceClass.WEIGHT
    _attr_icon = "mdi:arm-flex"
    _attr_native_unit_of_measurement = UnitOfMass.KILOGRAMS
    _attr_state_class = SensorStateClass.MEASUREMENT

    def _calculate(self, weight_kg: float):
        return calc_muscle_mass(
            weight_kg,
            self._profile[CONF_HEIGHT],
            self._age,
            self._profile[CONF_GENDER],
        )


class ProfileBoneMassSensor(ProfileSensorEntity):
    _sensor_label = "Bone Mass"
    _attr_device_class = SensorDeviceClass.WEIGHT
    _attr_icon = "mdi:bone"
    _attr_native_unit_of_measurement = UnitOfMass.KILOGRAMS
    _attr_state_class = SensorStateClass.MEASUREMENT

    def _calculate(self, weight_kg: float):
        return calc_bone_mass(
            weight_kg,
            self._profile[CONF_HEIGHT],
            self._age,
            self._profile[CONF_GENDER],
        )


# Map sensor type to class for factory creation
PROFILE_SENSOR_TYPES = {
    "weight": ProfileWeightSensor,
    "bmi": ProfileBMISensor,
    "body_fat": ProfileBodyFatSensor,
    "fat_mass": ProfileFatMassSensor,
    "bmr": ProfileBmrSensor,
    "body_water": ProfileBodyWaterSensor,
    "muscle_mass": ProfileMuscleMassSensor,
    "bone_mass": ProfileBoneMassSensor,
}
