# main_no_tray.py
from main import HandWaveControl
import time, logging

logging.basicConfig(level=logging.INFO)
app = HandWaveControl(config_path='config.yaml', debug=True)
# Start worker loop directly in main thread (no tray).
app.is_running = True
try:
    app._main_loop()   # blocking — camera + waitKey happen here
finally:
    app.stop()
    print("Exited main loop")
