# Smarter Campus - Lesson 5, step 5: the room of Lesson 4 on Arduino Cloud
# Linux side (MPU). Same App as Lesson 4 (replay, decision tree, anomaly rules, Bridge to the MCU),
# plus the Arduino Cloud Brick:
#   - the board sends to the cloud only the RESULTS: forecast, state, alarm (never the raw sensor data)
#   - the dashboard can change the "crowded" threshold, and the board uses it immediately
# Edge for the decisions, cloud for remote monitoring and control.
#
# Cloud variables to create in the Thing (4 variables: fits the Free plan):
#   room_forecast      float   Read Only    Value / Chart widget
#   room_state         String  Read Only    Value widget
#   room_alarm         String  Read Only    Value widget
#   crowded_threshold  int     Read/Write   Slider widget (10-40)

import time
from datetime import datetime, timedelta
from collections import deque

from arduino.app_bricks.arduino_cloud import ArduinoCloud
from arduino.app_utils import App, Bridge

from model_data import FEATURES, FEATURE, THRESHOLD, LEFT, RIGHT, VALUE
from replay_data import ROWS

SECONDS_PER_ROW = 2            # slower than in Lesson 4: the dashboard needs time to show every update
START_AT = "2026-12-09 07:00"  # change it to jump to another moment (data: 9-11 December, 07:00 -> 12:55)

# The timetable is known in advance: no lessons at weekends and on 8 December
TIMETABLE = {0: [(9.5, 11), (14, 16)], 1: [(11.5, 13)], 2: [(9.5, 11), (16, 18)], 3: [(14, 16)], 4: [(9.5, 11.5)]}
HOLIDAYS = {"2026-12-08"}
FREE_BELOW, CROWDED_FROM = 3, 25   # same three states as lesson 2


def lesson_at(t):
    if t.strftime("%Y-%m-%d") in HOLIDAYS:
        return 0
    h = t.hour + t.minute / 60
    return int(any(s <= h < e for s, e in TIMETABLE.get(t.weekday(), [])))


def room_open(t):
    return t.weekday() < 5 and t.strftime("%Y-%m-%d") not in HOLIDAYS and 7 <= t.hour < 21


def predict(x):
    """Walk the decision tree: at each node, go left if feature <= threshold."""
    node = 0
    while LEFT[node] != -1:
        node = LEFT[node] if x[FEATURE[node]] <= THRESHOLD[node] else RIGHT[node]
    return VALUE[node]


# --- state kept between two rows ---------------------------------------------
rows = [r for r in ROWS if r[0] >= START_AT]
i = 0
history = deque(maxlen=13)            # last hour of clean rows (13 rows = 0, 5, ..., 60 min ago)
last_co2 = deque(maxlen=12)           # raw CO2 values, for the stuck-sensor rule
forecasts = {}                        # time it refers to -> forecast, to compare with reality later
errors = []

# --- Arduino Cloud ------------------------------------------------------------
cloud = ArduinoCloud()
last_sent = {}


def push(name, value):
    """Send a value to the cloud only when it changes (same pattern as the demo: re-register to push)."""
    if last_sent.get(name) != value:
        cloud.register(name, value=value)
        last_sent[name] = value


def on_threshold(client, value):
    """Called when the slider on the dashboard moves: the board changes behaviour without a new upload."""
    global CROWDED_FROM
    try:
        CROWDED_FROM = max(FREE_BELOW + 1, int(value))
        print(f"Cloud -> crowded threshold = {CROWDED_FROM}")
    except (TypeError, ValueError):
        pass


cloud.register("crowded_threshold", value=CROWDED_FROM, on_write=on_threshold)


def check_anomalies(t, co2, wifi):
    found = []
    if co2 is not None and not (300 <= co2 <= 5000):
        found.append("POINT: CO2 out of physical range")
    if len(last_co2) == 12 and len(set(last_co2)) == 1:
        found.append("COLLECTIVE: CO2 sensor stuck for 1 hour")
    if wifi is not None and wifi > 8 and not room_open(t):
        found.append("CONTEXTUAL: activity while the room is closed")
    return found


def loop():
    global i
    if i >= len(rows):
        if errors:
            print(f"Replay finished. Mean absolute error on board: {sum(errors) / len(errors):.2f} people")
        Bridge.call("show_number", 0)
        time.sleep(5)
        return

    ts, co2, pir, noise, wifi, people = rows[i]
    t = datetime.strptime(ts, "%Y-%m-%d %H:%M")
    i += 1

    # 1. anomaly rules on the raw values
    last_co2.append(co2)
    anomalies = check_anomalies(t, co2, wifi)

    # 2. clean the row before using it: a missing or impossible value is replaced by the previous one
    prev = history[-1] if history else {"co2": 420, "wifi": 0, "pir": 0}
    clean = {
        "co2": co2 if (co2 is not None and 300 <= co2 <= 5000) else prev["co2"],
        "wifi": wifi if wifi is not None else prev["wifi"],
        "pir": pir if pir is not None else prev["pir"],
    }
    history.append(clean)

    # 3. compare an old forecast with what is happening now
    if t in forecasts and room_open(t):
        errors.append(abs(forecasts.pop(t) - people))

    # 4. features, exactly as in training, and the forecast
    if len(history) < 7:
        return
    h = list(history)
    x = [0.0] * len(FEATURES)
    x[FEATURES.index("wifi_lag0")] = h[-1]["wifi"]
    x[FEATURES.index("wifi_lag1")] = h[-2]["wifi"]
    x[FEATURES.index("wifi_lag3")] = h[-4]["wifi"]
    x[FEATURES.index("wifi_lag6")] = h[-7]["wifi"]
    x[FEATURES.index("co2")] = h[-1]["co2"]
    x[FEATURES.index("co2_slope")] = (h[-1]["co2"] - h[-7]["co2"]) / 30
    x[FEATURES.index("pir")] = h[-1]["pir"]
    x[FEATURES.index("hour")] = t.hour + t.minute / 60
    x[FEATURES.index("weekday")] = t.weekday()
    x[FEATURES.index("lesson_next")] = lesson_at(t + timedelta(minutes=30))

    start = time.perf_counter()
    forecast = max(0.0, predict(x))
    ms = (time.perf_counter() - start) * 1000
    forecasts[t + timedelta(minutes=30)] = forecast

    # 5. send the result to the MCU
    n = round(forecast)
    state = 0 if n < FREE_BELOW else (2 if n >= CROWDED_FROM else 1)
    try:
        Bridge.call("show_number", n)
        Bridge.call("set_state", state)
        Bridge.call("set_alarm", bool(anomalies))
    except Exception as e:
        print("MCU not ready yet:", e)    # at start-up Python can be faster than the MCU
        time.sleep(1)

    # 6. send the results (not the raw data) to Arduino Cloud
    push("room_forecast", round(forecast, 1))
    push("room_state", ["free", "occupied", "crowded"][state])
    push("room_alarm", anomalies[0] if anomalies else "none")

    print(f"{t:%a %d/%m %H:%M} | CO2 {co2} ppm, Wi-Fi {wifi} | now {people:2d} people "
          f"| in 30 min: {forecast:4.1f} ({['free', 'occupied', 'crowded'][state]}) | {ms:.3f} ms"
          + ("".join(f"\n   !! {a}" for a in anomalies)))

    time.sleep(SECONDS_PER_ROW)


print(f"Replaying {len(rows)} rows from {START_AT}, one every {SECONDS_PER_ROW} s")
App.run(user_loop=loop)
