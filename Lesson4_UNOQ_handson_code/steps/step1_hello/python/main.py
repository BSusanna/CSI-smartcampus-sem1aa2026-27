# Step 1 - Hello Linux: the Python side runs on the Qualcomm MPU (Debian)
import platform
from arduino.app_utils import App

print("Hello from Linux!", platform.machine(), "Python", platform.python_version())
App.run()
