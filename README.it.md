# Laica BLE Scale

Componente personalizzato per Home Assistant per la **bilancia smart Laica PS7002L**. Teoricamente dovrebbe supportare anche altri modelli che usano il protocollo YoHealth BLE.

Legge peso, impedenza e dati di composizione corporea direttamente dagli annunci BLE della bilancia — senza bisogno di pairing o connessione.

## Caratteristiche

- **Scansione BLE passiva** — nessun accoppiamento necessario, la bilancia deve solo essere nel raggio d'azione
- **Peso** — letture in tempo reale del peso in kg
- **Impedenza** — impedenza corporea (Ω) misurata a piedi nudi
- **Supporto multi-utente** — rilevamento automatico dell'utente in base alla fascia di peso, o selezione manuale tramite service call
- **Composizione corporea** — BMI, percentuale di grasso corporeo, BMR, acqua corporea, massa muscolare, massa ossea per ogni profilo
- **Modalità ospite** — funziona senza alcuna configurazione

## Requisiti

- Home Assistant 2024.x o successivo con Bluetooth abilitato
- Un adattatore Bluetooth (integrato o chiavetta USB) raggiungibile da HA
- Laica PS7002L (o qualsiasi bilancia che usi il protocollo YoHealth con Company ID `0xA102`)

## Installazione

### Tramite HACS (consigliato)

1. Assicurati che [HACS](https://hacs.xyz/) sia installato nel tuo Home Assistant
2. Vai su **HACS → Integrazioni → Repository personalizzate**
3. Aggiungi `https://github.com/giazack/Laica-BLE-Scale` con categoria **Integrazione**
4. Clicca **Installa** sull'integrazione Laica BLE Scale
5. Riavvia Home Assistant
6. Vai su **Impostazioni → Dispositivi e servizi → Aggiungi integrazione → Laica BLE Scale**

#### SCP (da qualsiasi computer nella rete)

Se hai l'accesso SSH abilitato su HAOS (tramite il componente aggiuntivo SSH), puoi copiare i file direttamente dal tuo computer:

```bash
scp -r custom_components root@INDIRIZZO_IP_HA:/config/custom_components/
```

Poi riavvia Home Assistant:

```bash
ssh root@INDIRIZZO_IP_HA 'ha core restart'
```

## Configurazione

I profili sono definiti in `configuration.yaml`:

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

### Campi del profilo

| Campo | Obbligatorio | Descrizione |
|-------|-------------|-------------|
| `name` | ✅ | Nome del profilo |
| `height` | ✅ | Altezza in cm (50–250) |
| `birth_year` | ✅ | Anno di nascita (1920–2100) |
| `gender` | ✅ | `male` (maschio) o `female` (femmina) |
| `weight_min` | | Limite inferiore per il rilevamento automatico (kg) |
| `weight_max` | | Limite superiore per il rilevamento automatico (kg) |

### Services

Una volta configurata l'integrazione, puoi usare questi servizi:

| Service | Descrizione |
|---------|-------------|
| `laica_scale.set_user` | Seleziona manualmente un utente per 2 minuti (es. da un'automazione) |
| `laica_scale.clear_user` | Ripristina immediatamente la modalità ospite |

### Esempio di automazione

```yaml
alias: "Imposta utente bilancia su Mario"
trigger:
  - platform: state
    entity_id: binary_sensor.mario_e_in_casa
    to: "on"
action:
  - service: laica_scale.set_user
    data:
      name: "Mario"
```

## Sensori

L'integrazione crea i seguenti sensori:

### Sensori raw (sempre presenti)

| Sensore | Unità | Descrizione |
|---------|-------|-------------|
| `sensor.laica_scale_weight` | kg | Lettura corrente del peso |
| `sensor.laica_scale_impedance` | Ω | Impedenza corporea (a piedi nudi) |
| `sensor.laica_scale_current_user` | — | Utente rilevato o selezionato manualmente |

### Sensori del profilo (un set per ogni profilo)

| Sensore | Unità | Descrizione |
|---------|-------|-------------|
| `sensor.<profilo>_weight` | kg | Peso |
| `sensor.<profilo>_bmi` | kg/m² | Indice di Massa Corporea |
| `sensor.<profilo>_body_fat` | % | Percentuale di grasso corporeo stimata |
| `sensor.<profilo>_fat_mass` | kg | Massa grassa stimata |
| `sensor.<profilo>_bmr` | kcal | Metabolismo Basale |
| `sensor.<profilo>_body_water` | kg | Acqua corporea totale stimata |
| `sensor.<profilo>_muscle_mass` | kg | Massa muscolare stimata |
| `sensor.<profilo>_bone_mass` | kg | Massa ossea stimata |

## Come funziona

La bilancia trasmette annunci BLE come dati del produttore con Company ID `0xA102`. Ogni pacchetto è di 12 byte e contiene peso, impedenza e flag di stato. L'integrazione ascolta passivamente questi pacchetti e li analizza — nessuna connessione Bluetooth viene mai stabilita.

I valori di composizione corporea sono calcolati usando formule standard:
- **BMI** — peso / altezza²
- **Grasso corporeo** — formula di Deurenberg (BMI × 1.20 + Età × 0.23 − 10.8 × Sesso − 5.4)
- **BMR** — equazione di Mifflin-St Jeor
- **Acqua corporea** — formula di Watson
- **Massa ossea** — ~15% della massa magra

## Crediti del protocollo

Questa integrazione è resa possibile grazie alla ricerca di reverse engineering documentata nella guida [Reverse Engineering BLE Devices](https://reverse-engineering-ble-devices.readthedocs.io/en/latest/index.html), che ha fornito informazioni chiave sul protocollo di annunci YoHealth utilizzato dalle bilance Laica.

## Dichiarazione di non responsabilità

I valori di composizione corporea sono stime basate su formule standard e potrebbero differire dai calcoli dell'app ufficiale della bilancia. Questo progetto non è affiliato con Laica S.p.A.
