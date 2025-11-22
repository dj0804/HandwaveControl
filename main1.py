# main.py (final patched) - HandWave Control main entry
# This version uses a detection queue + detection worker to keep GUI responsive.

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
from threading import Lock
from typing import Dict, Any, Optional

# Import our modules (keep your real module names/paths)
# These should already exist in your repo
from detector import GestureDetector, MLWrapper
from ui.overlay import OverlayWindow
from ui.tray import SystemTray

# ----------------------------------------------------------------------------- 
# HandWaveControl
# ----------------------------------------------------------------------------- 
class HandWaveControl:
    """
    Main application class for HandWave Control.
    """

    def __init__(self, config_path: str = "config.yaml", debug: bool = False):
        """Initialize the main application."""
        self.config_path = config_path
        self.debug = debug

        # Temporary logger so config load can safely use logging
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger('handwave_control')

        # Load config early (safe)
        self.config = self._load_config()

        # Now set up logging properly using config
        self.logger = self._setup_logging()

        # Components (do not start cameras or windows here)
        self.gesture_detector = GestureDetector(config_path)
        self.overlay = OverlayWindow(self.config)
        self.tray: Optional[SystemTray] = None

        # Overlay/camera flags to avoid duplicate starts
        self._overlay_started = False
        self._camera_initialized = False

        # ML components (optional)
        self.ml_wrapper = None
        if self.config.get('ml', {}).get('use_ml', False):
            model_path = self.config.get('ml', {}).get('model_path', 'models/gesture_model.joblib')
            if os.path.exists(model_path):
                try:
                    self.ml_wrapper = MLWrapper(model_path, self.config)
                    self.logger.info("ML model loaded (MLWrapper)")
                except Exception as e:
                    self.logger.warning(f"Failed to load MLWrapper: {e}. Falling back to rule-based.")
            else:
                self.logger.warning("ML model not found, falling back to rule-based detection")

        # State
        self.is_running = False
        self._worker_thread: Optional[threading.Thread] = None
        self.camera = None
        self.action_executor = ActionExecutor()

        # Detection queue & last-result storage (thread-safe)
        self._detection_queue = queue.Queue(maxsize=2)  # very small buffer
        self._last_result_lock = Lock()
        self._last_result = (None, {})
        self._detection_thread: Optional[threading.Thread] = None
        self._detection_running = False

        self.logger.info("HandWave Control initialized")

    # ---------------- config & logging ----------------
    def _load_config(self) -> Dict[str, Any]:
        """Load configuration from YAML file."""
        try:
            with open(self.config_path, 'r') as f:
                cfg = yaml.safe_load(f) or {}
                # Merge defaults (top-level) so keys exist
                defaults = self._get_default_config()
                merged = defaults.copy()
                merged.update(cfg)
                return merged
        except FileNotFoundError:
            self.logger.warning(f"Config file {self.config_path} not found, using defaults")
            return self._get_default_config()
        except Exception as e:
            self.logger.error(f"Failed to load config: {e}, using defaults")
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
            'ml': {'use_ml': False, 'model_path': 'models/gesture_model.joblib', 'confidence_threshold': 0.7,
                   'input_width': 256, 'input_height': 256},
            'logging': {'level': 'INFO', 'file': 'logs/handwave.log', 'max_size_mb': 10, 'backup_count': 3}
        }

    def _setup_logging(self) -> logging.Logger:
        """Setup logging configuration based on config file."""
        logger = logging.getLogger('handwave_control')
        log_level = self.config.get('logging', {}).get('level', 'INFO')
        logger.setLevel(getattr(logging, log_level, logging.INFO))

        os.makedirs('logs', exist_ok=True)
        log_file = self.config.get('logging', {}).get('file', 'logs/handwave.log')

        # Avoid adding duplicate handlers on repeated runs
        if not any(getattr(h, 'baseFilename', None) == os.path.abspath(log_file) for h in logger.handlers if isinstance(h, logging.FileHandler)):
            file_handler = logging.FileHandler(log_file)
            file_handler.setLevel(logging.DEBUG)
            formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
            file_handler.setFormatter(formatter)
            logger.addHandler(file_handler)

        if not any(isinstance(h, logging.StreamHandler) for h in logger.handlers):
            console_handler = logging.StreamHandler()
            console_handler.setLevel(logging.INFO)
            console_handler.setFormatter(logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s'))
            logger.addHandler(console_handler)

        return logger

    # ---------------- camera ----------------
    def _setup_camera(self) -> bool:
        """Setup camera capture. Called from the worker thread so windows and waitKey live in same thread."""
        if self._camera_initialized:
            self.logger.debug("Camera already initialized (skipping)")
            return True

        try:
            device_id = self.config.get('camera', {}).get('device_id', 0)
            width = self.config.get('camera', {}).get('width', 640)
            height = self.config.get('camera', {}).get('height', 480)
            fps = self.config.get('camera', {}).get('fps', 30)

            # Use DirectShow backend on Windows for better behavior
            self.camera = cv2.VideoCapture(device_id, cv2.CAP_DSHOW)
            self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, width)
            self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
            self.camera.set(cv2.CAP_PROP_FPS, fps)

            if not self.camera.isOpened():
                self.logger.error("Failed to open camera")
                return False

            self._camera_initialized = True
            self.logger.info(f"Camera initialized: {width}x{height}@{fps}fps")
            return True

        except Exception as e:
            self.logger.error(f"Camera setup failed: {e}")
            return False

    # ---------------- tray ----------------
    def _setup_tray(self):
        """Create SystemTray object but do not call run() here; we'll run the icon on main thread."""
        callbacks = {
            'toggle_detection': self._toggle_detection,
            'calibrate': self._start_calibration,
            'open_settings': self._open_settings,
            'quit': self._quit_application
        }
        self.tray = SystemTray(callbacks)

    # ---------------- detection worker ----------------
    def _detection_worker(self):
        """Worker thread that performs heavy inference. Pulls frames from queue."""
        import traceback
        self.logger.info("Detection worker started")
        while self._detection_running:
            try:
                try:
                    frame = self._detection_queue.get(timeout=0.5)
                except queue.Empty:
                    continue

                if frame is None:
                    self.logger.debug("Detection worker received None frame - skipping")
                    try:
                        self._detection_queue.task_done()
                    except Exception:
                        pass
                    continue

                # Basic frame validation
                try:
                    h, w = frame.shape[:2]
                except Exception:
                    self.logger.warning("Frame has unexpected shape - skipping")
                    try:
                        self._detection_queue.task_done()
                    except Exception:
                        pass
                    continue

                self.logger.debug(f"Detection: frame {w}x{h} queue={self._detection_queue.qsize()} use_ml={bool(self.config.get('ml', {}).get('use_ml', False)) and bool(self.ml_wrapper)}")

                # If ML wrapper present, use it; else try gesture_detector rule-based
                use_ml = bool(self.config.get('ml', {}).get('use_ml', False)) and (self.ml_wrapper is not None)
                t0 = time.time()
                try:
                    if use_ml:
                        # resize to model input size if configured
                        iw = int(self.config.get('ml', {}).get('input_width', 256))
                        ih = int(self.config.get('ml', {}).get('input_height', 256))
                        try:
                            small = cv2.resize(frame, (iw, ih), interpolation=cv2.INTER_LINEAR)
                        except Exception:
                            small = frame
                        # ml_wrapper must expose run_inference(frame) returning gesture, gesture_data
                        gesture, gesture_data = self.ml_wrapper.run_inference(small)
                    else:
                        # Prefer a fast rule-based method if available
                        if hasattr(self.gesture_detector, 'process_frame_rulebased'):
                            gesture, gesture_data = self.gesture_detector.process_frame_rulebased(frame)
                        else:
                            # fallback to generic process_frame (may be ML-backed)
                            gesture, gesture_data = self.gesture_detector.process_frame(frame)
                except Exception as e:
                    self.logger.error(f"Error during inference/detection: {e}\n{traceback.format_exc()}")
                    gesture, gesture_data = None, {}

                t1 = time.time()
                dt = t1 - t0
                self.logger.info(f"INFERENCE time: {dt:.3f}s (thread={threading.get_ident()}) gesture={gesture} queue={self._detection_queue.qsize()}")
                if dt > 0.15:
                    self.logger.warning(f"Slow inference detected: {dt:.3f}s")

                # save last result
                with self._last_result_lock:
                    self._last_result = (gesture, gesture_data or {})

                try:
                    self._detection_queue.task_done()
                except Exception:
                    pass

            except Exception as e:
                self.logger.error(f"Detection worker error: {e}")
                time.sleep(0.05)
        self.logger.info("Detection worker exiting")

    # ---------------- main worker loop (owns camera & GUI) ----------------
    def _main_loop(self):
        """
        Worker thread: opens camera, creates overlay windows and pumps cv2.waitKey.
        It enqueues frames for inference and uses last_result for overlay/actions.
        """
        if not self._setup_camera():
            self.logger.error("Camera setup failed in worker thread. Exiting worker.")
            return

        # Start overlay (should NOT create its own windows or block) - idempotent
        if not self._overlay_started:
            try:
                self.overlay.start(self._get_camera_frame)
                self._overlay_started = True
                self.logger.info("Overlay started")
            except Exception:
                self.logger.exception("Overlay.start() raised exception (continuing)")

        # Start detection thread (idempotent)
        if not self._detection_running:
            self._detection_running = True
            self._detection_thread = threading.Thread(target=self._detection_worker, daemon=True)
            self._detection_thread.start()
            self.logger.info("Detection worker thread started")

        self.logger.info("Worker loop started (camera + OpenCV owned by this thread)")

        # Main loop: read frames, enqueue to detection, render using last_result
        while self.is_running:
            try:
                frame = self._get_camera_frame()
                if frame is None:
                    time.sleep(0.005)
                    continue

                # Enqueue frame for detection without blocking - prefer freshest frame.
                try:
                    if self._detection_queue.full():
                        try:
                            _ = self._detection_queue.get_nowait()
                            self._detection_queue.task_done()
                            self.logger.debug("Dropped oldest frame in queue to enqueue fresh")
                        except Exception:
                            pass
                    self._detection_queue.put_nowait(frame.copy())
                except queue.Full:
                    self.logger.debug("Queue full - dropping current frame")

                # Read last inference result (non-blocking)
                with self._last_result_lock:
                    gesture, gesture_data = self._last_result

                # Update overlay state (should be fast)
                try:
                    self.overlay.update_gesture(gesture, gesture_data.get('confidence', 0.0) if isinstance(gesture_data, dict) else 0.0)
                except Exception:
                    pass

                # Execute actions based on last result (control spam via cooldown logic)
                if gesture:
                    self._process_gesture(gesture, gesture_data or {})

                # Render and show frame (overlay.render should be fast)
                try:
                    annotated = self.overlay.render(frame) if hasattr(self.overlay, 'render') else frame
                except Exception:
                    annotated = frame

                cv2.imshow("Hand Wave Gesture", annotated)

                # process GUI events (must be here)
                key = cv2.waitKey(1) & 0xFF
                if key == ord('q'):
                    self.logger.info("q pressed in worker — stopping")
                    self.is_running = False
                    break
                elif key == ord('g'):
                    self._toggle_detection()

            except Exception as e:
                self.logger.error(f"Worker loop error: {e}")
                time.sleep(0.01)

        # Tear down detection thread
        self._detection_running = False
        if self._detection_thread and self._detection_thread.is_alive():
            self._detection_thread.join(timeout=1.0)

        # Cleanup
        try:
            if self.camera:
                self.camera.release()
        except Exception:
            pass
        try:
            cv2.destroyAllWindows()
        except Exception:
            pass

        self.logger.info("Worker loop exiting")

    # ---------------- helper methods & actions (mostly from your original file) ----------------
    def _get_camera_frame(self) -> Optional[np.ndarray]:
        """Get current camera frame. Called from worker thread."""
        if self.camera is None:
            return None
        ret, frame = self.camera.read()
        return frame if ret else None

    def _process_gesture(self, gesture: str, gesture_data: Dict[str, Any]):
        if not gesture:
            return
        self.logger.info(f"Detected gesture: {gesture}")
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
        auto_confirm = self.config.get('ui', {}).get('auto_confirm', False)
        if auto_confirm:
            self.action_executor.close_application()
        else:
            self.overlay.show_confirmation("Close application?", self._confirm_close_application)

    def _confirm_close_application(self, confirmed: bool):
        if confirmed:
            self.action_executor.close_application()

    def _handle_swipe_gesture(self, gesture: str):
        if gesture == 'swipe_left':
            self.action_executor.switch_tab_previous()
        elif gesture == 'swipe_right':
            self.action_executor.switch_tab_next()

    def _handle_two_finger_swipe_gesture(self, gesture: str):
        if gesture == 'two_finger_swipe_left':
            self.action_executor.switch_application_previous()
        elif gesture == 'two_finger_swipe_right':
            self.action_executor.switch_application_next()

    def _handle_vertical_swipe_gesture(self, gesture: str):
        if gesture == 'swipe_up':
            self.action_executor.scroll_up()
        elif gesture == 'swipe_down':
            self.action_executor.scroll_down()

    def _toggle_detection(self):
        enabled = self.gesture_detector.toggle_detection()
        try:
            self.overlay.set_detection_status(enabled)
        except Exception:
            pass
        if self.tray:
            self.tray.show_notification("HandWave Control", f"Gesture detection {'enabled' if enabled else 'disabled'}")

    def _start_calibration(self):
        self.logger.info("Starting calibration... (not implemented in this stub)")

    def _open_settings(self):
        self.logger.info("Opening settings... (not implemented)")

    def _quit_application(self):
        self.logger.info("Quit requested from tray")
        self.stop()
        try:
            if self.tray and hasattr(self.tray, 'icon'):
                self.tray.icon.stop()
        except Exception:
            pass
        try:
            sys.exit(0)
        except SystemExit:
            os._exit(0)

    # ---------------- app lifecycle ----------------
    def start(self):
        """Start the application: spawn worker thread (GUI+camera) and run tray on main thread."""
        if self.is_running:
            return

        self.logger.info("Starting HandWave Control...")

        # Prepare tray object
        self._setup_tray()

        # Start worker thread (owns camera & GUI)
        self.is_running = True
        self._worker_thread = threading.Thread(target=self._main_loop, daemon=True)
        self._worker_thread.start()

        # Run tray icon on main thread (blocking)
        if self.tray and hasattr(self.tray, 'icon'):
            self.logger.info("Starting system tray (main thread). Use tray menu to control detection.")
            try:
                self.tray.icon.run()
            except Exception as e:
                self.logger.error(f"Tray.run() error: {e}")
        else:
            # If tray isn't available, just wait for the worker to finish
            if self._worker_thread:
                self._worker_thread.join()

        return True

    def stop(self):
        """Stop the application and clean resources."""
        if not self.is_running:
            return
        self.logger.info("Stopping HandWave Control...")
        self.is_running = False

        # Wait for worker thread to exit
        if self._worker_thread and self._worker_thread.is_alive():
            self._worker_thread.join(timeout=2.0)

        # Stop detection thread explicitly
        self._detection_running = False
        if self._detection_thread and self._detection_thread.is_alive():
            self._detection_thread.join(timeout=1.0)

        try:
            self.overlay.stop()
        except Exception:
            pass

        try:
            if self.tray:
                try:
                    self.tray.icon.stop()
                except Exception:
                    pass
                try:
                    self.tray.stop()
                except Exception:
                    pass
        except Exception:
            pass

        try:
            if self.gesture_detector:
                self.gesture_detector.cleanup()
        except Exception:
            pass

        try:
            cv2.destroyAllWindows()
        except Exception:
            pass

        self.logger.info("HandWave Control stopped")

# ----------------------------------------------------------------------------- 
# ActionExecutor (kept mostly same)
# ----------------------------------------------------------------------------- 
class ActionExecutor:
    def __init__(self):
        self.logger = logging.getLogger('action_executor')
        try:
            import pyautogui
            self.pyautogui = pyautogui
            self.logger.info("PyAutoGUI imported successfully")
        except ImportError:
            self.logger.error("PyAutoGUI not available")
            self.pyautogui = None

    def switch_tab_next(self):
        if self.pyautogui:
            self.pyautogui.hotkey('ctrl', 'tab')
            self.logger.info("Switched to next tab")

    def switch_tab_previous(self):
        if self.pyautogui:
            self.pyautogui.hotkey('ctrl', 'shift', 'tab')
            self.logger.info("Switched to previous tab")

    def switch_application_next(self):
        if self.pyautogui:
            self.pyautogui.hotkey('alt', 'tab')
            self.logger.info("Switched to next application")

    def switch_application_previous(self):
        if self.pyautogui:
            self.pyautogui.hotkey('alt', 'shift', 'tab')
            self.logger.info("Switched to previous application")

    def scroll_up(self):
        if self.pyautogui:
            self.pyautogui.scroll(3)
            self.logger.info("Scrolled up")

    def scroll_down(self):
        if self.pyautogui:
            self.pyautogui.scroll(-3)
            self.logger.info("Scrolled down")

    def close_application(self):
        if self.pyautogui:
            self.pyautogui.hotkey('alt', 'f4')
            self.logger.info("Closed application")

# ----------------------------------------------------------------------------- 
# main entry
# ----------------------------------------------------------------------------- 
def main():
    parser = argparse.ArgumentParser(description='HandWave Control')
    parser.add_argument('--debug', action='store_true', help='Enable debug mode')
    parser.add_argument('--config', type=str, default='config.yaml', help='Config file path')
    args = parser.parse_args()

    app = HandWaveControl(args.config, args.debug)
    try:
        app.start()
    except KeyboardInterrupt:
        print("\nShutting down...")
    finally:
        app.stop()

if __name__ == "__main__":
    main()
