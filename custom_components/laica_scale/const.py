"""Constants for Laica BLE Scale integration."""

DOMAIN = "laica_scale"
YAML_PROFILES = "yaml_profiles"

COMPANY_ID_YOHEALTH = 0xA102

CONF_MAC_ADDRESS = "mac_address"
CONF_PROFILES = "profiles"
CONF_NAME = "name"

# Profile fields
CONF_PROFILE_NAME = "name"
CONF_HEIGHT = "height"
CONF_BIRTH_YEAR = "birth_year"
CONF_GENDER = "gender"
CONF_WEIGHT_MIN = "weight_min"
CONF_WEIGHT_MAX = "weight_max"

GENDER_MALE = "male"
GENDER_FEMALE = "female"

# User state
ATTR_CURRENT_USER = "current_user"
SERVICE_SET_USER = "set_user"
SERVICE_CLEAR_USER = "clear_user"
USER_TIMEOUT_MINUTES = 2

# Payload constants
PAYLOAD_LENGTH = 12
BYTE_PRODUCT_TYPE = 0x09
BYTE_STATUS_STABLE = 0xFF
BYTE_FOOTER = 0xAA
WEIGHT_MIN = 200
WEIGHT_MAX = 2000
IMPEDANCE_IDLE = [0xFF, 0x00]


def calc_age(birth_year: int) -> int:
    """Calculate age from birth year (approximate, no month/day available)."""
    from datetime import datetime
    now = datetime.now()
    return now.year - birth_year


def calc_bmi(weight_kg: float, height_cm: int) -> float:
    """BMI = weight / height^2."""
    height_m = height_cm / 100.0
    return round(weight_kg / (height_m * height_m), 1)


def calc_body_fat(weight_kg: float, height_cm: int, age: int, gender: str) -> float:
    """Deurenberg formula: BF% = 1.20*BMI + 0.23*Age - 10.8*Gender - 5.4."""
    bmi = calc_bmi(weight_kg, height_cm)
    is_male = 1.0 if gender == GENDER_MALE else 0.0
    bf = (1.20 * bmi) + (0.23 * age) - (10.8 * is_male) - 5.4
    return round(max(3.0, min(bf, 50.0)), 1)


def calc_bmr(weight_kg: float, height_cm: int, age: int, gender: str) -> float:
    """Mifflin-St Jeor: 10*w + 6.25*h - 5*a + offset."""
    if gender == GENDER_MALE:
        bmr = (10 * weight_kg) + (6.25 * height_cm) - (5 * age) + 5
    else:
        bmr = (10 * weight_kg) + (6.25 * height_cm) - (5 * age) - 161
    return round(bmr, 0)


def calc_body_water(weight_kg: float, height_cm: int, age: int, gender: str) -> float:
    """Watson formula for Total Body Water."""
    if gender == GENDER_MALE:
        tbw = 2.447 - (0.09156 * age) + (0.1074 * height_cm) + (0.3362 * weight_kg)
    else:
        tbw = -2.097 + (0.1069 * height_cm) + (0.2466 * weight_kg)
    return round(max(tbw, 0), 1)


def calc_fat_mass(weight_kg: float, height_cm: int, age: int, gender: str) -> float:
    """Fat mass in kg."""
    bf_pct = calc_body_fat(weight_kg, height_cm, age, gender)
    return round(weight_kg * bf_pct / 100.0, 1)


def calc_muscle_mass(weight_kg: float, height_cm: int, age: int, gender: str) -> float:
    """Lean body mass estimate (weight - fat mass - bone mass)."""
    fat_mass = calc_fat_mass(weight_kg, height_cm, age, gender)
    bone = calc_bone_mass(weight_kg, height_cm, age, gender)
    return round(weight_kg - fat_mass - bone, 1)


def calc_bone_mass(weight_kg: float, height_cm: int, age: int, gender: str) -> float:
    """Bone mass ~15% of lean body mass."""
    fat_mass = calc_fat_mass(weight_kg, height_cm, age, gender)
    lean = weight_kg - fat_mass
    return round(0.15 * lean, 1)
