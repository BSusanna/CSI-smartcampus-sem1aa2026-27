# Lesson 4 – Hands-on challenges (Arduino UNO Q)

Start from the `room-forecast` App (step 4). Each group does **at least one ★★ and one ★★★** challenge.
At the end, every group shows its result in one minute: a number, a console output or the board itself.

---

## ★★ Challenge 1 – Beat the baseline, on the board

In lesson 3 we said: *always beat a baseline*. Now measure it on the board.

**Do:** in `main.py`, compute for every row the **persistence** forecast (in 30 minutes the room will be as it is now: `people`) next to the model forecast. Thirty minutes later, compare both with reality.

**Print at the end:** the mean absolute error of the model and of persistence, **day by day**, and the percentage of forecasts where the model is closer than persistence.

**Hints:** store `(model, persistence)` in `forecasts`; count only opening hours (`room_open`).

**Questions:** on which day does the model lose? Look at the console around Friday 9:30: what happened? Why can the model be better on average and still win only about half of the forecasts?

---

## ★★ Challenge 2 – A stable display

With the forecast close to a threshold, the RGB LED changes colour every few rows. Nobody trusts a display that flickers.

**Do, on Linux:** add **hysteresis** to the three states: to enter *crowded* the forecast must reach 25, to leave it must go below 22 (same idea for *free*). Count the state changes with and without hysteresis.

**Do, on the MCU:** during an alarm, the matrix alternates the number and a **"!"** every 400 ms, **without `delay()`** (use `millis()` in `loop()`): `loop()` must stay free to serve the Bridge.

**Done when:** fewer colour changes, and the "!" blinks while the forecast keeps updating.

---

## ★★★ Challenge 3 – An anomaly threshold learned on the board

The rule "activity while the room is closed" was written by hand. Replace it with what we saw in lesson 3: **forecast residuals**.

**Do:** residual = people now − forecast made 30 minutes ago. During a warm-up (the first 12 hours) learn the mean and standard deviation of the residual **online**, one value at a time, without storing the values (Welford's algorithm). After the warm-up, raise an alarm when the residual is more than K standard deviations from the mean, and keep learning only from normal values.

**Print at the end:** the threshold and the list of alarms.

**Questions:** does it find the 3 a.m. activity? What else does it flag, and are those real anomalies or false alarms? Try K = 3 and K = 5.

---

## ★★★ Challenge 4 – The model on the microcontroller

Today the tree runs on Linux. Could it run on the STM32?

**Do, on the laptop:** write a script that reads `model_data.py` and **prints the tree as C++ `if/else`**: a function `float predict_tree_x(const float *x)`. (Hint: a recursive function on the node index; a leaf is `LEFT[n] == -1`.)

**Do, on the MCU:** paste the function into the sketch, keep a `float features[10]` array, provide `set_feature(i, v)` and `predict_tree()` through the Bridge, and measure the time of the tree with `micros()`.

**Do, on Linux:** send the 10 features, ask the MCU for the forecast and check that it is **identical** to the Python one.

**Print at the end:** the largest difference MCU vs Python, the microseconds of the tree on the MCU, the milliseconds of the 11 Bridge calls.

**Question:** what costs more, computing the tree or talking through the Bridge? What would you change?

---

## Open – Challenge 5 – Your data

Bring the data of your project into the App.

**Do:** with `c5_your_data/laptop/csv_to_replay.py`, turn your CSV (public or synthetic dataset) into a `replay_data.py`. Adapt `main.py`: read your columns, start with a **rule or a baseline**, show the result on the matrix or the LEDs.

**Done when:** your data are replayed on the board and something meaningful appears on the matrix. This is your starting point for the Project Clinic on 2/12.
