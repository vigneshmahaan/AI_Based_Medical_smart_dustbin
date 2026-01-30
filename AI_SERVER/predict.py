"""
Medical Waste Classification - Prediction Module
=================================================
This module handles image classification inference.

Features:
- Loads pre-trained model from model/model.h5
- Preprocesses images to 224x224
- Returns prediction class name as string
- Used by app.py for Flask inference

Functions:
- load_model(): Load the trained model
- preprocess_image(): Prepare image for prediction
- predict_class(): Classify image and return class name
"""

import os
import cv2
import numpy as np
from tensorflow.keras.models import load_model
from tensorflow.keras.preprocessing.image import img_to_array

# ============================================================================
# CONFIGURATION
# ============================================================================

# Model path
MODEL_PATH = "model/model.h5"

# Image preprocessing
IMAGE_SIZE = 224

# Class names (must match training.py)
CLASS_NAMES = ["medical", "cotton", "bio_degradable", "plastic"]

# ============================================================================
# GLOBAL VARIABLE: Loaded Model
# ============================================================================
# Store model in memory after first load
_model = None

# ============================================================================
# FUNCTION: Load Model
# ============================================================================
def load_trained_model():
    """
    Load the trained model from model/model.h5
    
    The model is loaded only once and cached in memory for faster inference.
    
    Returns:
        model: Loaded Keras model, or None if loading fails
    """
    global _model
    
    # If already loaded, return cached model
    if _model is not None:
        return _model
    
    # Check if model file exists
    if not os.path.exists(MODEL_PATH):
        print(f"[ERROR] Model file not found: {MODEL_PATH}")
        print("[ERROR] Please run train.py first to train the model")
        return None
    
    try:
        print(f"[LOADING] Loading model from {MODEL_PATH}...")
        _model = load_model(MODEL_PATH)
        print("[OK] Model loaded successfully\n")
        return _model
    
    except Exception as e:
        print(f"[ERROR] Failed to load model: {e}")
        return None

# ============================================================================
# FUNCTION: Preprocess Image
# ============================================================================
def preprocess_image(image_path):
    """
    Preprocess image for model prediction.
    
    Process:
    1. Read image using OpenCV
    2. Resize to 224x224 (required for MobileNetV2)
    3. Convert BGR to RGB
    4. Normalize pixel values to [0, 1]
    5. Expand dimensions for batch processing
    
    Args:
        image_path (str): Path to input image file
    
    Returns:
        preprocessed_image (numpy.ndarray): Ready for model prediction, 
                                            or None if preprocessing fails
    """
    try:
        # Read image
        img = cv2.imread(image_path)
        
        if img is None:
            print(f"[ERROR] Failed to read image: {image_path}")
            return None
        
        # Resize to 224x224
        img = cv2.resize(img, (IMAGE_SIZE, IMAGE_SIZE))
        
        # Convert BGR to RGB
        img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        
        # Normalize pixel values to [0, 1]
        img = img.astype('float32') / 255.0
        
        # Expand dimensions for batch: (224, 224, 3) -> (1, 224, 224, 3)
        img = np.expand_dims(img, axis=0)
        
        return img
    
    except Exception as e:
        print(f"[ERROR] Image preprocessing failed: {e}")
        return None

# ============================================================================
# FUNCTION: Predict Class
# ============================================================================
def predict_class(image_path):
    """
    Predict the class of a medical waste image.
    
    Process:
    1. Load the trained model (if not already loaded)
    2. Preprocess the input image
    3. Run inference
    4. Get predicted class and confidence score
    5. Return class name as string
    
    Args:
        image_path (str): Path to input image file
    
    Returns:
        prediction (dict): Dictionary with keys:
            - 'class': Predicted class name (string)
            - 'confidence': Confidence score (0-100)
            - 'success': True if prediction successful, False otherwise
            - 'error': Error message if prediction failed
    """
    
    # Initialize result dictionary
    result = {
        'class': None,
        'confidence': 0.0,
        'success': False,
        'error': None
    }
    
    try:
        # Load model
        model = load_trained_model()
        if model is None:
            result['error'] = "Model not loaded"
            return result
        
        # Preprocess image
        print(f"[PREDICT] Preprocessing image: {image_path}")
        preprocessed_img = preprocess_image(image_path)
        
        if preprocessed_img is None:
            result['error'] = "Image preprocessing failed"
            return result
        
        # Run inference
        print("[PREDICT] Running inference...")
        predictions = model.predict(preprocessed_img, verbose=0)
        
        # Get predicted class
        predicted_class_idx = np.argmax(predictions[0])
        predicted_class_name = CLASS_NAMES[predicted_class_idx]
        confidence_score = float(predictions[0][predicted_class_idx])
        confidence_percent = confidence_score * 100
        
        # Fill result dictionary
        result['class'] = predicted_class_name
        result['confidence'] = confidence_percent
        result['success'] = True
        
        print(f"[PREDICT] Predicted class: {predicted_class_name}")
        print(f"[PREDICT] Confidence: {confidence_percent:.2f}%\n")
        
        return result
    
    except Exception as e:
        result['error'] = str(e)
        print(f"[ERROR] Prediction failed: {e}")
        return result

# ============================================================================
# FUNCTION: Preprocess Frame
# ============================================================================
def preprocess_frame(frame):
    """
    Preprocess raw OpenCV frame for model prediction.
    """
    try:
        # Resize to 224x224
        img = cv2.resize(frame, (IMAGE_SIZE, IMAGE_SIZE))
        
        # Convert BGR to RGB
        img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        
        # Normalize pixel values to [0, 1]
        img = img.astype('float32') / 255.0
        
        # Expand dimensions for batch: (224, 224, 3) -> (1, 224, 224, 3)
        img = np.expand_dims(img, axis=0)
        
        return img
    
    except Exception as e:
        print(f"[ERROR] Frame preprocessing failed: {e}")
        return None

# ============================================================================
# FUNCTION: Predict Frame
# ============================================================================
def predict_frame(frame):
    """
    Predict the class of a raw OpenCV frame.
    """
    result = {
        'class': None,
        'confidence': 0.0,
        'success': False,
        'error': None
    }
    
    try:
        # Load model
        model = load_trained_model()
        if model is None:
            result['error'] = "Model not loaded"
            return result
        
        # Preprocess frame
        preprocessed_img = preprocess_frame(frame)
        
        if preprocessed_img is None:
            result['error'] = "Frame preprocessing failed"
            return result
        
        # Run inference
        predictions = model.predict(preprocessed_img, verbose=0)
        
        # Get predicted class
        predicted_class_idx = np.argmax(predictions[0])
        predicted_class_name = CLASS_NAMES[predicted_class_idx]
        confidence_score = float(predictions[0][predicted_class_idx])
        confidence_percent = confidence_score * 100
        
        # Fill result dictionary
        result['class'] = predicted_class_name
        result['confidence'] = confidence_percent
        result['success'] = True
        
        return result
    
    except Exception as e:
        result['error'] = str(e)
        return result

# ============================================================================
# FUNCTION: Get All Class Names
# ============================================================================
def get_class_names():
    """
    Get list of all class names.
    
    Returns:
        class_names (list): List of class names
    """
    return CLASS_NAMES

# ============================================================================
# FUNCTION: Get Model Info
# ============================================================================
def get_model_info():
    """
    Get information about the loaded model.
    
    Returns:
        info (dict): Dictionary with model information
    """
    model = load_trained_model()
    
    if model is None:
        return {
            'loaded': False,
            'classes': CLASS_NAMES,
            'num_classes': len(CLASS_NAMES)
        }
    
    return {
        'loaded': True,
        'classes': CLASS_NAMES,
        'num_classes': len(CLASS_NAMES),
        'image_size': IMAGE_SIZE,
        'model_path': MODEL_PATH
    }

# ============================================================================
# MAIN (for testing)
# ============================================================================
if __name__ == "__main__":
    print("="*70)
    print("MEDICAL WASTE CLASSIFICATION - PREDICTION TEST")
    print("="*70)
    print()
    
    # Print model info
    info = get_model_info()
    print(f"[INFO] Model loaded: {info['loaded']}")
    print(f"[INFO] Classes: {', '.join(info['classes'])}")
    print()
    
    # Test prediction (if test image provided)
    test_image = "test_image.jpg"
    
    if os.path.exists(test_image):
        print(f"[TEST] Testing with: {test_image}")
        result = predict_class(test_image)
        
        if result['success']:
            print(f"[RESULT] Class: {result['class']}")
            print(f"[RESULT] Confidence: {result['confidence']:.2f}%")
        else:
            print(f"[ERROR] {result['error']}")
    else:
        print(f"[INFO] No test image found at {test_image}")
        print("[INFO] To test prediction, place an image at: test_image.jpg")
    
    print()
