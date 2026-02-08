# UI Overlay Threading Diagnostic

## Current Structure Analysis

### GUI Operations Found

1. **cv2.imshow() calls:**
   - `ui/overlay.py:105` - In `_overlay_loop()` (background thread) ❌ PROBLEM
   - `main.py:386` - In `_debug_display()` (worker thread) ⚠️ DEBUG ONLY
   - `main.py:397` - In `_debug_display()` (worker thread) ⚠️ DEBUG ONLY

2. **cv2.waitKey() calls:**
   - `ui/overlay.py:95` - In `_overlay_loop()` (background thread) ❌ PROBLEM
   - `ui/overlay.py:108` - In `_overlay_loop()` (background thread) ❌ PROBLEM

3. **Overlay thread creation:**
   - `ui/overlay.py:72` - `Thread(target=self._overlay_loop, daemon=True).start()` ❌ PROBLEM

4. **Tray thread:**
   - `ui/tray.py:77` - `Thread(target=self._run_tray, daemon=True).start()` ✅ SAFE (pystray can run in background thread)

### Current Thread Structure

| Component | Thread | GUI Operations | Status |
|-----------|--------|----------------|--------|
| Main Thread | Main | None | ✅ Safe |
| Worker Thread | Daemon | Debug cv2.imshow only | ✅ Safe (debug only) |
| Overlay Thread | Daemon | cv2.imshow, cv2.waitKey | ❌ **PROBLEM** |
| Tray Thread | Daemon | icon.run() | ✅ Safe |

### Problem

On Windows, OpenCV GUI operations (`cv2.imshow()`, `cv2.waitKey()`) must run on the main thread. Running them in a background thread can cause:
- Intermittent UI freezes
- Window not responding
- Event processing delays

### Solution

Move all `cv2.imshow()` and `cv2.waitKey()` calls to main thread by:
1. Creating `run_overlay_mainloop()` that runs on main thread
2. Worker threads only push to queues
3. Main thread polls queues and displays frames

