#!/usr/bin/env python3
"""
TelcoGuard — Raspberry Pi Sensor Data Transmitter
==================================================
Reads pre-processed sensor values (temperature, humidity, smoke)
from your existing sensor/actuator code and POSTs them to the
TelcoGuard backend API.

This script DOES NOT control hardware. It only reads data and transmits it.

Usage:
  python transmitter.py               # real sensor mode (reads from sensors.json)
  python transmitter.py --simulate    # simulation mode (no hardware required)

Configuration via .env file (see .env.example).
"""

import argparse
import json
import os
import random
import sys
import time

import requests
from dotenv import load_dotenv

load_dotenv()

# ── Config ───────────
BACKEND_URL      = os.getenv("BACKEND_URL", "http://localhost:3001")
API_KEY          = os.getenv("API_KEY", "")
SITE_ID          = os.getenv("SITE_ID", "site-001")
INTERVAL_SECONDS = int(os.getenv("INTERVAL_SECONDS", "10"))
SENSOR_DATA_FILE = os.getenv("SENSOR_DATA_FILE", "/tmp/sensor_data.json")
# ───────────────


def read_sensor_data() -> dict:
    """
    Read sensor values produced by your existing sensor/actuator code.

    Your Pi's existing code should write a JSON file to SENSOR_DATA_FILE
    (default: /tmp/sensor_data.json) with the following structure:

        {
          "temperature": 27.4,   (°C)
          "humidity":    55.2,   (%)
          "smoke":       18.0    (ppm — or a boolean/0-100 analog reading)
        }

    This function reads that file and returns the values.
    """
    try:
        with open(SENSOR_DATA_FILE, "r") as f:
            data = json.load(f)
        # Validate expected keys
        for key in ("temperature", "humidity", "smoke"):
            if key not in data:
                raise ValueError(f"Missing sensor key: '{key}'")
        return {
            "temperature": float(data["temperature"]),
            "humidity":    float(data["humidity"]),
            "smoke":       float(data["smoke"]),
        }
    except FileNotFoundError:
        raise RuntimeError(
            f"Sensor data file not found: {SENSOR_DATA_FILE}\n"
            "Make sure your existing sensor script is writing to that path, "
            "or set SENSOR_DATA_FILE in .env to the correct path."
        )
    except (json.JSONDecodeError, ValueError) as e:
        raise RuntimeError(f"Invalid sensor data file: {e}")


def simulate_sensor_data() -> dict:
    """Generate realistic fake sensor readings for testing without hardware."""
    return {
        "temperature": round(random.uniform(20.0, 35.0), 1),
        "humidity":    round(random.uniform(40.0, 70.0), 1),
        "smoke":       round(random.uniform(5.0,  30.0), 1),
    }


def transmit(sensor_values: dict) -> bool:
    """POST sensor values to the TelcoGuard backend. Returns True on success."""
    url     = f"{BACKEND_URL.rstrip('/')}/api/ingest"
    payload = {"siteId": SITE_ID, "sensors": sensor_values}
    headers = {
        "Content-Type": "application/json",
        "X-API-Key":    API_KEY,
    }

    try:
        response = requests.post(url, json=payload, headers=headers, timeout=10)
        if response.status_code == 200:
            return True
        else:
            print(f"[ERROR] Backend returned {response.status_code}: {response.text}")
            return False
    except requests.exceptions.ConnectionError:
        print(f"[ERROR] Cannot connect to backend at {url}")
        return False
    except requests.exceptions.Timeout:
        print("[ERROR] Request timed out after 10 seconds")
        return False


def main():
    parser = argparse.ArgumentParser(description="TelcoGuard Sensor Transmitter")
    parser.add_argument(
        "--simulate",
        action="store_true",
        help="Use simulated sensor values instead of reading from sensor data file",
    )
    args = parser.parse_args()

    mode = "SIMULATE" if args.simulate else "REAL"
    print(f"[BOOT] TelcoGuard Transmitter starting")
    print(f"       Mode:     {mode}")
    print(f"       Backend:  {BACKEND_URL}")
    print(f"       Site ID:  {SITE_ID}")
    print(f"       Interval: {INTERVAL_SECONDS}s")
    if not args.simulate:
        print(f"       Data file: {SENSOR_DATA_FILE}")
    print()

    if not API_KEY:
        print("[WARN] API_KEY is not set. Requests will be rejected by the backend.")

    cycle = 0
    while True:
        cycle += 1
        try:
            if args.simulate:
                values = simulate_sensor_data()
            else:
                values = read_sensor_data()

            ok = transmit(values)
            status = "OK" if ok else "FAIL"
            print(
                f"[{time.strftime('%H:%M:%S')}] #{cycle:04d} {status} | "
                f"temp={values['temperature']}°C  "
                f"humid={values['humidity']}%  "
                f"smoke={values['smoke']}ppm"
            )

        except RuntimeError as e:
            print(f"[{time.strftime('%H:%M:%S')}] #{cycle:04d} ERROR — {e}")

        time.sleep(INTERVAL_SECONDS)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n[STOP] Transmitter stopped by user.")
        sys.exit(0)
