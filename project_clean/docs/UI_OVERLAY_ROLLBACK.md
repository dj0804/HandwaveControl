# Rollback Instructions

## To Rollback the UI Overlay Main Thread Fix

If you need to revert the changes made by `UI_OVERLAY_MAINTHREAD_FIX.patch`, use one of the following methods:

### Method 1: Using Git (Recommended)

```bash
git apply -R UI_OVERLAY_MAINTHREAD_FIX.patch
```

### Method 2: Manual Rollback

If git is not available, manually revert the following changes:

1. **ui/overlay.py:**
   - Restore `start()` method to create and start overlay thread
   - Restore `_overlay_loop()` method
   - Remove `run_overlay_mainloop()` method
   - Remove `import queue`

2. **main.py:**
   - In `start()` method: Restore overlay.start() call before worker thread
   - In `main()` function: Restore the simple main thread loop instead of calling `run_overlay_mainloop()`
   - Remove `--headless` argument
   - Restore `self.overlay.update_gesture()` call in worker loop

3. **detector/ml_wrapper.py:**
   - Restore simple logging line instead of detailed model info block

### Method 3: Restore from Backup

If you have a backup of the files before the patch was applied, restore:
- `main.py`
- `ui/overlay.py`
- `detector/ml_wrapper.py`

## Notes

- The rollback will restore the previous threading model where overlay runs in a background thread
- This may reintroduce UI freezing issues on Windows
- Make sure to test after rollback to verify behavior

