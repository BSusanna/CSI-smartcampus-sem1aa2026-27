# Step 3 - Bridge: count from 0 to 40 people and show the number on the MCU's LED matrix
import time
from arduino.app_utils import App, Bridge

n = 0

def loop():
    global n
    Bridge.call("show_number", n)      # runs show_number(n) in the sketch, on the MCU
    print("Python -> MCU:", n)
    n = (n + 1) % 41
    time.sleep(1)

App.run(user_loop=loop)
