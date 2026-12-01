"""
================================================================
 Arduino UNO Q – Cloud Dashboard with LED Matrix
 FILE: python/main.py   (MPU side – Debian Linux / QRB2210)
================================================================

 ARCHITECTURE OVERVIEW
 ─────────────────────
 ┌──────────────────────────────────────────────────────────┐
 │  Arduino Cloud Dashboard                                 │
 │  (cloud.arduino.cc)                                      │
 └────────────────┬─────────────────────────────────────────┘
                  │  Wi-Fi (MQTT)
 ┌────────────────▼─────────────────────────────────────────┐
 │  MPU – Qualcomm QRB2210 running Debian Linux             │
 │  This file: main.py                                      │
 │  • Reads Cloud variables via Cloud Brick                 │
 │  • Sends commands to MCU via Bridge RPC                  │
 └────────────────┬─────────────────────────────────────────┘
                  │  Bridge RPC
 ┌────────────────▼─────────────────────────────────────────┐
 │  MCU – STM32U585 running sketch.ino                      │
 │  • Controls 8×13 monochrome blue LED matrix              │
 │  • Controls RGB LED 3 & 4 via PWM (PH10-PH15)           │
 └──────────────────────────────────────────────────────────┘

 CLOUD VARIABLES (create these in your Arduino Cloud Thing)
 ───────────────────────────────────────────────────────────
 Name             Type    Permission   Widget suggestion
 cloud_message    String  Read/Write   Messenger / Text Input
 cloud_color      Color   Read/Write   Color Picker
 cloud_mode       String  Read/Write   Dropdown (message/off)
 board_events     int     Read only    Value (label: "Commands")

 HOW TO SET UP ARDUINO CLOUD
 ───────────────────────────
 1. Go to cloud.arduino.cc → Devices → Add Device → UNO Q
 2. Copy the Device ID and Secret Key into app.yaml
 3. Create a Thing with the 4 variables listed above
 4. Create a Dashboard and add widgets linked to the variables

================================================================
"""

import colorsys
import json
import logging
import time

from arduino.app_bricks.arduino_cloud import ArduinoCloud
from arduino.app_utils import App, Bridge

# ── Logging configuration ─────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] %(levelname)s: %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("UNO_Q_Dashboard")

# ── Local state cache ─────────────────────────────────────────────
last_message     = ""
last_mode        = "message"
_last_status_time = 0.0
_sent_welcome     = False

# HSB color state — Arduino Cloud Color widget sends hue/sat/bri separately
_color_h = 0.0    # 0–360
_color_s = 100.0  # 0–100
_color_b = 0.0    # 0–100

# ── Bridge → MCU command helpers ──────────────────────────────────

def send_message_to_matrix(text: str) -> None:
    result = Bridge.call("set_message", text)
    log.info(f"MCU set_message('{text}') → {result}")

def clear_matrix() -> None:
    Bridge.call("clear_matrix")
    log.info("MCU clear_matrix() called")

def set_mcu_leds_rgb(r: int, g: int, b: int) -> None:
    Bridge.call("set_led3_color", int(r), int(g), int(b))
    log.info(f"MCU set_led3_color({r}, {g}, {b}) called")

# ── Color helpers ─────────────────────────────────────────────────

def _apply_hsb_to_leds() -> None:
    """Convert current HSB state to RGB and drive LED3 + LED4."""
    r_f, g_f, b_f = colorsys.hsv_to_rgb(
        _color_h / 360.0,
        _color_s / 100.0,
        _color_b / 100.0,
    )
    set_mcu_leds_rgb(int(r_f * 255), int(g_f * 255), int(b_f * 255))

def _safe_float(value, fallback: float) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return fallback

# ── Arduino Cloud callbacks ───────────────────────────────────────

def on_cloud_message(client: object, value: str) -> None:
    global last_message
    if value:
        filtered = _sanitize_message(value)
        if filtered and filtered != last_message:
            last_message = filtered
            log.info(f"Cloud → message: '{filtered}'")
            send_message_to_matrix(filtered)

def on_cloud_color_hue(client: object, value) -> None:
    global _color_h
    _color_h = _safe_float(value, _color_h)
    log.info(f"Cloud → hue={_color_h:.1f}")
    _apply_hsb_to_leds()

def on_cloud_color_sat(client: object, value) -> None:
    global _color_s
    _color_s = _safe_float(value, _color_s)
    log.info(f"Cloud → sat={_color_s:.1f}")
    _apply_hsb_to_leds()

def on_cloud_color_bri(client: object, value) -> None:
    global _color_b
    _color_b = _safe_float(value, _color_b)
    log.info(f"Cloud → bri={_color_b:.1f}")
    _apply_hsb_to_leds()

def on_cloud_mode(client: object, value: str) -> None:
    global last_mode
    mode = value.lower().strip()
    if mode != last_mode:
        last_mode = mode
        log.info(f"Cloud → mode: '{mode}'")
        if mode == "message":
            send_message_to_matrix(last_message or "HELLO!")
        elif mode == "off":
            clear_matrix()
        else:
            log.warning(f"Unknown mode: '{mode}'")

# ── Helpers ───────────────────────────────────────────────────────

def _sanitize_message(value: str) -> str:
    allowed = set(" ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.-!:")
    cleaned = "".join(ch if ch in allowed else " " for ch in value.upper())
    return " ".join(cleaned.split())

# ── Status polling ────────────────────────────────────────────────

def push_status_to_cloud(cloud: ArduinoCloud) -> None:
    try:
        raw  = Bridge.call("get_status")
        data = raw if isinstance(raw, dict) else json.loads(raw)

        events = int(data.get("events", 0))

        # ArduinoCloud has no .update() — re-register with new value to push
        cloud.register("board_events", value=events)

        log.info(f"Status pushed → events={events}")
    except (json.JSONDecodeError, KeyError, TypeError, ValueError) as e:
        log.warning(f"Could not parse MCU status: {e}")
    except Exception as e:
        log.warning(f"Bridge call failed: {e}")

# ── Main entry point ──────────────────────────────────────────────

cloud = ArduinoCloud()

def main() -> None:
    log.info("=== UNO Q Cloud Dashboard starting ===")

    cloud.register("cloud_message",    value="",       on_write=on_cloud_message)
    cloud.register("cloud_color:hue",  value=0.0,      on_write=on_cloud_color_hue)
    cloud.register("cloud_color:sat",  value=100.0,    on_write=on_cloud_color_sat)
    cloud.register("cloud_color:bri",  value=100.0,    on_write=on_cloud_color_bri)
    cloud.register("cloud_mode",       value="message", on_write=on_cloud_mode)
    cloud.register("board_events", value=0)

    log.info("Dashboard ready. Open cloud.arduino.cc to control the board.")

def loop() -> None:
    global _last_status_time, _sent_welcome

    if not _sent_welcome:
        time.sleep(2)
        try:
            send_message_to_matrix("UNO Q ONLINE!")
            _sent_welcome = True
        except Exception as e:
            # at start-up Python can be faster than the MCU: retry at the next loop
            log.warning(f"MCU not ready yet: {e}")
            return

    now = time.monotonic()
    if now - _last_status_time >= 10:
        push_status_to_cloud(cloud)
        _last_status_time = now

    time.sleep(0.1)


if __name__ == "__main__":
    main()
    App.run(user_loop=loop)
