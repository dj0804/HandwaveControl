# ML Training & Auto-Loading - Release Summary

## What Changed

### 1. Training Improvements
- **Auto-detect CSV files**: Training script automatically finds CSV files in `models/` directory
- **Auto-select single CSV**: If only one CSV exists, it's selected automatically
- **Column auto-detection**: Automatically detects landmark and label columns even if names differ
- **CSV preprocessing**: Maps non-standard column names to expected format
- **Timestamped models**: Saves models with timestamps (e.g., `gesture_model_20251203_0043.joblib`)

### 2. Model Loading Improvements
- **Auto-detect newest model**: If configured model path doesn't exist, automatically finds newest `.joblib` in `models/`
- **Helpful error messages**: Clear instructions when no model is found
- **Robust path resolution**: Handles relative and absolute paths correctly

### 3. Testing & Development
- **--no-ui flag**: Added headless mode for testing (`python main.py --no-ui`)
- **Model loading test**: Created `test_model_loading.py` for quick verification

## Files Modified

1. **run_training.py** - Auto-detect CSV files in models/
2. **tools/train_model.py** - Column auto-detection, preprocessing, timestamped saves
3. **detector/ml_wrapper.py** - Auto-detect newest model on load
4. **main.py** - Added --no-ui flag for headless testing

## How to Use

### Training a Model

```bash
# Simple - auto-detects CSV in models/
python run_training.py

# Direct - specify CSV file
python tools/train_model.py --data models/dataset.csv --model_dir models
```

**What happens:**
1. Script finds `models/dataset.csv` automatically
2. Auto-detects columns (handles `landmark_0` to `landmark_62`, `gesture_label`)
3. Trains Random Forest and SVM models
4. Saves best model as `models/gesture_model.joblib`
5. Also saves timestamped version: `models/gesture_model_YYYYMMDD_HHMM.joblib`

### Using Trained Model

```bash
# 1. Enable ML mode in config.yaml
ml:
  use_ml: true
  # model_path is optional - auto-detects newest if not specified

# 2. Run application
python main.py
```

**What happens:**
1. App checks configured model path
2. If not found, automatically finds newest `.joblib` in `models/`
3. Loads model and uses it for gesture detection
4. Logs which model was loaded

### Testing

```bash
# Test model loading (no dependencies required)
python test_model_loading.py

# Test full app in headless mode (requires all dependencies)
python main.py --no-ui
```

## Training Results

**From test run:**
- Dataset: 2,617 samples
- Gestures: 8 classes (fist, swipe_*, two_finger_swipe_*, wave)
- Best model: Random Forest
- Accuracy: 97.14%
- Cross-validation: 89.50% (±5.00%)

**Model files created:**
- `models/gesture_model.joblib` (primary)
- `models/gesture_model_20251203_0043.joblib` (timestamped)
- `models/training_report.txt` (detailed report)

## Commands to Run

### Complete Workflow

```bash
# 1. Train model (if you have dataset.csv in models/)
python run_training.py

# 2. Verify model was created
python test_model_loading.py

# 3. Enable ML mode
# Edit config.yaml: set use_ml: true

# 4. Run application
python main.py

# 5. Test headless (optional)
python main.py --no-ui
```

### Quick Start (if model already exists)

```bash
# Just enable ML and run
# 1. Set use_ml: true in config.yaml
# 2. Run:
python main.py
```

## Notes

- **TFLite Export**: Currently skipped (requires TensorFlow conversion). Joblib format is primary.
- **Column Mapping**: Automatically handles common column name variations
- **Model Selection**: Always uses newest model if multiple exist
- **Dependencies**: Training requires `joblib`, `scikit-learn`, `pandas` (already in requirements.txt)

## Reverting Changes

All changes are marked with `# CURSOR-PATCH` comments. To revert:
1. Search for `# CURSOR-PATCH` in modified files
2. Remove or comment out marked sections
3. Or use git: `git checkout run_training.py tools/train_model.py detector/ml_wrapper.py main.py`

## Status

✅ **Training**: Working - auto-detects CSV, trains models, saves with timestamps
✅ **Loading**: Working - auto-detects newest model, helpful error messages
✅ **Testing**: Working - model loading test passes
⚠️ **TFLite**: Not implemented (requires TensorFlow model conversion)

