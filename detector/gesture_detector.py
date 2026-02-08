"""
Core gesture detection logic using MediaPipe hands and rule-based heuristics.
"""

import cv2
import mediapipe as mp
import numpy as np
import time
import logging
from typing import List, Tuple, Optional, Dict, Any
from collections import deque
import yaml

class GestureDetector:
    """
    Main gesture detector using MediaPipe hands and rule-based detection.
    """
    
    def __init__(self, config_path: str = "config.yaml"):
        """Initialize the gesture detector with configuration."""
        self.config = self._load_config(config_path)
        self.logger = self._setup_logging()
        
        # MediaPipe setup
        self.mp_hands = mp.solutions.hands
        self.mp_drawing = mp.solutions.drawing_utils
        mediapipe_config = self.config.get('mediapipe', {})
        self.hands = self.mp_hands.Hands(
            max_num_hands=mediapipe_config.get('max_num_hands', 1),
            min_detection_confidence=mediapipe_config.get('min_detection_confidence', 0.6),
            min_tracking_confidence=mediapipe_config.get('min_tracking_confidence', 0.6)
        )
        
        # State tracking
        self.detection_enabled = False
        self.last_action_time = {}
        self.position_buffer = deque(maxlen=self.config['gestures']['buffer_size'])
        self.velocity_buffer = deque(maxlen=self.config['gestures']['buffer_size'])
        
        # ML Support
        self.ml_wrapper = None
        
        # Calibration data
        self.calibrated = False
        self.calibration_data = {}
        
        self.logger.info("GestureDetector initialized")
    
    def set_ml_wrapper(self, ml_wrapper):
        """Set the ML wrapper instance."""
        self.ml_wrapper = ml_wrapper
        self.logger.info("ML wrapper linked to detector")

    def _load_config(self, config_path: str) -> Dict[str, Any]:
        """Load configuration from YAML file."""
        try:
            with open(config_path, 'r') as f:
                return yaml.safe_load(f)
        except FileNotFoundError:
            self.logger.warning(f"Config file {config_path} not found, using defaults")
            return self._get_default_config()
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Return default configuration if config file is missing."""
        return {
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
            'cooldowns': {
                'swipe': 0.8,
                'fist': 1.0,
                'wave': 1.5
            },
            'mediapipe': {
                'max_num_hands': 1,
                'min_detection_confidence': 0.6,
                'min_tracking_confidence': 0.6
            },
            'ml': {
                'use_ml': False,
                'confidence_threshold': 0.7
            }
        }
    
    def _setup_logging(self) -> logging.Logger:
        """Setup logging configuration."""
        logger = logging.getLogger('gesture_detector')
        logger.setLevel(getattr(logging, self.config.get('logging', {}).get('level', 'INFO')))
        
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
            handler.setFormatter(formatter)
            logger.addHandler(handler)
        
        return logger
    
    def toggle_detection(self) -> bool:
        """Toggle gesture detection on/off."""
        self.detection_enabled = not self.detection_enabled
        self.logger.info(f"Detection {'enabled' if self.detection_enabled else 'disabled'}")
        return self.detection_enabled
    
    def is_detection_enabled(self) -> bool:
        """Check if detection is currently enabled."""
        return self.detection_enabled
    
    def process_frame(self, frame: np.ndarray) -> Tuple[Optional[str], Dict[str, Any]]:
        """
        Process a single frame and return detected gesture.
        
        Args:
            frame: Input frame from camera
            
        Returns:
            Tuple of (gesture_name, gesture_data)
        """
        if not self.detection_enabled:
            return None, {}
        
        # Convert BGR to RGB
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # Process with MediaPipe
        results = self.hands.process(rgb_frame)
        
        if not results.multi_hand_landmarks:
            return None, {}
        
        # Get landmarks for the first (and only) hand
        landmarks = results.multi_hand_landmarks[0]
        landmarks_array = np.array([[lm.x, lm.y, lm.z] for lm in landmarks.landmark])
        
        # Update position buffer
        current_time = time.time()
        self.position_buffer.append((current_time, landmarks_array))
        
        # Calculate velocities if we have enough frames
        if len(self.position_buffer) >= 2:
            velocity = self._calculate_velocity()
            self.velocity_buffer.append((current_time, velocity))
        
        # Initialize gesture data with landmarks
        gesture_data = {'landmarks': landmarks_array, 'landmarks_mp': landmarks}

        # Try ML detection first if enabled
        gesture = None
        if self.config.get('ml', {}).get('use_ml', False) and self.ml_wrapper and self.ml_wrapper.is_available():
            ml_landmarks = self.get_landmarks_for_ml()
            if ml_landmarks is not None:
                predicted_gesture, confidence = self.ml_wrapper.predict_gesture(ml_landmarks)
                gesture_data['confidence'] = confidence
                
                if predicted_gesture and predicted_gesture != 'none':
                    if self._check_cooldown(predicted_gesture):
                        gesture = predicted_gesture
                        self.logger.info(f"ML Detected: {gesture} ({confidence:.2f})")
        
        # Fallback to rule-based detection if ML didn't return a gesture
        if not gesture:
            gesture, rule_data = self._detect_gestures(landmarks_array)
            if gesture:
                gesture_data.update(rule_data)
                gesture_data['confidence'] = 1.0 # Rule based is "certain" in this context
        
        return gesture, gesture_data
    
    def _calculate_velocity(self) -> np.ndarray:
        """Calculate velocity from position buffer."""
        if len(self.position_buffer) < 2:
            return np.array([0, 0])
        
        # Get first and last positions
        first_time, first_pos = self.position_buffer[0]
        last_time, last_pos = self.position_buffer[-1]
        
        dt = last_time - first_time
        if dt == 0:
            return np.array([0, 0])
        
        # Calculate velocity for wrist (landmark 0)
        wrist_velocity = (last_pos[0] - first_pos[0]) / dt
        return wrist_velocity[:2]  # Only x, y components
    
    def _detect_gestures(self, landmarks: np.ndarray) -> Tuple[Optional[str], Dict[str, Any]]:
        """Detect gestures from landmarks."""
        gesture_data = {'landmarks': landmarks}  # Keep numpy array for processing
        
        # Check for waving (toggle detection)
        if self._detect_waving():
            if self._check_cooldown('wave'):
                return 'wave', gesture_data
        
        # Check for fist (close application)
        if self._detect_fist(landmarks):
            if self._check_cooldown('fist'):
                return 'fist', gesture_data
        
        # Check for swipes
        swipe_gesture = self._detect_swipe(landmarks)
        if swipe_gesture:
            if self._check_cooldown('swipe'):
                return swipe_gesture, gesture_data
        
        return None, gesture_data
    
    def _detect_waving(self) -> bool:
        """Detect waving motion (left-right-left pattern)."""
        if len(self.velocity_buffer) < self.config['gestures']['wave_sign_changes']:
            return False
        
        velocities = [v[1][0] for v in self.velocity_buffer]  # x-velocities
        threshold = self.config['gestures']['wave_velocity_threshold']
        
        # Check for sign changes
        sign_changes = 0
        for i in range(1, len(velocities)):
            if abs(velocities[i]) > threshold and abs(velocities[i-1]) > threshold:
                if (velocities[i] > 0) != (velocities[i-1] > 0):
                    sign_changes += 1
        
        return sign_changes >= self.config['gestures']['wave_sign_changes']
    
    def _detect_fist(self, landmarks: np.ndarray) -> bool:
        """Detect closed fist."""
        # Calculate palm center (average of palm landmarks)
        palm_landmarks = [0, 5, 9, 13, 17]  # wrist and base of fingers
        palm_center = np.mean(landmarks[palm_landmarks], axis=0)
        
        # Calculate distances from fingertips to palm center
        fingertip_indices = [4, 8, 12, 16, 20]  # thumb, index, middle, ring, pinky tips
        distances = []
        
        for idx in fingertip_indices:
            dist = np.linalg.norm(landmarks[idx] - palm_center)
            distances.append(dist)
        
        avg_distance = np.mean(distances)
        threshold = self.config['gestures']['fist_threshold']
        
        return avg_distance < threshold
    
    def _detect_swipe(self, landmarks: np.ndarray) -> Optional[str]:
        """Detect swipe gestures (1-finger or 2-finger)."""
        if len(self.velocity_buffer) < 2:
            return None
        
        # Get recent velocity (normalized, 0-1 range)
        recent_velocity = self.velocity_buffer[-1][1]
        vx, vy = recent_velocity
        
        # Get thresholds (also normalized, 0-1 range from config)
        horizontal_threshold = self.config['gestures']['horizontal_velocity_threshold']
        vertical_threshold = self.config['gestures']['vertical_velocity_threshold']
        dominance_ratio = self.config['gestures']['horizontal_dominance_ratio']
        
        # Compare normalized velocities against normalized thresholds
        # Note: Config thresholds are in normalized coordinates (0-1), not pixels
        if abs(vx) > horizontal_threshold and abs(vx) > dominance_ratio * abs(vy):
            # Determine finger count
            finger_count = self._count_extended_fingers(landmarks)
            
            if finger_count == 1:
                return 'swipe_right' if vx > 0 else 'swipe_left'
            elif finger_count == 2:
                return 'two_finger_swipe_right' if vx > 0 else 'two_finger_swipe_left'
        
        # Check for vertical swipe
        elif abs(vy) > vertical_threshold and abs(vy) > dominance_ratio * abs(vx):
            finger_count = self._count_extended_fingers(landmarks)
            
            if finger_count == 1:
                return 'swipe_up' if vy < 0 else 'swipe_down'
        
        return None
    
    def _count_extended_fingers(self, landmarks: np.ndarray) -> int:
        """Count the number of extended fingers."""
        extended_count = 0
        
        # Check each finger
        finger_tips = [4, 8, 12, 16, 20]  # thumb, index, middle, ring, pinky
        finger_pips = [3, 6, 10, 14, 18]  # PIP joints
        
        for tip_idx, pip_idx in zip(finger_tips, finger_pips):
            if self._is_finger_extended(landmarks, tip_idx, pip_idx):
                extended_count += 1
        
        return extended_count
    
    def _is_finger_extended(self, landmarks: np.ndarray, tip_idx: int, pip_idx: int) -> bool:
        """Check if a specific finger is extended."""
        tip = landmarks[tip_idx]
        pip = landmarks[pip_idx]
        
        # Calculate distance from tip to pip
        distance = np.linalg.norm(tip - pip)
        
        # Use threshold from config
        threshold = self.config['gestures']['finger_extension_threshold']
        
        return distance > threshold
    
    def _check_cooldown(self, action_type: str) -> bool:
        """Check if enough time has passed since last action of this type."""
        current_time = time.time()
        cooldown = self.config['cooldowns'].get(action_type, 1.0)
        
        if action_type not in self.last_action_time:
            self.last_action_time[action_type] = 0
        
        if current_time - self.last_action_time[action_type] >= cooldown:
            self.last_action_time[action_type] = current_time
            return True
        
        return False
    
    def get_landmarks_for_ml(self) -> Optional[np.ndarray]:
        """Get current landmarks in format suitable for ML model."""
        if not self.position_buffer:
            return None
        
        # Get most recent landmarks
        _, landmarks = self.position_buffer[-1]
        
        # Flatten to 63 features (21 landmarks * 3 coordinates)
        return landmarks.flatten()
    
    def calibrate(self, duration: int = 15) -> Dict[str, Any]:
        """
        Run calibration to determine user-specific thresholds.
        
        Args:
            duration: Calibration duration in seconds
            
        Returns:
            Calibration data dictionary
        """
        self.logger.info(f"Starting calibration for {duration} seconds...")
        
        calibration_data = {
            'velocities': [],
            'finger_distances': [],
            'palm_sizes': []
        }
        
        start_time = time.time()
        
        # This would be called from the main loop during calibration
        # For now, return placeholder data
        self.calibrated = True
        self.calibration_data = calibration_data
        
        self.logger.info("Calibration completed")
        return calibration_data
    
    def update_config(self, new_config: Dict[str, Any]):
        """Update configuration with new values."""
        self.config.update(new_config)
        self.logger.info("Configuration updated")
    
    def cleanup(self):
        """Cleanup resources."""
        if hasattr(self, 'hands'):
            self.hands.close()
        self.logger.info("GestureDetector cleaned up")
