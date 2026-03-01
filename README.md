# TelcoGuard Pi – Sensor Transmitter

Transmits sensor readings (temperature, humidity, smoke) to the TelcoGuard backend API.

> **This script does not control any hardware.** It only reads already-processed sensor data from a shared file and sends it to the backend.

---

## How It Works

Your existing sensor/actuator code writes current readings to a JSON file (default: `/tmp/sensor_data.json`):

```json
{
  "temperature": 27.4,
  "humidity":    55.2,
  "smoke":       18.0
}
```

The transmitter reads that file every N seconds and POSTs the values to the TelcoGuard backend.

---

## Setup

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure environment
```bash
cp .env.example .env
nano .env
```

Set the following in `.env`:
| Variable | Description | Default |
|---|---|---|
| `BACKEND_URL` | URL of your TelcoGuard backend | `http://localhost:3001` |
| `API_KEY` | Must match `INGEST_API_KEY` in backend | *(required)* |
| `SITE_ID` | Which site this Pi belongs to | `site-001` |
| `INTERVAL_SECONDS` | How often to transmit (seconds) | `10` |
| `SENSOR_DATA_FILE` | Path to the JSON file your sensor code writes | `/tmp/sensor_data.json` |

### 3. Run

**Real mode** (reads from your sensor data file):
```bash
python transmitter.py
```

**Simulate mode** (generates random values — no hardware needed):
```bash
python transmitter.py --simulate
```

---

## Run as a systemd Service (auto-start on boot)

```bash
sudo nano /etc/systemd/system/telcoguard-transmitter.service
```

```ini
[Unit]
Description=TelcoGuard Sensor Transmitter
After=network.target

[Service]
User=pi
WorkingDirectory=/home/pi/telco-guard/pi-sensor
ExecStart=/usr/bin/python3 /home/pi/telco-guard/pi-sensor/transmitter.py
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl enable telcoguard-transmitter
sudo systemctl start  telcoguard-transmitter
sudo systemctl status telcoguard-transmitter
```

---

## Expected Console Output

```
[BOOT] TelcoGuard Transmitter starting
       Mode:      REAL
       Backend:   http://192.168.1.100:3001
       Site ID:   site-001
       Interval:  10s
       Data file: /tmp/sensor_data.json

[10:45:01] #0001 OK  | temp=27.4°C  humid=55.2%  smoke=18.0ppm
[10:45:11] #0002 OK  | temp=27.6°C  humid=55.0%  smoke=18.5ppm
```
