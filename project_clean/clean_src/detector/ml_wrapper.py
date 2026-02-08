
"""
ML-based gesture detection wrapper for trained models.
"""

import numpy as np
import joblib
import logging
from typing import Optional, Dict, Any, Tuple
import os
import glob
from pathlib import Path

class MLWrapper:
    """
    Wrapper for ML-based gesture detection using trained models.
    """
    
    def __init__(self, model_path: str, config: Dict[str, Any]):
        """
        Initialize ML wrapper with trained model.
        
        Args:
            model_path: Path to the trained model file
            config: Configuration dictionary
        """
        self.model_path = model_path
        self.config = config
        self.logger = logging.getLogger('ml_wrapper')
        
        self.model = None
        self.feature_scaler = None
        self.label_encoder = None
        self.confidence_threshold = config.get('ml', {}).get('confidence_threshold', 0.7)
        
        self._load_model()
    
    def _find_newest_model(self, model_dir: str = "models", pattern: str = "*.joblib") -> Optional[str]:
        """CURSOR-PATCH: Find newest model file in directory."""
        if not os.path.exists(model_dir):
            return None
        
        # Find all matching model files
        model_files = glob.glob(os.path.join(model_dir, pattern))
        if not model_files:
            return None
        
        # Sort by modification time (newest first)
        model_files.sort(key=os.path.getmtime, reverse=True)
        return model_files[0]
    
    def _resolve_model_path(self) -> Optional[str]:
        """CURSOR-PATCH: Resolve model path with auto-detection fallback."""
        # If explicit path provided and exists, use it
        if self.model_path and os.path.exists(self.model_path):
            self.logger.info(f"Using configured model path: {self.model_path}")
            return self.model_path
        
        # Try to find newest model in models/ directory
        model_dir = os.path.dirname(self.model_path) if self.model_path else "models"
        if not os.path.isabs(model_dir):
            # Relative path - use models/ from project root
            model_dir = "models"
        
        newest_joblib = self._find_newest_model(model_dir, "*.joblib")
        if newest_joblib:
            self.logger.info(f"Auto-detected newest model: {newest_joblib}")
            return newest_joblib
        
        # Try TFLite as fallback
        newest_tflite = self._find_newest_model(model_dir, "*.tflite")
        if newest_tflite:
            self.logger.warning(f"Found TFLite model but TFLite loading not implemented: {newest_tflite}")
            self.logger.warning("Please use .joblib format or implement TFLite loader")
        
        return None
    
    def _load_model(self):
        """Load the trained model and associated components."""
        try:
            # CURSOR-PATCH: Auto-detect model if configured path doesn't exist
            resolved_path = self._resolve_model_path()
            if not resolved_path:
                if self.model_path:
                    self.logger.error(f"Model file not found: {self.model_path}")
                    self.logger.error(f"Checked path: {os.path.abspath(self.model_path)}")
                else:
                    self.logger.error("No model path configured")
                
                # Provide helpful error message
                self.logger.error("=" * 50)
                self.logger.error("No ML model found. To train a model:")
                self.logger.error("  1. Run: python run_training.py")
                self.logger.error("  2. Or: python tools/train_model.py --data models/dataset.csv")
                self.logger.error("  3. Then set 'use_ml: true' in config.yaml")
                self.logger.error("=" * 50)
                return
            
            # Update model path to resolved path
            self.model_path = resolved_path
            
            # Load model data (assuming it's saved as a dictionary with model, scaler, encoder)
            model_data = joblib.load(self.model_path)
            
            if isinstance(model_data, dict):
                self.model = model_data.get('model')
                self.feature_scaler = model_data.get('scaler')
                self.label_encoder = model_data.get('encoder')
            else:
                # Assume it's just the model
                self.model = model_data
            
            # CURSOR-PATCH: Log model loading details
            model_type = type(self.model).__name__ if self.model else "Unknown"
            self.logger.info("=" * 50)
            self.logger.info(f"ML Model Loaded Successfully:")
            self.logger.info(f"  Path: {os.path.abspath(self.model_path)}")
            self.logger.info(f"  Type: {model_type}")
            self.logger.info(f"  Scaler: {'Available' if self.feature_scaler else 'None'}")
            self.logger.info(f"  Encoder: {'Available' if self.label_encoder else 'None'}")
            self.logger.info("=" * 50)
            
        except Exception as e:
            self.logger.error(f"Failed to load ML model: {e}", exc_info=True)
            self.model = None
    
    def predict_gesture(self, landmarks: np.ndarray) -> Tuple[Optional[str], float]:
        """
        Predict gesture from landmarks using ML model.
        
        Args:
            landmarks: Flattened landmarks array (63 features)
            
        Returns:
            Tuple of (gesture_name, confidence)
        """
        if self.model is None:
            return None, 0.0
        
        try:
            # Ensure landmarks are in correct format
            if landmarks.shape[0] != 63:
                self.logger.warning(f"Expected 63 features, got {landmarks.shape[0]}")
                return None, 0.0
            
            # Reshape for single sample
            X = landmarks.reshape(1, -1)
            
            # Scale features if scaler is available
            if self.feature_scaler is not None:
                X = self.feature_scaler.transform(X)
            
            # Predict
            if hasattr(self.model, 'predict_proba'):
                # Get prediction probabilities
                probabilities = self.model.predict_proba(X)[0]
                max_prob_idx = np.argmax(probabilities)
                confidence = probabilities[max_prob_idx]
                
                # Check confidence threshold
                if confidence < self.confidence_threshold:
                    return None, confidence
                
                # Get predicted class
                predicted_class = self.model.classes_[max_prob_idx]
                
            else:
                # For models without predict_proba
                predicted_class = self.model.predict(X)[0]
                confidence = 1.0  # Assume high confidence if no probabilities
            
            # Decode label if encoder is available
            if self.label_encoder is not None:
                gesture_name = self.label_encoder.inverse_transform([predicted_class])[0]
            else:
                gesture_name = str(predicted_class)
            
            return gesture_name, confidence
            
        except Exception as e:
            self.logger.error(f"ML prediction failed: {e}")
            return None, 0.0
    
    def is_available(self) -> bool:
        """Check if ML model is available and loaded."""
        return self.model is not None
    
    def get_model_info(self) -> Dict[str, Any]:
        """Get information about the loaded model."""
        if self.model is None:
            return {'status': 'not_loaded'}
        
        info = {
            'status': 'loaded',
            'model_type': type(self.model).__name__,
            'confidence_threshold': self.confidence_threshold
        }
        
        if hasattr(self.model, 'n_features_in_'):
            info['n_features'] = self.model.n_features_in_
        
        if hasattr(self.model, 'classes_'):
            info['classes'] = list(self.model.classes_)
        
        return info
