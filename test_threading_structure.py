# CURSOR-PATCH: Simple test to verify threading structure without full dependencies
"""Test threading structure without requiring mediapipe/opencv."""

import sys
import os
sys.path.insert(0, '.')

import threading
import time

def test_threading_structure():
    """Test that all threads are properly configured."""
    print("Testing threading structure...")
    print()
    
    # Check main.py structure
    with open('main.py', 'r') as f:
        main_content = f.read()
    
    checks = {
        'Worker thread is daemon': 'daemon=True' in main_content and 'CameraWorker' in main_content,
        'Tray thread is daemon': 'daemon=True' in open('ui/tray.py').read() and 'tray_thread' in open('ui/tray.py').read(),
        'Overlay thread is daemon': 'daemon=True' in open('ui/overlay.py').read() and 'overlay_thread' in open('ui/overlay.py').read(),
        'No blocking queue.get()': 'queue.get(' not in main_content.replace('get_nowait()', ''),
        'Join has timeout': 'join(timeout=' in main_content,
        'Debug helpers exist': os.path.exists('utils/debug_helpers.py'),
    }
    
    all_passed = True
    for check, passed in checks.items():
        status = "[OK]" if passed else "[FAIL]"
        print(f"{status} {check}")
        if not passed:
            all_passed = False
    
    print()
    if all_passed:
        print("[OK] Threading structure is correct")
        return True
    else:
        print("[FAIL] Some threading issues detected")
        return False

if __name__ == "__main__":
    success = test_threading_structure()
    sys.exit(0 if success else 1)

