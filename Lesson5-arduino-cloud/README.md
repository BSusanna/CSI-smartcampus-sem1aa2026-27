# Arduino UNO Q – Cloud Dashboard with LED Matrix

Code for **lesson 5** of the **Creativity, Science and Innovation** course, Project 4 track 1 *Smarter Campus*
(**December 2nd, 2026**) on **Cloud Integration & System Deployment**.

Two **Arduino App Lab** projects for the **Arduino UNO Q**:

| Folder | What it does |
| --- | --- |
| `arduino-cloud/` | Hands-on demo: control the LED matrix and RGB LEDs 3 & 4 from an Arduino Cloud dashboard |
| `room-forecast-cloud/` | Step 5: the Lesson 4 room forecast sends its results (forecast, state, alarm) to the cloud |

---

## Hardware

| Component | Pins | Controller |
| --- | --- | --- |
| LED Matrix 8 × 13 | — | MCU (STM32U585) |
| RGB LED 3 | PH10 / PH11 / PH12 | MCU (STM32U585) |
| RGB LED 4 | PH13 / PH14 / PH15 | MCU (STM32U585) |
| Bridge | RPC MPU ↔ MCU | both |
| Wi-Fi | 802.11ac (WCBN3536A) | MPU (QRB2210) |

> RGB LEDs 3 and 4 are **active-low** (0 / LOW = on, 255 / HIGH = off): the sketch writes `255 − value`.
> RGB LED 1 and RGB LED 2 are reserved by the system (user / wlan / bt / panic) and are not used.

---

## Project structure (`arduino-cloud/`)

```
arduino-cloud/
├── app.yaml            ← App Lab config: credentials and bricks (keep yours, never share the secrets)
├── sketch/
│   ├── sketch.ino      ← MCU: LED matrix scroll, RGB LEDs 3 & 4, Bridge RPC
│   └── sketch.yaml     ← build profile (arduino:zephyr)
└── python/
    └── main.py         ← MPU: Arduino Cloud (MQTT), Bridge calls
```

Same rules as Lesson 4:

- in the sketch print with `Monitor.println()`, **not** `Serial`: only `Monitor` reaches the App Lab console;
- functions that touch the hardware are offered with `Bridge.provide_safe(...)`, read-only ones with `Bridge.provide(...)`;
- `loop()` never uses `delay()`: the text scrolls with `millis()`, so the Bridge is always served.

---

## Step 1 – Arduino Cloud setup

### 1.1 Add the device

1. Go to [cloud.arduino.cc](https://cloud.arduino.cc) → **Devices** → **Add device**
2. Select **Arduino UNO Q** → follow the wizard
3. Copy the **Device ID** and **Secret Key** into `app.yaml` under `secrets`
   (the Secret Key is shown only once: save it)

### 1.2 Create a Thing

Create a new Thing linked to the device and add these **4 variables** (names must match `main.py` exactly):

| Variable name | Type | Permission |
| --- | --- | --- |
| `cloud_message` | String | Read / Write |
| `cloud_color` | Color | Read / Write |
| `cloud_mode` | String | Read / Write |
| `board_events` | int | Read only |

### 1.3 Create the Dashboard

| Widget type | Linked variable | Configuration |
| --- | --- | --- |
| **Messenger** (Chat) | `cloud_message` | Send messages → text scrolls on the matrix |
| **Color Picker** | `cloud_color` | Pick any color → both RGB LEDs update via PWM |
| **Dropdown** | `cloud_mode` | Two options: value `message`, value `off` |
| **Value** | `board_events` | Label: "Commands sent" |

---

## Step 2 – Load and run in App Lab

1. The board needs **internet**: in App Lab → Network settings, connect it to a Wi-Fi with a normal
   WPA2 password (a phone hotspot works; eduroam needs an enterprise login).
2. Open **Arduino App Lab**, select the board (USB).
3. **File → Open** (or **Import** the ZIP) → select the `arduino-cloud/` folder.
4. Press **Run** — App Lab compiles and uploads `sketch.ino` to the STM32U585, then starts `main.py` on Linux.
5. Check the console for:
   ```
   [MCU] Bridge ready
   [MCU] Bridge providers registered
   Dashboard ready. Open cloud.arduino.cc to control the board.
   ```
   If you see `MCU not ready yet`, wait: Python started before the sketch and retries by itself.

---

## Step 3 – Use the Dashboard

| Action | What happens on the board |
|---|---|
| Type a message in the **Messenger** and send | Text scrolls on the LED matrix |
| Set **Dropdown** to `message` | Last received message restarts scrolling |
| Set **Dropdown** to `off` | Matrix clears |
| Pick a color in **Color Picker** | RGB LED 3 and RGB LED 4 light up with that color |
| **Value** widget | Shows total commands received since last boot (updated every 10 s) |

## Four experiments (to see the concepts)

| Experiment | What you do | What you see | Concept |
|---|---|---|---|
| 1. Follow a message | Type CIAO in the Messenger | Console: `Cloud → message`, then `MCU set_message` | Two networks: MQTT, then Bridge |
| 2. Measure the delay | Change the colour, count until the LED reacts | A visible delay (the Lesson 4 Bridge was instant) | The cost of the cloud |
| 3. Cut the network | Turn off the hotspot | Dashboard offline, but the text keeps scrolling | The edge keeps working offline |
| 4. Change a permission | Set `cloud_message` to Read Only | The dashboard can no longer send | Direction of the data |

---

## Step 5 – `room-forecast-cloud/`

The Lesson 4 App (replay of the simulated room, decision tree, anomaly rules, LED matrix) plus the
Arduino Cloud Brick. The board keeps doing everything locally and sends **only the results**, only when they change.
See `room-forecast-cloud/README.md` for the 4 cloud variables (`room_forecast`, `room_state`, `room_alarm`,
`crowded_threshold`) and the dashboard. Copy your `app.yaml` from `arduino-cloud/` (same Brick, same credentials,
or a second device).

---

## Bridge API (`arduino-cloud`)

| Function | Arguments | Returns | Effect |
| --- | --- | --- | --- |
| `set_message` | `string` | `true` | Scroll text on the LED matrix |
| `clear_matrix` | — | `true` | Blank the LED matrix |
| `set_led3_color` | `r, g, b` (0–255) | `true` | Set RGB LED 3 and LED 4 via PWM |
| `get_status` | — | JSON | Returns `{"events": N}` |

---

## Troubleshooting

**Matrix shows nothing after boot**
- Wait ~30 s for the full Linux boot before the Bridge is ready
- `Bridge.begin()` must run before `Bridge.provide...(...)` in `sketch.ino`

**No `[MCU]` messages in the console**
- The sketch must use `Monitor.println()`, not `Serial`

**Arduino Cloud stays offline**
- Double-check Device ID and Secret Key in `app.yaml`
- Check the board's Wi-Fi in App Lab → Network settings (phone hotspot, not eduroam)

**`arduino.app_bricks.arduino_cloud` not found**
- In App Lab go to **Bricks → Add Brick → Arduino Cloud** and add it to the project

**Color picker has no effect**
- `cloud_color` must be type **Color** (not String) in the Thing, linked to a **Color Picker** widget

**RGB LED colors look inverted**
- LEDs 3 and 4 are active-low: `setAllLedsPwm()` must write `255 − value` on both

**A widget does not update**
- The variable name in the Thing must match `main.py` exactly; check the permission

---

## Useful links

| Resource | URL |
|---|---|
| UNO Q User Manual | https://docs.arduino.cc/tutorials/uno-q/user-manual/ |
| UNO Q Hardware page | https://docs.arduino.cc/hardware/uno-q |
| App Lab documentation | https://docs.arduino.cc/software/app-lab/ |
| Arduino Cloud | https://cloud.arduino.cc |
| Bridge RPC documentation | https://docs.arduino.cc/software/app-lab/bridge/get-started-with-bridge/ |
