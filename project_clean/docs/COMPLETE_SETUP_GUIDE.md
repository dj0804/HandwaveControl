# Complete Setup & Run Guide - HandWave Control

**Complete step-by-step instructions to run HandWave Control from start to finish**

---

## Prerequisites Checklist

Before starting, ensure you have:
- ✅ **Python 3.10 or higher** installed
- ✅ **Windows 10/11** (application is Windows-specific)
- ✅ **Built-in webcam** or USB camera connected
- ✅ **Administrator privileges** (for system control features)
- ✅ **Camera permissions** enabled for Python in Windows settings

---

## Step 1: Initial Setup & Installation

### 1.1 Navigate to Project Directory

```bash
cd "D:\DEV\Projects\Hand gesture controller"
```

### 1.2 Verify Python Version

```bash
python --version
```

**Expected output:** `Python 3.10.x` or higher

If Python is not installed or version is too old:
- Download from [python.org](https://www.python.org/downloads/)
- Install Python 3.10+ with "Add to PATH" option checked

### 1.3 Run Setup Script (Recommended)

```bash
python setup.py
```

**What this does:**
- ✅ Checks Python version
- ✅ Creates necessary directories (`logs/`, `models/`, etc.)
- ✅ Installs all required packages from `requirements.txt`
- ✅ Tests if all modules can be imported
- ✅ Tests camera accessibility

**Expected output:**
```
HandWave Control - Setup
==============================

✓ Python version OK
✓ Created directory: logs
✓ Created directory: models
...
✓ cv2
✓ mediapipe
✓ numpy
...
✓ Camera is accessible

Setup completed!
```

**If setup fails:**
- Check internet connection (for pip installs)
- Run as Administrator if permission errors occur
- Manually install: `pip install -r requirements.txt`

### 1.4 Manual Installation (Alternative)

If setup script doesn't work, install manually:

```bash
# Install dependencies
pip install -r requirements.txt

# Verify installation
python test_basic.py
```

**Required packages:**
- `mediapipe` - Hand detection
- `opencv-python` - Camera and image processing
- `pyautogui` - System control
- `pystray` - System tray
- `numpy`, `pyyaml`, `pillow`, `scikit-learn`, `joblib`

---

## Step 2: Basic Testing

### 2.1 Test Basic Functionality

```bash
python test_basic.py
```

**Expected output:**
```
HandWave Control - Basic Test
==============================

✓ All required files exist
✓ os
✓ sys
✓ time
...
✓ Config file loaded successfully
✅ Basic tests passed!
```

### 2.2 Test Camera Access

```bash
python cameratest.py
```

**What to expect:**
- Camera window opens
- You should see your camera feed
- Press 'q' to quit

**If camera doesn't work:**
1. Check Windows Camera Privacy Settings:
   - Settings → Privacy → Camera
   - Enable "Allow apps to access your camera"
   - Enable "Allow desktop apps to access your camera"
2. Close other applications using the camera (Zoom, Teams, etc.)
3. Try different camera device ID in `config.yaml` (change `device_id: 0` to `1` or `2`)

---

## Step 3: Configuration (Optional but Recommended)

### 3.1 Review Configuration File

Open `config.yaml` and review settings:

```yaml
camera:
  device_id: 0        # Change if camera not detected
  width: 640
  height: 480
  fps: 30

gestures:
  horizontal_velocity_threshold: 0.225  # Normalized (0-1)
  vertical_velocity_threshold: 0.187
  fist_threshold: 0.125
  # ... other thresholds

ml:
  use_ml: false  # Set to true after training model
```

**Key settings to check:**
- `camera.device_id`: Change if wrong camera is used
- `ui.auto_confirm`: Set to `true` to skip confirmation dialogs
- `ml.use_ml`: Keep `false` unless you've trained a model

### 3.2 Calibration (HIGHLY RECOMMENDED)

**Why calibrate?**
- Optimizes thresholds for your specific camera
- Adjusts for your distance from camera
- Improves gesture detection accuracy

**Run calibration:**

```bash
python run_calibration.py
```

**Or use the tool directly:**

```bash
python tools/calibrate.py --duration 15
```

**Calibration process:**
1. Position yourself **2-3 feet** from camera
2. Ensure **good lighting** (face camera, avoid backlighting)
3. Follow on-screen prompts:
   - Perform various hand movements
   - Make swiping motions (left, right, up, down)
   - Make fist gestures
   - Wave your hand
4. Calibration runs for 15 seconds (or specified duration)
5. Results are automatically saved to `config.yaml`

**Expected output:**
```
HandWave Control - Calibration Tool
========================================

Enter calibration duration in seconds (default: 15): 15

Starting calibration for 15 seconds...
Press 'q' to quit early if needed.

[Camera window opens - perform gestures]

Calibration Results:
====================
Recommended thresholds:
  horizontal_velocity_threshold: 0.225
  vertical_velocity_threshold: 0.187
  fist_threshold: 0.125
  ...

Samples collected:
  velocity_samples: 150
  finger_distance_samples: 120
  ...

Calibration completed! Your config.yaml has been updated.
```

**After calibration:**
- `config.yaml` is automatically updated with optimized thresholds
- You're ready to run the main application

---

## Step 4: Run the Main Application

### 4.1 Start the Application

**Option A: Using Python directly**

```bash
python main.py
```

**Option B: Using batch file (Windows)**

```bash
start_handwave.bat
```

**Option C: With debug mode (for troubleshooting)**

```bash
python main.py --debug
```

### 4.2 First Run Experience

**What happens:**
1. ✅ Application initializes
2. ✅ System tray icon appears (blue circle icon)
3. ✅ Camera window opens (if overlay enabled)
4. ✅ Logs written to `logs/handwave.log`

**Expected log output:**
```
2025-12-02 XX:XX:XX - handwave_control - INFO - HandWave Control initialized
2025-12-02 XX:XX:XX - handwave_control - INFO - Starting HandWave Control...
2025-12-02 XX:XX:XX - handwave_control - INFO - Starting system tray (main thread)
2025-12-02 XX:XX:XX - handwave_control - INFO - Camera initialized: 640x480@30fps
2025-12-02 XX:XX:XX - handwave_control - INFO - Overlay started
2025-12-02 XX:XX:XX - handwave_control - INFO - Detection worker started
```

### 4.3 Enable Detection

**Method 1: System Tray Menu (Recommended)**
1. **Right-click** the system tray icon (blue circle)
2. Click **"Start/Stop Detection"**
3. Detection status changes (green = ON, red = OFF)

**Method 2: Wave Gesture**
- Wave your hand in front of camera
- Detection toggles ON/OFF automatically

**Method 3: Keyboard Shortcut (if enabled)**
- Press `Ctrl+Shift+G` to toggle

### 4.4 Test Gestures

Once detection is enabled (green status), try these gestures:

| Gesture | Action | How to Perform |
|---------|--------|-----------------|
| **1-finger swipe right** | Next browser tab | Extend index finger, swipe right |
| **1-finger swipe left** | Previous browser tab | Extend index finger, swipe left |
| **2-finger swipe right** | Next application | Extend index + middle, swipe right |
| **2-finger swipe left** | Previous application | Extend index + middle, swipe left |
| **1-finger swipe up** | Scroll up | Extend index finger, swipe up |
| **1-finger swipe down** | Scroll down | Extend index finger, swipe down |
| **Fist (hold 0.6s)** | Close application | Make fist, hold for ~0.6 seconds |
| **Wave hand** | Toggle detection | Wave hand left-right-left |

**Tips for best results:**
- Make **clear, deliberate** movements
- Keep hand **2-3 feet** from camera
- Ensure **good lighting**
- Wait for **cooldown** between gestures (0.8-1.5 seconds)

### 4.5 System Tray Controls

**Right-click system tray icon for:**
- **Start/Stop Detection** - Toggle gesture recognition
- **Calibrate** - Run calibration (opens calibration tool)
- **Settings** - Open configuration (currently logs action)
- **Quit** - Exit application

### 4.6 Stop the Application

**Method 1: System Tray**
- Right-click tray icon → **Quit**

**Method 2: Keyboard**
- Press `Q` in camera window (if visible)
- Or `Ctrl+C` in terminal

**Method 3: Close Window**
- Close camera overlay window (if visible)

---

## Step 5: Optional - ML Model Training

**Skip this step if you're happy with rule-based detection.**

### 5.1 Collect Training Data

```bash
python run_data_collection.py
```

**Or use the tool directly:**

```bash
python tools/collect_landmarks.py --duration 300 --output landmarks_data.csv
```

**Process:**
1. Follow on-screen prompts
2. Perform each gesture multiple times:
   - `none` - No gesture
   - `swipe_left`, `swipe_right`, `swipe_up`, `swipe_down`
   - `two_finger_swipe_left`, `two_finger_swipe_right`
   - `fist`, `wave`, `open_hand`
3. Data is saved to CSV file

**Recommended:** Collect 50-100 samples per gesture for good accuracy

### 5.2 Train the Model

```bash
python run_training.py
```

**Or use the tool directly:**

```bash
python tools/train_model.py --data landmarks_data.csv --output models/gesture_model.joblib
```

**Process:**
1. Loads collected landmark data
2. Trains scikit-learn model (Random Forest or SVM)
3. Saves model to `models/gesture_model.joblib`
4. Shows accuracy metrics

**Expected output:**
```
Training model...
Model accuracy: 0.95
Model saved to: models/gesture_model.joblib
```

### 5.3 Enable ML Mode

1. Open `config.yaml`
2. Change:
   ```yaml
   ml:
     use_ml: true  # Changed from false
     model_path: models/gesture_model.joblib
   ```
3. Restart application
4. ML detection will be used instead of rule-based

---

## Step 6: Troubleshooting

### 6.1 Camera Not Detected

**Symptoms:**
- Error: "Failed to open camera"
- Camera window doesn't open

**Solutions:**
1. Check Windows Camera Privacy Settings
2. Close other apps using camera
3. Change `device_id` in `config.yaml` (try 0, 1, 2)
4. Test camera in other apps (Camera app, Zoom, etc.)
5. Restart computer

### 6.2 Gestures Not Detected

**Symptoms:**
- Detection enabled but no gestures recognized
- False positives (gestures detected incorrectly)

**Solutions:**
1. **Run calibration** - Most common fix
2. **Check lighting** - Ensure hand is well-lit
3. **Adjust distance** - Stay 2-3 feet from camera
4. **Check thresholds** in `config.yaml`:
   - If too sensitive: Increase thresholds
   - If not sensitive enough: Decrease thresholds
5. **Check logs** - `logs/handwave.log` for errors

### 6.3 PyAutoGUI Not Working

**Symptoms:**
- Gestures detected but no actions executed
- Error: "PyAutoGUI not available"

**Solutions:**
1. **Run as Administrator** - Required for system control
2. **Check Windows security settings** - Allow Python to control system
3. **Temporarily disable antivirus** - May block system control
4. **Verify installation:** `pip install pyautogui`

### 6.4 System Tray Not Appearing

**Symptoms:**
- No tray icon visible
- Application runs but no icon

**Solutions:**
1. Check Windows notification area settings
2. Unhide icons in system tray
3. Verify `pystray` is installed: `pip install pystray`
4. Run as Administrator

### 6.5 Application Crashes on Startup

**Symptoms:**
- Application starts then immediately closes
- Error messages in terminal

**Solutions:**
1. **Check logs:** `logs/handwave.log`
2. **Run in debug mode:** `python main.py --debug`
3. **Verify all dependencies:** `python test_basic.py`
4. **Check Python version:** Must be 3.10+
5. **Reinstall dependencies:** `pip install -r requirements.txt --force-reinstall`

### 6.6 Performance Issues

**Symptoms:**
- Laggy gesture detection
- High CPU usage
- Slow response

**Solutions:**
1. **Reduce camera resolution** in `config.yaml`:
   ```yaml
   camera:
     width: 320  # Reduced from 640
     height: 240  # Reduced from 480
   ```
2. **Increase cooldowns** to reduce processing:
   ```yaml
   cooldowns:
     swipe: 1.2  # Increased from 0.8
     fist: 1.5   # Increased from 1.0
   ```
3. **Disable overlay** if not needed
4. **Close other applications** using CPU

---

## Quick Reference: Complete Workflow

### First Time Setup (One-Time)

```bash
# 1. Setup
python setup.py

# 2. Test
python test_basic.py
python cameratest.py

# 3. Calibrate (recommended)
python run_calibration.py

# 4. Run
python main.py
```

### Daily Usage

```bash
# Just run the application
python main.py

# Or use batch file
start_handwave.bat
```

### With ML Model (Advanced)

```bash
# 1. Collect data
python run_data_collection.py

# 2. Train model
python run_training.py

# 3. Enable ML in config.yaml
# (set use_ml: true)

# 4. Run
python main.py
```

---

## File Structure Reference

```
Hand gesture controller/
├── main.py                    # Main application (START HERE)
├── config.yaml                # Configuration file
├── requirements.txt           # Dependencies
├── setup.py                   # Setup script
├── start_handwave.bat         # Windows launcher
│
├── run_calibration.py         # Calibration runner
├── run_data_collection.py     # Data collection runner
├── run_training.py            # Training runner
│
├── detector/                  # Gesture detection
│   ├── gesture_detector.py   # Rule-based detection
│   └── ml_wrapper.py          # ML model wrapper
│
├── ui/                        # User interface
│   ├── overlay.py             # Camera overlay window
│   └── tray.py                # System tray
│
├── tools/                     # Utility tools
│   ├── calibrate.py           # Calibration tool
│   ├── collect_landmarks.py   # Data collection
│   └── train_model.py         # Model training
│
├── logs/                      # Log files
│   └── handwave.log           # Application logs
│
└── models/                    # ML models
    └── gesture_model.joblib   # (created after training)
```

---

## Success Checklist

After completing setup, you should be able to:

- ✅ Application starts without errors
- ✅ System tray icon appears
- ✅ Camera window opens (if overlay enabled)
- ✅ Detection can be toggled via tray menu
- ✅ Hand gestures are detected
- ✅ System actions execute (tabs switch, scrolling, etc.)
- ✅ Logs are written to `logs/handwave.log`

---

## Next Steps After Setup

1. **Practice gestures** - Get comfortable with each gesture type
2. **Fine-tune thresholds** - Adjust `config.yaml` if needed
3. **Train ML model** - For improved accuracy (optional)
4. **Customize actions** - Modify `ActionExecutor` class for custom actions
5. **Create shortcuts** - Pin to taskbar or create desktop shortcut

---

## Getting Help

If you encounter issues:

1. **Check logs:** `logs/handwave.log`
2. **Run in debug mode:** `python main.py --debug`
3. **Review this guide** - Most common issues are covered
4. **Check README.md** - Additional documentation
5. **Review DEBUGGING_REPORT.md** - Technical details

---

**You're all set! Enjoy hands-free control! 🎉**

