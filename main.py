"""
Main entry point for HandWave Control application.
"""

import cv2
import numpy as np
import time
import logging
import yaml
import argparse
import threading
import sys
import os
import queue
from typing import Dict, Any, Optional

try:
    from utils.debug_helpers import dump_stacks, heartbeat_mainloop
    DEBUG_HELPERS_AVAILABLE = True
except ImportError:
    DEBUG_HELPERS_AVAILABLE = False
    def dump_stacks(logger=None): pass
    def heartbeat_mainloop(interval=2.0, logger=None): return None

# Import our modules
from detector import GestureDetector, MLWrapper
from ui.overlay import OverlayWindow
from detector import GestureDetector, MLWrapper
from ui.overlay import OverlayWindow
from ui.tray import SystemTray
from tools.calibrate import CalibrationTool, logging
from ui.settings import SettingsDialog

class ActionExecutor:
    """
    Executes system actions based on detected gestures.
    """
    
    def __init__(self):
        """Initialize action executor."""
        self.logger = logging.getLogger('action_executor')
        
        # Import pyautogui here to avoid issues if not available
        try:
            import pyautogui
            self.pyautogui = pyautogui
            self.logger.info("PyAutoGUI imported successfully")
        except ImportError:
            self.logger.error("PyAutoGUI not available")
            self.pyautogui = None
    
    def switch_tab_next(self):
        """Switch to next browser tab."""
        if self.pyautogui:
            self.pyautogui.hotkey('ctrl', 'tab')
            self.logger.info("Switched to next tab")
    
    def switch_tab_previous(self):
        """Switch to previous browser tab."""
        if self.pyautogui:
            self.pyautogui.hotkey('ctrl', 'shift', 'tab')
            self.logger.info("Switched to previous tab")
    
    def switch_application_next(self):
        """Switch to next application."""
        if self.pyautogui:
            self.pyautogui.hotkey('alt', 'tab')
            self.logger.info("Switched to next application")
    
    def switch_application_previous(self):
        """Switch to previous application."""
        if self.pyautogui:
            self.pyautogui.hotkey('alt', 'shift', 'tab')
            self.logger.info("Switched to previous application")
    
    def scroll_up(self):
        """Scroll up."""
        if self.pyautogui:
            self.pyautogui.scroll(3)
            self.logger.info("Scrolled up")
    
    def scroll_down(self):
        """Scroll down."""
        if self.pyautogui:
            self.pyautogui.scroll(-3)
            self.logger.info("Scrolled down")
    
    def close_application(self):
        """Close current application."""
        if self.pyautogui:
            self.pyautogui.hotkey('alt', 'f4')
            self.logger.info("Closed application")

class HandWaveControl:
    """
    Main application class for HandWave Control.
    """
    
    def __init__(self, config_path: str = "config.yaml", debug: bool = False):
        """Initialize the main application."""
        self.config_path = config_path
        self.debug = debug
        self.config = self._load_config()
        self.logger = self._setup_logging()
        
        # Initialize components
        self.gesture_detector = GestureDetector(config_path)
        self.overlay = OverlayWindow(self.config)
        self.tray = None
        
        # ML components
        self.ml_wrapper = None
        if self.config.get('ml', {}).get('use_ml', False):
            model_path = self.config.get('ml', {}).get('model_path', 'models/gesture_model.joblib')
            if os.path.exists(model_path) or self.debug:
                self.ml_wrapper = MLWrapper(model_path, self.config)
                self.gesture_detector.set_ml_wrapper(self.ml_wrapper) # Link ML to detector
                if self.ml_wrapper.is_available():
                    self.logger.info("ML model loaded and linked")
                else:
                    self.logger.warning("ML wrapper initialized but model not available")
            else:
                self.logger.warning("ML model not found, falling back to rule-based detection")
        
        # State
        self.is_running = False
        self.camera = None
        self.action_executor = ActionExecutor()
        
        # CURSOR-PATCH: Thread-safe communication queues
        self.frame_queue = queue.Queue(maxsize=2)  # Small buffer for latest frame
        self.gesture_queue = queue.Queue(maxsize=4)  # Gesture results
        self.camera_lock = threading.Lock()  # Protect camera access
        
        # Worker thread
        self.worker_thread = None
        
        self.logger.info("HandWave Control initialized")
    
    def _load_config(self) -> Dict[str, Any]:
        """Load configuration from YAML file."""
        try:
            with open(self.config_path, 'r') as f:
                return yaml.safe_load(f)
        except FileNotFoundError:
            self.logger.warning(f"Config file {self.config_path} not found, using defaults")
            return self._get_default_config()
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Return default configuration."""
        return {
            'camera': {'device_id': 0, 'width': 640, 'height': 480, 'fps': 30},
            'gestures': {
                'buffer_size': 8,
                'horizontal_velocity_threshold': 200,
                'vertical_velocity_threshold': 150,
                'horizontal_dominance_ratio': 1.4,
                'fist_threshold': 0.15,
                'fist_hold_duration': 0.6,
                'wave_velocity_threshold': 50,
                'wave_duration': 0.6,
                'wave_sign_changes': 3,
                'finger_extension_threshold': 0.8,
                'two_finger_threshold': 0.7
            },
            'cooldowns': {'swipe': 0.8, 'fist': 1.0, 'wave': 1.5},
            'ui': {'overlay_width': 320, 'overlay_height': 240, 'confirmation_timeout': 1.2, 'auto_confirm': False},
            'ml': {'use_ml': False, 'model_path': 'models/gesture_model.joblib', 'confidence_threshold': 0.7},
            'logging': {'level': 'INFO', 'file': 'logs/handwave.log', 'max_size_mb': 10, 'backup_count': 3}
        }
    
    def _setup_logging(self) -> logging.Logger:
        """Setup logging configuration."""
        logger = logging.getLogger('handwave_control')
        
        # Set level
        log_level = self.config.get('logging', {}).get('level', 'INFO')
        logger.setLevel(getattr(logging, log_level))
        
        # Create logs directory
        os.makedirs('logs', exist_ok=True)
        
        # File handler
        log_file = self.config.get('logging', {}).get('file', 'logs/handwave.log')
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(logging.DEBUG)
        
        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        
        # Formatter
        formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        file_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)
        
        # Add handlers
        logger.addHandler(file_handler)
        logger.addHandler(console_handler)
        
        return logger
    
    def _setup_camera(self) -> bool:
        """Setup camera capture."""
        try:
            device_id = self.config.get('camera', {}).get('device_id', 0)
            width = self.config.get('camera', {}).get('width', 640)
            height = self.config.get('camera', {}).get('height', 480)
            fps = self.config.get('camera', {}).get('fps', 30)
            
            self.camera = cv2.VideoCapture(device_id)
            self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, width)
            self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
            self.camera.set(cv2.CAP_PROP_FPS, fps)
            
            if not self.camera.isOpened():
                self.logger.error("Failed to open camera")
                return False
            
            self.logger.info(f"Camera initialized: {width}x{height}@{fps}fps")
            return True
            
        except Exception as e:
            self.logger.error(f"Camera setup failed: {e}")
            return False
    
    def _setup_tray(self):
        """Setup system tray."""
        callbacks = {
            'toggle_detection': self._toggle_detection,
            'calibrate': self._start_calibration,
            'open_settings': self._open_settings,
            'quit': self._quit_application
        }
        
        self.tray = SystemTray(callbacks)
        self.tray.start()
    
    def _get_camera_frame(self) -> Optional[np.ndarray]:
        """Get current camera frame (thread-safe)."""
        if self.camera is None:
            return None
        
        with self.camera_lock:
            ret, frame = self.camera.read()
            if not ret:
                return None
            return frame.copy() if frame is not None else None
    
    def _process_gesture(self, gesture: str, gesture_data: Dict[str, Any]):
        """Process detected gesture and execute action."""
        if not gesture:
            return
        
        self.logger.info(f"Detected gesture: {gesture}")
        
        # Execute action based on gesture
        if gesture == 'wave':
            self._toggle_detection()
        elif gesture == 'fist':
            self._handle_fist_gesture()
        elif gesture in ['swipe_left', 'swipe_right']:
            self._handle_swipe_gesture(gesture)
        elif gesture in ['two_finger_swipe_left', 'two_finger_swipe_right']:
            self._handle_two_finger_swipe_gesture(gesture)
        elif gesture in ['swipe_up', 'swipe_down']:
            self._handle_vertical_swipe_gesture(gesture)
    
    def _handle_fist_gesture(self):
        """Handle fist gesture (close application)."""
        auto_confirm = self.config.get('ui', {}).get('auto_confirm', False)
        
        if auto_confirm:
            self.action_executor.close_application()
        else:
            # Show confirmation dialog
            self.overlay.show_confirmation("Close application?", self._confirm_close_application)
    
    def _confirm_close_application(self, confirmed: bool):
        """Handle confirmation for closing application."""
        if confirmed:
            self.action_executor.close_application()
    
    def _handle_swipe_gesture(self, gesture: str):
        """Handle single-finger swipe gestures."""
        if gesture == 'swipe_left':
            self.action_executor.switch_tab_previous()
        elif gesture == 'swipe_right':
            self.action_executor.switch_tab_next()
    
    def _handle_two_finger_swipe_gesture(self, gesture: str):
        """Handle two-finger swipe gestures."""
        if gesture == 'two_finger_swipe_left':
            self.action_executor.switch_application_previous()
        elif gesture == 'two_finger_swipe_right':
            self.action_executor.switch_application_next()
    
    def _handle_vertical_swipe_gesture(self, gesture: str):
        """Handle vertical swipe gestures."""
        if gesture == 'swipe_up':
            self.action_executor.scroll_up()
        elif gesture == 'swipe_down':
            self.action_executor.scroll_down()
    
    def _toggle_detection(self):
        """Toggle gesture detection."""
        enabled = self.gesture_detector.toggle_detection()
        self.overlay.set_detection_status(enabled)
        
        if self.tray:
            self.tray.show_notification(
                "HandWave Control",
                f"Gesture detection {'enabled' if enabled else 'disabled'}"
            )
    
    def _start_calibration(self):
        """Start calibration process."""
        self.logger.info("Starting calibration...")
        
        # 1. Stop worker loop (pause detection)
        was_running = self.is_running
        self.is_running = False
        if self.worker_thread and self.worker_thread.is_alive():
            try:
                self.worker_thread.join(timeout=2.0)
            except Exception as e:
                self.logger.error(f"Error stopping worker thread: {e}")

        # 2. Release camera
        with self.camera_lock:
            if self.camera:
                self.camera.release()
                self.camera = None
        
        # 3. Release ML model (optional, but good practice if it uses resources)
        self.ml_wrapper = None
        
        # 4. Run calibration (runs in main thread, blocking overlay/tray temporarily)
        # Note: CalibrationTool uses OpenCV windows, which must run in main thread.
        # But here we are called from tray callback which might be in a separate thread depending on backend.
        # On Windows pystray runs in a thread. OpenCV windows might complain if not main thread.
        # However, we'll try running it here.
        try:
            calibrator = CalibrationTool(self.config_path)
            # Run calibration
            calibrator.run_calibration()
            
            # 5. Reload config
            self.config = self._load_config()
            # Update components with new config
            self.gesture_detector.config = self._load_config() # Reload for detector
            self.overlay.config = self.config # Refresh overlay config
            
            self.logger.info("Calibration finished, config reloaded")
            
        except Exception as e:
            self.logger.error(f"Calibration failed: {e}", exc_info=True)
        
        # 6. Restart camera and worker
        if was_running:
            self._setup_camera()
            
            # Re-init ML if enabled (config might have changed)
            if self.config.get('ml', {}).get('use_ml', False):
                 model_path = self.config.get('ml', {}).get('model_path', 'models/gesture_model.joblib')
                 if os.path.exists(model_path) or self.debug:
                    self.ml_wrapper = MLWrapper(model_path, self.config)
                    self.gesture_detector.set_ml_wrapper(self.ml_wrapper)

            self.is_running = True
            self.worker_thread = threading.Thread(target=self._worker_loop, daemon=True, name="CameraWorker")
            self.worker_thread.start()
            self.logger.info("Worker thread restarted after calibration")
    
    def _open_settings(self):
        """Open settings dialog."""
        self.logger.info("Opening settings...")
        
        # Open in a separate process to avoid mainloop conflicts with overlay/tray
        try:
            import subprocess
            subprocess.Popen([sys.executable, "ui/settings.py", "--config", self.config_path])
        except Exception as e:
            self.logger.error(f"Failed to open settings: {e}")
    
    def _quit_application(self):
        """Quit the application."""
        self.logger.info("Quitting application...")
        self.stop()
        sys.exit(0)
    
    def _worker_loop(self):
        """CURSOR-PATCH: Worker thread loop for camera capture and gesture processing."""
        self.logger.info("Worker loop started (camera + OpenCV owned by this thread)")
        
        while self.is_running:
            try:
                # Get camera frame (thread-safe)
                frame = self._get_camera_frame()
                if frame is None:
                    time.sleep(0.01)
                    continue
                
                # CURSOR-PATCH: Send frame to overlay via queue (non-blocking)
                try:
                    if self.frame_queue.full():
                        # Drop oldest frame to keep queue fresh
                        try:
                            self.frame_queue.get_nowait()
                            self.logger.debug("Dropped oldest frame from queue")
                        except queue.Empty:
                            pass
                    self.frame_queue.put_nowait(frame.copy())
                except queue.Full:
                    self.logger.debug("Frame queue full, dropping frame")
                
                # Process gesture detection
                gesture, gesture_data = self.gesture_detector.process_frame(frame)
                
                # CURSOR-PATCH: Send gesture result to overlay via queue (non-blocking)
                try:
                    if self.gesture_queue.full():
                        try:
                            self.gesture_queue.get_nowait()
                            self.logger.debug("Dropped oldest gesture from queue")
                        except queue.Empty:
                            pass
                    self.gesture_queue.put_nowait((gesture, gesture_data))
                except queue.Full:
                    self.logger.debug("Gesture queue full, dropping gesture")
                
                # CURSOR-PATCH: Update overlay state via queue (overlay polls queue on main thread)
                # Do not call overlay methods directly from worker thread
                
                # Process gesture actions
                self._process_gesture(gesture, gesture_data)
                
                # Debug mode
                if self.debug:
                    self._debug_display(frame, gesture, gesture_data)
                
            except Exception as e:
                self.logger.error(f"Worker loop error: {e}", exc_info=True)
                time.sleep(0.01)
    
    def _debug_display(self, frame: np.ndarray, gesture: str, gesture_data: Dict[str, Any]):
        """Display debug information."""
        # Show current frame
        cv2.imshow('Debug', frame)
        
        # Print gesture info
        if gesture:
            print(f"Gesture: {gesture}")
        
        # Show landmarks if available (use MediaPipe format for drawing)
        if 'landmarks_mp' in gesture_data:
            landmarks_mp = gesture_data['landmarks_mp']
            # Draw landmarks on frame using MediaPipe format
            annotated_frame = self.overlay.draw_landmarks(frame, landmarks_mp)
            cv2.imshow('Landmarks', annotated_frame)
    
    def start(self):
        """Start the application."""
        if self.is_running:
            return
        
        self.logger.info("Starting HandWave Control...")
        
        # Setup camera
        if not self._setup_camera():
            self.logger.error("Failed to setup camera")
            return False
        
        # CURSOR-PATCH: Setup tray first (runs in background thread, safe)
        if not hasattr(self, '_tray_disabled'):
            self._setup_tray()
        
        # CURSOR-PATCH: Start worker thread first (before overlay mainloop)
        self.is_running = True
        self.worker_thread = threading.Thread(target=self._worker_loop, daemon=True, name="CameraWorker")
        self.worker_thread.start()
        self.logger.info("Worker thread started")
        
        # CURSOR-PATCH: Start debug helpers if available
        if DEBUG_HELPERS_AVAILABLE:
            heartbeat_mainloop(interval=2.0, logger=self.logger)
            # Schedule stack dump after 10 seconds
            def delayed_dump():
                time.sleep(10.0)
                dump_stacks(self.logger)
            threading.Thread(target=delayed_dump, daemon=True, name="StackDumper").start()
        
        # CURSOR-PATCH: Overlay will be started via run_overlay_mainloop() on main thread
        # Do not start overlay in a thread here
        
        return True
    
    def _get_frame_from_queue(self) -> Optional[np.ndarray]:
        """CURSOR-PATCH: Queue-based frame getter for overlay (non-blocking)."""
        try:
            return self.frame_queue.get_nowait()
        except queue.Empty:
            return None
    
    def stop(self):
        """Stop the application."""
        if not self.is_running:
            return
        
        self.logger.info("Stopping HandWave Control...")
        
        self.is_running = False
        
        # CURSOR-PATCH: Wait for worker thread to finish (with timeout)
        if self.worker_thread and self.worker_thread.is_alive():
            self.worker_thread.join(timeout=2.0)
            if self.worker_thread.is_alive():
                self.logger.warning("Worker thread did not stop within timeout")
        
        # Cleanup components
        with self.camera_lock:
            if self.camera:
                self.camera.release()
        
        if self.overlay:
            self.overlay.stop()
        
        if self.tray:
            self.tray.stop()
        
        if self.gesture_detector:
            self.gesture_detector.cleanup()
        
        cv2.destroyAllWindows()
        
        self.logger.info("HandWave Control stopped")

def main():
    """Main function."""
    parser = argparse.ArgumentParser(description='HandWave Control')
    parser.add_argument('--debug', action='store_true', help='Enable debug mode')
    parser.add_argument('--config', type=str, default='config.yaml', help='Config file path')
    parser.add_argument('--no-ui', action='store_true', help='CURSOR-PATCH: Run headless (no overlay, no tray)')
    parser.add_argument('--headless', action='store_true', help='CURSOR-PATCH: Run headless for 20s then exit (for smoke tests)')
    
    args = parser.parse_args()
    
    # Create application
    app = HandWaveControl(args.config, args.debug)
    
    # CURSOR-PATCH: Disable UI components if --no-ui or --headless flag
    if args.no_ui or args.headless:
        app.overlay = None  # Disable overlay
        app.tray = None  # Disable tray
        app._tray_disabled = True  # Mark tray as disabled
    
    try:
        # CURSOR-PATCH: Start application (non-blocking, worker thread handles processing)
        if not app.start():
            return
        
        # CURSOR-PATCH: Main thread now runs overlay mainloop (required for Windows GUI)
        if args.no_ui or args.headless:
            # Headless mode - run for limited time then exit
            import signal
            def signal_handler(sig, frame):
                print("\nShutting down...")
                app.stop()
                sys.exit(0)
            signal.signal(signal.SIGINT, signal_handler)
            
            # Run for 20 seconds in headless mode
            print("Running in headless mode for 20 seconds...")
            time.sleep(20)
            print("Headless test completed")
            app.stop()
        else:
            # CURSOR-PATCH: Run overlay mainloop on main thread (blocks until overlay closes)
            if app.overlay:
                stop_event = threading.Event()
                try:
                    app.overlay.run_overlay_mainloop(
                        app.frame_queue,
                        app.gesture_queue,
                        stop_event
                    )
                except KeyboardInterrupt:
                    app.logger.info("Overlay interrupted by user")
                finally:
                    stop_event.set()
                    app.logger.info("Overlay closed, shutting down...")
            else:
                # No overlay - just keep main thread alive
                while app.is_running:
                    time.sleep(0.1)
            
    except KeyboardInterrupt:
        print("\nShutting down...")
    finally:
        app.stop()

if __name__ == "__main__":
    main()
