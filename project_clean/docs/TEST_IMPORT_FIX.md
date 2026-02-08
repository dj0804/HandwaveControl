# Testing the Import Fix

## Quick Test Commands

### 1. Test Package Import (No Dependencies Required)
```bash
python -c "import sys; sys.path.insert(0, '.'); import tools; print('✓ Package import successful')"
```
**Expected:** `✓ Package import successful`

### 2. Test Direct Import Path (Will fail on mediapipe if not installed, but import path works)
```bash
python -c "import sys; sys.path.insert(0, '.'); from tools.collect_landmarks import LandmarkCollector"
```
**Expected:** Either:
- ✅ Success (if dependencies installed)
- ❌ `ModuleNotFoundError: No module named 'mediapipe'` (import path works, just missing dependency)

**NOT expected:** `ModuleNotFoundError: No module named 'tools.collect_landmarks'` (this is the bug we fixed)

### 3. Test All Runner Scripts (After installing dependencies)
```bash
# Install dependencies first
pip install -r requirements.txt

# Then test each runner
python run_data_collection.py --help 2>&1 | head -5
python run_training.py --help 2>&1 | head -5  
python run_calibration.py --help 2>&1 | head -5
```

### 4. Verify File Structure
```bash
# Check __init__.py exists
python -c "import os; print('tools/__init__.py exists:', os.path.exists('tools/__init__.py'))"

# List tools directory
dir tools
# Should show: __init__.py, calibrate.py, collect_landmarks.py, train_model.py
```

## Full Test Sequence

```bash
# Step 1: Verify fix is applied
python -c "import os; assert os.path.exists('tools/__init__.py'), 'tools/__init__.py missing!'"

# Step 2: Test package import
python -c "import sys; sys.path.insert(0, '.'); import tools; print('✓ Package import works')"

# Step 3: Test direct imports (may fail on dependencies, but import path should work)
python -c "import sys; sys.path.insert(0, '.'); from tools.collect_landmarks import LandmarkCollector; print('✓ collect_landmarks import works')" 2>&1 | findstr /C:"tools.collect_landmarks" && echo "❌ Import path still broken" || echo "✓ Import path works (dependency error is expected)"

# Step 4: Install dependencies and test full functionality
pip install -r requirements.txt
python run_calibration.py
```

## Success Criteria

✅ **Fixed if:**
- `import tools` works
- `from tools.collect_landmarks import LandmarkCollector` works (or fails on 'mediapipe', not 'tools.collect_landmarks')
- Runner scripts can import from tools package

❌ **Still broken if:**
- `ModuleNotFoundError: No module named 'tools.collect_landmarks'` appears
- `ModuleNotFoundError: No module named 'tools'` appears

## Troubleshooting

If tests still fail:

1. **Check current directory:**
   ```bash
   cd "D:\DEV\Projects\Hand gesture controller"
   ```

2. **Verify __init__.py exists:**
   ```bash
   type tools\__init__.py
   ```

3. **Check Python path:**
   ```bash
   python -c "import sys; print('\n'.join(sys.path))"
   ```

4. **Test with explicit path:**
   ```bash
   python -c "import sys; import os; sys.path.insert(0, os.path.abspath('.')); from tools.collect_landmarks import LandmarkCollector"
   ```

