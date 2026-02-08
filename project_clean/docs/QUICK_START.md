# Quick Start Guide - HandWave Control

**Fast reference for running HandWave Control**

---

## 🚀 First Time Setup (5 minutes)

```bash
# 1. Install dependencies
python setup.py

# 2. Test camera
python cameratest.py

# 3. Calibrate (recommended)
python run_calibration.py

# 4. Run application
python main.py
```

---

## 📋 Daily Usage

```bash
# Start the application
python main.py

# Or use batch file
start_handwave.bat
```

**Then:**
1. Right-click system tray icon → **Start Detection**
2. Wave hand to toggle detection ON/OFF
3. Perform gestures to control system

---

## 🎯 Gesture Reference

| Gesture | Action |
|---------|--------|
| 👉 Swipe right (1 finger) | Next browser tab |
| 👈 Swipe left (1 finger) | Previous browser tab |
| 👉👉 Swipe right (2 fingers) | Next application |
| 👈👈 Swipe left (2 fingers) | Previous application |
| 👆 Swipe up (1 finger) | Scroll up |
| 👇 Swipe down (1 finger) | Scroll down |
| ✊ Fist (hold 0.6s) | Close application |
| 👋 Wave hand | Toggle detection |

---

## ⚙️ Common Commands

```bash
# Setup & Testing
python setup.py                    # Initial setup
python test_basic.py              # Test installation
python cameratest.py               # Test camera

# Calibration
python run_calibration.py          # Run calibration

# Main Application
python main.py                     # Start application
python main.py --debug             # Start with debug mode

# ML Training (Optional)
python run_data_collection.py      # Collect training data
python run_training.py             # Train ML model
```

---

## 🔧 Quick Troubleshooting

| Problem | Solution |
|---------|----------|
| Camera not detected | Check Windows camera privacy settings |
| Gestures not working | Run calibration: `python run_calibration.py` |
| No system tray icon | Check notification area, run as admin |
| Actions not executing | Run as Administrator |
| App crashes | Check `logs/handwave.log` |

---

## 📁 Important Files

- `main.py` - Main application
- `config.yaml` - Configuration
- `logs/handwave.log` - Application logs
- `COMPLETE_SETUP_GUIDE.md` - Full detailed guide

---

## ✅ Success Checklist

- [ ] Dependencies installed (`python setup.py`)
- [ ] Camera working (`python cameratest.py`)
- [ ] Calibration completed (`python run_calibration.py`)
- [ ] Application starts (`python main.py`)
- [ ] System tray icon visible
- [ ] Detection can be toggled
- [ ] Gestures are detected

---

**For detailed instructions, see `COMPLETE_SETUP_GUIDE.md`**

