# UI Overlay Main Thread Fix - Summary

## Problem

The overlay window was running in a background thread with OpenCV GUI operations (`cv2.imshow()`, `cv2.waitKey()`), causing intermittent UI freezes on Windows.

## Solution

Refactored the code so that:
1. **Overlay mainloop runs on main thread** - All `cv2.imshow()` and `cv2.waitKey()` calls now happen on the main thread
2. **Worker threads only push to queues** - Camera/inference work happens in background threads and communicates via `queue.Queue`
3. **Tray remains safe** - System tray continues to run in a daemon thread (pystray supports this)

## Files Changed

1. **ui/overlay.py**
   - Added `run_overlay_mainloop()` method that runs on main thread
   - Deprecated `start()` method (kept for compatibility)
   - Removed `_overlay_loop()` that ran in background thread
   - All GUI operations now in `run_overlay_mainloop()`

2. **main.py**
   - Modified `start()` to not start overlay in thread
   - Modified `main()` to call `run_overlay_mainloop()` on main thread
   - Added `--headless` flag for smoke tests
   - Worker thread no longer calls overlay methods directly

3. **detector/ml_wrapper.py**
   - Enhanced model loading logging with detailed information

## Testing

### Smoke Test (Passed)
```bash
python -u main.py --headless
```
- Runs for 20 seconds in headless mode
- Worker thread processes frames
- No UI freezing
- See `smoke_log.txt` for full output

### UI Test (Manual)
```bash
python -u main.py
```
- Overlay window should open and remain responsive
- Window can be moved/resized without freezing
- Press 'q' to close gracefully
- Heartbeat logs appear every 10 seconds

## Rollback

See `UI_OVERLAY_ROLLBACK.md` for rollback instructions.

## Patch File

Apply the patch with:
```bash
git apply UI_OVERLAY_MAINTHREAD_FIX.patch
```

Or manually apply the changes shown in the patch file.

