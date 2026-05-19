# Laica BLE Scale

Home Assistant custom component for the **Laica PS7002L** smart scale. In theory it should also support other models using the YoHealth BLE protocol.

Reads weight, impedance, and body composition data directly from the scale's BLE advertisements — no pairing or connection required.

## Features

- **Passive BLE scanning** — no pairing needed, the scale just needs to be within range
- **Weight** — real-time weight readings in kg
- **Impedance** — body impedance (Ω) measured when barefoot
- **Multi-user support** — automatic user detection by weight range, or manual selection via service call
- **Body composition** — BMI, body fat %, BMR, body water, muscle mass, bone mass per profile
- **Guest mode** — works without any configuration

## Requirements

- Home Assistant 2024.x or later with Bluetooth enabled
- A Bluetooth adapter (built-in or USB dongle) reachable by HA
- Laica PS7002L (or any scale using the YoHealth protocol with Company ID `0xA102`)

## Installation

### Via HACS (recommended)

1. Make sure [HACS](https://hacs.xyz/) is installed in your Home Assistant
2. Go to **HACS → Integrations → Custom repositories**
3. Add `https://github.com/giazack/Laica-BLE-Scale` with category **Integration**
4. Click **Install** on the Laica BLE Scale integration
5. Restart Home Assistant
6. Go to **Settings → Devices & Services → Add Integration → Laica BLE Scale**

#### SCP (from any computer on the network)

If you have SSH access enabled on HAOS (via the SSH add-on), you can copy the files directly from your computer:

```bash
scp -r custom_components root@HA_IP_ADDRESS:/config/custom_components/
```

Then restart Home Assistant:

```bash
ssh root@HA_IP_ADDRESS 'ha core restart'
```

## Configuration

Profiles are defined in `configuration.yaml`:

```yaml
laica_scale:
  profiles:
    - name: Mario
      height: 175
      birth_year: 1985
      gender: male
      weight_min: 70.0
      weight_max: 85.0
    - name: Anna
      height: 165
      birth_year: 1990
      gender: female
      weight_min: 55.0
      weight_max: 70.0
    - name: Alex
      height: 180
      birth_year: 2000
      gender: male
      weight_min: 75.0
      weight_max: 90.0
```

### Profile fields

| Field | Required | Description |
|-------|----------|-------------|
| `name` | ✅ | Profile name |
| `height` | ✅ | Height in cm (50–250) |
| `birth_year` | ✅ | Birth year (1920–2100) |
| `gender` | ✅ | `male` or `female` |
| `weight_min` | | Lower limit for auto-detection (kg) |
| `weight_max` | | Upper limit for auto-detection (kg) |

### Services

Once the integration is set up, you can use these services:

| Service | Description |
|---------|-------------|
| `laica_scale.set_user` | Manually select a user for 2 minutes (e.g. from an automation) |
| `laica_scale.clear_user` | Reset to guest mode immediately |

### Example automation

```yaml
alias: "Set scale user to Mario"
trigger:
  - platform: state
    entity_id: binary_sensor.mario_is_home
    to: "on"
action:
  - service: laica_scale.set_user
    data:
      name: "Mario"
```

## Sensors

The integration creates the following sensors:

### Raw sensors (always present)

| Sensor | Unit | Description |
|--------|------|-------------|
| `sensor.laica_scale_weight` | kg | Current weight reading |
| `sensor.laica_scale_impedance` | Ω | Body impedance (barefoot) |
| `sensor.laica_scale_current_user` | — | Detected or manually selected user |

### Profile sensors (one set per profile)

| Sensor | Unit | Description |
|--------|------|-------------|
| `sensor.<profile>_weight` | kg | Weight |
| `sensor.<profile>_bmi` | kg/m² | Body Mass Index |
| `sensor.<profile>_body_fat` | % | Estimated body fat percentage |
| `sensor.<profile>_fat_mass` | kg | Estimated fat mass |
| `sensor.<profile>_bmr` | kcal | Basal Metabolic Rate |
| `sensor.<profile>_body_water` | kg | Estimated total body water |
| `sensor.<profile>_muscle_mass` | kg | Estimated muscle mass |
| `sensor.<profile>_bone_mass` | kg | Estimated bone mass |

## How it works

The scale broadcasts BLE advertisements as manufacturer data with Company ID `0xA102`. Each packet is 12 bytes containing weight, impedance, and status flags. The integration listens for these packets passively and parses them — no Bluetooth connection is ever established.

Body composition values are calculated using standard formulas:
- **BMI** — weight / height²
- **Body Fat** — Deurenberg formula (BMI × 1.20 + Age × 0.23 − 10.8 × Gender − 5.4)
- **BMR** — Mifflin-St Jeor equation
- **Body Water** — Watson formula
- **Bone Mass** — ~15% of lean body mass

## Protocol credits

This integration is made possible by the reverse-engineering research documented in the [Reverse Engineering BLE Devices](https://reverse-engineering-ble-devices.readthedocs.io/en/latest/index.html) guide, which provided key insights into the YoHealth advertisement protocol used by Laica scales.

## Disclaimer

Body composition values are estimates based on standard formulas and may differ from the scale's own app calculations. This project is not affiliated with Laica S.p.A.
