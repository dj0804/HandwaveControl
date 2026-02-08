# CURSOR-PATCH: Simple test script to verify model loading without full app dependencies
"""Test model loading logic without requiring mediapipe/opencv."""

import sys
import os
sys.path.insert(0, '.')

import glob
# CURSOR-PATCH: Import directly to avoid mediapipe dependency
import importlib.util
spec = importlib.util.spec_from_file_location("ml_wrapper", "detector/ml_wrapper.py")
ml_wrapper_module = importlib.util.module_from_spec(spec)
sys.modules["ml_wrapper"] = ml_wrapper_module
spec.loader.exec_module(ml_wrapper_module)
MLWrapper = ml_wrapper_module.MLWrapper

def test_model_loading():
    """Test that model loader can find and load models."""
    print("Testing model auto-detection...")
    
    # Test finding newest model
    model_files = glob.glob('models/*.joblib')
    if model_files:
        model_files.sort(key=os.path.getmtime, reverse=True)
        newest = model_files[0]
        print(f"[OK] Found newest model: {newest}")
        
        # Test loading
        try:
            config = {'ml': {'confidence_threshold': 0.7}}
            wrapper = MLWrapper(newest, config)
            if wrapper.is_available():
                print(f"[OK] Model loaded successfully")
                info = wrapper.get_model_info()
                print(f"  Model type: {info.get('model_type', 'unknown')}")
                print(f"  Status: {info.get('status', 'unknown')}")
                return True
            else:
                print("[FAIL] Model failed to load")
                return False
        except Exception as e:
            print(f"[FAIL] Error loading model: {e}")
            return False
    else:
        print("[FAIL] No models found in models/")
        return False

if __name__ == "__main__":
    success = test_model_loading()
    sys.exit(0 if success else 1)

