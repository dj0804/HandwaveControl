# HandWave Control

A Windows-ready gesture control system that uses your laptop's built-in webcam to detect hand gestures and execute system actions. Perfect for hands-free laptop control!

Made by - Dev Jain :) 

## Features

- **1-finger swipe right/left** → Switch browser tabs (Ctrl+Tab / Ctrl+Shift+Tab)
- **2-finger swipe right/left** → Switch applications (Alt+Tab)
- **1-finger swipe up/down** → Scroll up/down proportionally
- **Fist (closed hand) held for ~0.6s** → Close application (Alt+F4)
- **Waving hand** → Toggle gesture detection ON/OFF
- **System tray integration** with right-click menu
- **Configurable confirmation dialogs** for destructive actions
- **ML-based detection** (optional) with training tools
- **Calibration system** for user-specific thresholds

## Quick Start

### 1. Installation

```bash
# Clone or download the project
cd HandWaveControl

# Install dependencies
pip install -r requirements.txt

# Run the application
python main.py
```

### 2. First Run

1. **Enable camera permissions** when prompted
2. **Right-click the system tray icon** to access controls
3. **Start Detection** from the tray menu
4. **Wave your hand** to toggle detection on/off
5. **Try the gestures** to control your system!

### Command-Line Options

```bash
# Run with UI (default)
python main.py

# Run headless (no overlay, no tray) - for testing
python main.py --no-ui

# Run headless for 20 seconds then exit - for smoke tests
python main.py --headless

# Run with debug output
python main.py --debug

# Use custom config file
python main.py --config my_config.yaml
```

**Note:** The overlay window (OpenCV GUI) runs on the main thread on Windows to prevent UI freezing. This is required for proper GUI event processing on Windows.

### 3. Calibration (Recommended)

For best results, run calibration to tune thresholds for your camera and distance:

```bash
python tools/calibrate.py --duration 15
```

## Configuration

Edit `config.yaml` to customize behavior:

```yaml
# Gesture detection thresholds
gestures:
  horizontal_velocity_threshold: 200  # Pixels per second
  vertical_velocity_threshold: 150
  fist_threshold: 0.15  # Normalized distance
  wave_velocity_threshold: 50

# Action cooldowns (seconds)
cooldowns:
  swipe: 0.8
  fist: 1.0
  wave: 1.5

# UI settings
ui:
  overlay_width: 320
  overlay_height: 240
  confirmation_timeout: 1.2
  auto_confirm: false  # Auto-confirm destructive actions
```

## Usage Guide

### Gesture Mappings

| Gesture | Action | Description |
|---------|--------|-------------|
| 1-finger swipe right | Next browser tab | Ctrl+Tab |
| 1-finger swipe left | Previous browser tab | Ctrl+Shift+Tab |
| 2-finger swipe right | Next application | Alt+Tab |
| 2-finger swipe left | Previous application | Alt+Shift+Tab |
| 1-finger swipe up | Scroll up | Mouse wheel up |
| 1-finger swipe down | Scroll down | Mouse wheel down |
| Fist (hold 0.6s) | Close application | Alt+F4 |
| Wave hand | Toggle detection | ON/OFF |

### System Tray Controls

Right-click the system tray icon for:
- **Start/Stop Detection** - Toggle gesture recognition
- **Calibrate** - Run calibration routine
- **Settings** - Open configuration
- **Quit** - Exit application

### Keyboard Shortcuts

- **Ctrl+Shift+G** - Toggle detection (fallback)
- **Q** - Quit application (debug mode)
- **G** - Toggle detection (debug mode)

## Advanced Features

### ML-Based Detection

Train a custom model for improved accuracy:

```bash
# 1. Collect training data (optional - if you have dataset.csv in models/, skip this)
python tools/collect_landmarks.py --duration 300

# 2. Train the model (auto-detects CSV files in models/)
python run_training.py
# Or directly:
python tools/train_model.py --data models/dataset.csv

# 3. Enable ML mode in config.yaml (model auto-detects newest if path not found)
ml:
  use_ml: true
  model_path: "models/gesture_model.joblib"  # Optional - auto-detects newest if missing
```

**Auto-Detection Features:**
- Training automatically finds CSV files in `models/` directory
- If multiple CSVs exist, you'll be prompted to choose
- Model loader automatically uses the newest `.joblib` file if configured path doesn't exist
- Models are saved with timestamps: `gesture_model_YYYYMMDD_HHMM.joblib`

### Data Collection

Collect landmark data for ML training:

```bash
python tools/collect_landmarks.py --output my_data.csv --duration 120
```

Available gestures for collection:
- `none` - No gesture
- `swipe_left/right/up/down` - Single finger swipes
- `two_finger_swipe_left/right` - Two finger swipes
- `fist` - Closed hand
- `wave` - Waving motion
- `open_hand` - Open hand

### Calibration

Run calibration to optimize for your setup:

```bash
python tools/calibrate.py --duration 20
```

The calibration process will:
1. Analyze your hand movements
2. Calculate optimal thresholds
3. Update `config.yaml` with recommended values

## UI Threading Architecture

**Important for Windows Users:** The overlay window (OpenCV GUI) must run on the main thread to prevent UI freezing. This is a Windows-specific requirement for proper GUI event processing.

### Threading Model

- **Main Thread:** Runs the overlay mainloop (`cv2.imshow`, `cv2.waitKey`) - required for Windows GUI responsiveness
- **Worker Thread:** Handles camera capture and gesture processing, pushes frames/gestures to queues
- **Tray Thread:** Runs system tray in background (daemon thread, safe)
- **Communication:** Worker threads use `queue.Queue` to send data to the main thread overlay

### Why This Matters

On Windows, OpenCV GUI operations (`cv2.imshow()`, `cv2.waitKey()`) must run on the main thread. Running them in a background thread can cause:
- Intermittent UI freezes
- Window "Not Responding" errors
- Delayed event processing

The refactored code ensures all GUI operations happen on the main thread while keeping camera/inference work in background threads.

## Troubleshooting

### Common Issues

**Camera not detected:**
- Check Windows camera privacy settings
- Ensure camera isn't used by other apps
- Try different device IDs in config

**Gestures not working:**
- Run calibration for your setup
- Adjust thresholds in config.yaml
- Check lighting conditions
- Ensure hand is visible in camera

**PyAutoGUI not working:**
- Run as administrator
- Check Windows security settings
- Disable antivirus temporarily

**System tray not appearing:**
- Check Windows notification area settings
- Ensure pystray is installed
- Run as administrator

### Debug Mode

Run with debug flag for detailed output:

```bash
python main.py --debug
```

This will show:
- Camera feed with landmarks
- Detected gestures in console
- Velocity calculations
- Confidence scores

### Log Files

Check `logs/handwave.log` for detailed error information and debugging.

## Tuning Tips

### For Better Accuracy

1. **Good lighting** - Ensure your hand is well-lit
2. **Stable position** - Keep camera at consistent distance
3. **Clear gestures** - Make deliberate, clear movements
4. **Calibration** - Run calibration for your specific setup

### For Performance

1. **Lower resolution** - Reduce camera resolution in config
2. **Higher cooldowns** - Increase cooldown periods
3. **Disable overlay** - Run in background-only mode
4. **Optimize thresholds** - Use calibration results

### For Different Users

1. **Run calibration** for each user
2. **Save different configs** for different users
3. **Adjust thresholds** based on hand size and movement style
4. **Train custom models** for specific users

## Windows Packaging

Create a Windows executable:

```bash
# Install PyInstaller
pip install pyinstaller

# Build executable
pyinstaller --onefile --noconsole --add-data "config.yaml;." --add-data "models;models" main.py
```

See `packaging/build_instructions.md` for detailed packaging instructions.

## Requirements

- **Python 3.10+**
- **Windows 10/11**
- **Built-in webcam**
- **Administrator privileges** (for system control)

## Dependencies

- `mediapipe` - Hand landmark detection
- `opencv-python` - Camera and image processing
- `pyautogui` - System control and keystrokes
- `pystray` - System tray integration
- `scikit-learn` - ML model training
- `pyyaml` - Configuration management

## License

This project is provided as-is for educational and personal use.

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## Support

For issues and questions:
1. Check the troubleshooting section
2. Review log files
3. Run in debug mode
4. Check Windows camera permissions
5. Verify all dependencies are installed

## Changelog

### Version 1.0.0
- Initial release
- Basic gesture detection
- System tray integration
- Calibration system
- ML training tools
- Windows packaging support
