# Testing Instructions for GUI Freeze Fix

## Quick Test

```bash
# Run with unbuffered output to see logs immediately
python -u main.py
```

**Expected Behavior:**
- ✅ Application starts without freezing
- ✅ System tray icon appears and is responsive
- ✅ Overlay window opens and displays camera feed
- ✅ UI remains responsive (can interact with tray menu)
- ✅ Logs show "Worker thread started, main thread free for UI"
- ✅ Application runs for 30+ seconds without freezing

## Detailed Test Sequence

### Test 1: Basic Startup
```bash
python -u main.py
```

**Check:**
1. Application starts within 2-3 seconds
2. System tray icon appears
3. Overlay window opens (if enabled)
4. No "Not Responding" in window title
5. Logs show:
   - "HandWave Control initialized"
   - "Starting HandWave Control..."
   - "Camera initialized"
   - "Overlay window started"
   - "Worker loop started"
   - "Worker thread started, main thread free for UI"

**Duration:** Let run for 30 seconds, UI should remain responsive

---

### Test 2: System Tray Responsiveness
```bash
python -u main.py
```

**Steps:**
1. Right-click system tray icon
2. Menu should appear immediately (< 1 second)
3. Click "Start/Stop Detection" - should respond immediately
4. Click "Quit" - should exit cleanly

**Expected:** All actions respond within 1 second

---

### Test 3: Overlay Window Responsiveness
```bash
python -u main.py
```

**Steps:**
1. Overlay window should display camera feed
2. Window should update smoothly (30fps)
3. Press 'q' in overlay window - should close cleanly
4. Window should not freeze or become unresponsive

**Expected:** Smooth video feed, responsive to keyboard input

---

### Test 4: Long-Run Stability
```bash
python -u main.py
```

**Steps:**
1. Start application
2. Let run for 2-3 minutes
3. Interact with system tray periodically
4. Check overlay window remains responsive

**Expected:** No freezing, no memory leaks, consistent performance

---

### Test 5: Camera Test (Sanity Check)
```bash
python cameratest.py
```

**Expected:** Camera opens and displays feed (if this works, camera is OK)

---

### Test 6: Debug Mode
```bash
python -u main.py --debug
```

**Expected:**
- Debug windows appear
- Additional logging output
- UI remains responsive
- No performance degradation

---

## Verification Checklist

After running tests, verify:

- [ ] Application starts without freezing
- [ ] System tray icon appears and is clickable
- [ ] Overlay window opens and shows camera feed
- [ ] Tray menu responds to clicks immediately
- [ ] Application runs for 30+ seconds without freezing
- [ ] Logs show "Worker thread started, main thread free for UI"
- [ ] No "Not Responding" messages
- [ ] CPU usage is reasonable (< 50% on modern CPU)
- [ ] Memory usage is stable (no continuous growth)

---

## Troubleshooting

### If UI still freezes:

1. **Check logs:**
   ```bash
   tail -f logs/handwave.log
   ```
   Look for errors or where it stops logging

2. **Check thread status:**
   - Logs should show "Worker thread started"
   - If missing, worker thread may not have started

3. **Check camera:**
   ```bash
   python cameratest.py
   ```
   If camera test fails, camera may be blocking

4. **Check for other blocking operations:**
   - Search for `time.sleep()` calls > 0.1 seconds
   - Search for `.join()` calls without timeout
   - Search for blocking `queue.get()` calls

### If overlay window doesn't appear:

1. Check `config.yaml` - overlay may be disabled
2. Check logs for "Overlay window started"
3. Try running with `--debug` flag

### If system tray doesn't appear:

1. Check Windows notification area settings
2. Check logs for "System tray started"
3. Try running as Administrator

---

## Success Criteria

✅ **Fix is successful if:**
- Application runs for 30+ seconds without freezing
- System tray is responsive
- Overlay window updates smoothly
- No "Not Responding" messages
- Logs show worker thread started

❌ **Fix failed if:**
- UI freezes within 10 seconds
- System tray is unresponsive
- Overlay window doesn't update
- "Not Responding" messages appear
- Logs stop after "Starting main loop..."

---

## Performance Benchmarks

**Expected Performance:**
- Startup time: < 3 seconds
- Tray menu response: < 1 second
- Frame rate: 20-30 FPS (depending on camera)
- CPU usage: 10-30% (single core)
- Memory usage: 100-200 MB

**If performance is worse:**
- Check camera resolution in config
- Check for other processes using camera
- Check system resources

---

## Reverting the Fix

If you need to revert:

1. The patch is marked with `# CURSOR-PATCH` comments
2. Search for these comments to find all changes
3. Restore original code by removing:
   - Queue imports and initialization
   - Worker thread code
   - Queue-based frame passing
   - Thread locks

Or use git:
```bash
git checkout main.py ui/overlay.py
```

