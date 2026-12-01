# room-forecast-cloud (Lesson 5, step 5)

The Lesson 4 App (`room-forecast`) plus the Arduino Cloud Brick.

1. In App Lab, create a new App `room-forecast-cloud` and add the **Arduino Cloud** Brick,
   as in the `arduino-cloud` demo. Put your Device ID and Secret Key in `app.yaml`, as in the demo.
2. Paste `sketch/sketch.ino` (unchanged from Lesson 4) and `python/main.py`;
   add `python/model_data.py` and `python/replay_data.py` next to `main.py`.
3. In the Thing (Arduino Cloud) create 4 variables:
   - `room_forecast` float, Read Only  → Value or Chart widget
   - `room_state` String, Read Only    → Value widget
   - `room_alarm` String, Read Only    → Value widget
   - `crowded_threshold` int, Read/Write → Slider widget (10–40)
4. Run. The board does everything locally (replay, decision tree, rules, LEDs) and sends only the results.
   Move the slider: the "crowded" threshold changes on the board without a new upload.
