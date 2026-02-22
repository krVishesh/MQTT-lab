# MQTT-lab

A MicroPython-based MQTT lab for **ESP32-C6 Zero** (Waveshare) boards. The project provides a **Publisher** and a **Subscriber** firmware that connect over WiFi to an MQTT broker, subscribe to topics, publish heartbeat and custom messages, and log over UART.

---

## Table of Contents

- [Overview](#overview)
- [Purpose](#purpose)
- [Hardware](#hardware)
- [Software Stack](#software-stack)
- [Project Structure](#project-structure)
- [Configuration](#configuration)
- [Firmware Scripts](#firmware-scripts)
- [UART Logging](#uart-logging)
- [MQTT Behavior](#mqtt-behavior)
- [Deployment](#deployment)
- [Troubleshooting](#troubleshooting)

---

## Overview

| Role        | Script         | Description |
|------------|----------------|-------------|
| **Publisher**  | `publisher.py` | Connects to broker, subscribes to a topic, publishes heartbeat every 5 s and an extra message to a target topic. |
| **Subscriber** | `subscribe.py` | Connects to broker, subscribes to a topic, publishes heartbeat every 5 s. Receives and logs all messages on the subscribed topic. |

Both scripts use the same WiFi/MQTT config pattern, UART-based logging, and automatic MQTT reconnection on connection loss.

### Purpose

This lab setup is designed for **studying MQTT behavior** and understanding MQTT protocol interactions in IoT environments. It was developed and used for **educational research on MQTT device security**, including studying common vulnerabilities, attack vectors, and defensive measures in MQTT-based IoT systems. The publisher/subscriber architecture allows for controlled experimentation with message flows, topic structures, and protocol-level analysis.

---

## Hardware

- **Board:** ESP32-C6 Zero  
- **Manufacturer:** Waveshare  
- **MCU:** ESP32-C6 (RISC-V, WiFi 6, BLE 5)

### UART Pins (logging)

| Signal | GPIO | Notes |
|--------|------|--------|
| TX     | 16   | Board → serial adapter |
| RX     | 17   | Serial adapter → board |
| Baud   | 115200 | Fixed in code |

Use a USB–serial adapter (3.3 V) and a terminal (e.g. Thonny, minicom, screen) at **115200 8N1** to view logs.

---

## Software Stack

- **Runtime:** MicroPython (ESP32-C6 build with `network` and WiFi support)
- **MQTT:** `umqtt.simple` (MicroPython MQTT client, typically bundled or installable via `mip`/`upip`)
- **APIs used:** `machine.Pin`, `machine.UART`, `network.WLAN`, `time`, `umqtt.simple.MQTTClient`

No `requirements.txt` is used; dependencies are MicroPython built-in or firmware packages.

---

## Project Structure

```
MQTT-lab/
├── README.md           # This file
├── .gitignore          # Excludes secrets.py
├── secrets.py          # Not in repo; create from template below
├── publisher.py        # Publisher firmware (ESP32-C6)
└── subscribe.py        # Subscriber firmware (ESP32-C6)
```

---

## Configuration

All sensitive and environment-specific settings live in **`secrets.py`**, which is **gitignored**. Create it in the project root and ensure it is present on the device when you deploy.

### Required variables in `secrets.py`

| Variable          | Type   | Description |
|-------------------|--------|-------------|
| `WIFI_SSID`       | str    | WiFi network name |
| `WIFI_PASSWORD`   | str    | WiFi password |
| `MQTT_BROKER`     | str    | Broker hostname or IP (e.g. `"192.168.1.100"` or `"broker.hivemq.com"`) |
| `MQTT_CLIENT_ID`  | str    | Unique MQTT client ID (e.g. `"esp32-pub-1"` / `"esp32-sub-1"`) |
| `MQTT_TOPIC_SUB`  | bytes  | Topic to subscribe to (e.g. `b"lab/commands"`) |
| `MQTT_TOPIC_PUB`  | bytes  | Topic this device publishes to (e.g. `b"lab/status"`) |

**Publisher only:**

| Variable          | Type   | Description |
|-------------------|--------|-------------|
| `MQTT_TOPIC_TARGET` | bytes | Extra topic the publisher sends "Check Check Check" to (e.g. `b"lab/target"`) |

### Example `secrets.py`

```python
# Copy to secrets.py and fill in your values. Do not commit.

WIFI_SSID = "YourNetwork"
WIFI_PASSWORD = "YourPassword"

MQTT_BROKER = "192.168.1.100"   # or your broker hostname
MQTT_CLIENT_ID = "esp32-sub-1"  # unique per device

MQTT_TOPIC_SUB = b"lab/commands"
MQTT_TOPIC_PUB = b"lab/status"

# Publisher only:
# MQTT_TOPIC_TARGET = b"lab/target"
```

### MQTT parameters in code (non-secret)

- **Port:** 1883 (TCP)
- **Keepalive:** 60 s  
Defined in both scripts; change there if you need different values.

---

## Firmware Scripts

### Common flow (both scripts)

1. **Boot:** Initialize UART logger (GPIO 16/17, 115200).
2. **WiFi:** Connect to `WIFI_SSID` / `WIFI_PASSWORD` with 15 s timeout; on failure, log and idle in a loop.
3. **MQTT:** Connect to `MQTT_BROKER`, set message callback, subscribe to `MQTT_TOPIC_SUB`. On failure, log and idle.
4. **Main loop (1 s period):**
   - `client.check_msg()` to dispatch incoming messages to the callback.
   - **Publisher:** Every 5 iterations (every 5 s), publish `"Alive {counter}"` on `MQTT_TOPIC_PUB` and (publisher only) `"Check Check Check"` on `MQTT_TOPIC_TARGET`.
   - **Subscriber:** Every 5 s, publish `"Alive {counter}"` on `MQTT_TOPIC_PUB` only.
5. **Reconnection:** On `OSError` (e.g. broker disconnect), reconnect and re-subscribe to `MQTT_TOPIC_SUB`; on other exceptions, log and continue after a short delay.

### Differences

| Feature              | `subscribe.py`     | `publisher.py`        |
|----------------------|--------------------|------------------------|
| Heartbeat topic      | `MQTT_TOPIC_PUB`   | `MQTT_TOPIC_PUB`       |
| Extra publish topic  | —                  | `MQTT_TOPIC_TARGET`    |
| Incoming messages    | Logged via callback| Logged via callback    |

---

## UART Logging

Both scripts use a **`UARTLogger`** class that sends log lines over UART 1 (TX=16, RX=17, 115200).

- **Format:** `[<ticks_ms>] [LEVEL] <message>\r\n`
- **Levels:** `DEBUG`, `INFO`, `WARN`, `ERROR` (configurable at init; default `"DEBUG"`).
- **Usage:** All WiFi/MQTT events and errors are logged so you can debug without a display.

Example line:

```text
[12345] [INFO] RX [lab/commands]: Hello
```

---

## MQTT Behavior

- **Protocol:** MQTT over TCP (port 1883).
- **Client:** `umqtt.simple.MQTTClient`; single connection per device; blocking `check_msg()` in the main loop.
- **Subscribe:** One topic per device (`MQTT_TOPIC_SUB`). Incoming messages are decoded and logged in the callback.
- **Publish:**  
  - Heartbeat on `MQTT_TOPIC_PUB` every 5 s.  
  - Publisher only: extra message on `MQTT_TOPIC_TARGET` every 5 s.
- **Reconnection:** On `OSError`, the script reconnects and re-subscribes; no automatic retry limit (runs until power-off or upload of new script).

---

## Deployment

1. **Flash MicroPython** on the ESP32-C6 (e.g. esptool with an ESP32-C6 MicroPython image).
2. **Create `secrets.py`** with your WiFi and MQTT settings (see [Configuration](#configuration)).
3. **Copy** `secrets.py` and either `publisher.py` or `subscribe.py` to the device (e.g. Thonny “Save as” to the board, or ampy/mpremote).
4. **Run** `publisher.py` or `subscribe.py` from the device (Thonny “Run” or `mpremote run publisher.py`).
5. **Connect** a serial client at 115200 to view logs.

Ensure the MQTT broker is reachable from the ESP32’s network (firewall, correct `MQTT_BROKER`).

---

## Troubleshooting

| Symptom | Check |
|--------|--------|
| No UART output | Baud 115200; TX/RX not swapped; correct GPIO 16/17; serial port and drivers. |
| WiFi fails | `WIFI_SSID`/`WIFI_PASSWORD`; 2.4 GHz network; signal strength. |
| MQTT connect fails | Broker reachable (ping, port 1883 open); `MQTT_BROKER` and `MQTT_CLIENT_ID` correct; broker allows anonymous or your credentials. |
| No messages received | Subscribed topic matches what others publish; broker and network stable; no firewall blocking. |
| Device hangs or reboots | Watch UART for exceptions; reduce log level to `INFO` or `WARN` if memory is tight. |

---

## License and References

- **umqtt:** Typically part of MicroPython ecosystem or `micropython-lib`.
- **ESP32-C6:** [Espressif ESP32-C6](https://www.espressif.com/en/products/socs/esp32-c6); Waveshare board docs for pinout and power.
