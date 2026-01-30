"""
Medical Waste Classification - Training Script
================================================
This script trains a medical waste classifier using transfer learning.

Features:
- Uses MobileNetV2 pre-trained on ImageNet
- Fine-tunes only the classifier layers
- Saves the trained model to model/model.h5
- Loads images from dataset/ folder
- Resizes all images to 224x224

Dataset Structure:
    dataset/
    ├── cotton/
    ├── needle/
    ├── syringe/
    └── bandage/

Training happens ONLY ONCE. Use this script to train the model, then use
predict.py for inference in the Flask server.

Usage: python train.py
"""

import os
import numpy as np
from pathlib import Path

# TensorFlow and Keras imports
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers
from tensorflow.keras.preprocessing.image import ImageDataGenerator
from tensorflow.keras.applications import MobileNetV2
from tensorflow.keras.optimizers import Adam
from tensorflow.keras.callbacks import EarlyStopping, ModelCheckpoint

# ============================================================================
# CONFIGURATION
# ============================================================================

# Dataset paths
DATASET_DIR = "dataset"
MODEL_SAVE_PATH = "model/model.h5"

# Image preprocessing
IMAGE_SIZE = 224
BATCH_SIZE = 32
EPOCHS = 20

# Class names
CLASS_NAMES = ["medical", "cotton", "bio_degradable", "plastic"]
NUM_CLASSES = len(CLASS_NAMES)

# Training parameters
LEARNING_RATE = 0.001
VALIDATION_SPLIT = 0.2

# ============================================================================
# FUNCTION: Check Dataset
# ============================================================================
def check_dataset():
    """
    Verify that the dataset folder structure exists and contains images.
    Print summary of dataset contents.
    """
    print("\n" + "="*70)
    print("CHECKING DATASET")
    print("="*70)
    
    for class_name in CLASS_NAMES:
        class_path = os.path.join(DATASET_DIR, class_name)
        
        if not os.path.exists(class_path):
            print(f"[ERROR] Missing folder: {class_path}")
            return False
        
        # Count images
        image_files = [f for f in os.listdir(class_path) 
                      if f.lower().endswith(('.png', '.jpg', '.jpeg', '.bmp'))]
        
        print(f"[{class_name.upper()}] Found {len(image_files)} images")
        
        if len(image_files) == 0:
            print(f"[WARNING] No images found in {class_path}")
            return False
    
    print("[OK] Dataset structure verified\n")
    return True

# ============================================================================
# FUNCTION: Create Data Generators
# ============================================================================
def create_data_generators():
    """
    Create training and validation data generators with image augmentation.
    Loads images from dataset folder and resizes to 224x224.
    
    Returns:
        train_generator: Training data generator
        validation_generator: Validation data generator
    """
    print("="*70)
    print("CREATING DATA GENERATORS")
    print("="*70)
    
    # Data augmentation for training set
    train_datagen = ImageDataGenerator(
        rescale=1.0/255.0,
        rotation_range=20,
        width_shift_range=0.2,
        height_shift_range=0.2,
        shear_range=0.2,
        zoom_range=0.2,
        horizontal_flip=True,
        fill_mode='nearest',
        validation_split=VALIDATION_SPLIT
    )
    
    # Load training images
    print(f"[LOADING] Loading images from {DATASET_DIR}...")
    train_generator = train_datagen.flow_from_directory(
        DATASET_DIR,
        target_size=(IMAGE_SIZE, IMAGE_SIZE),
        batch_size=BATCH_SIZE,
        class_mode='categorical',
        subset='training',
        classes=CLASS_NAMES
    )
    
    # Load validation images
    validation_generator = train_datagen.flow_from_directory(
        DATASET_DIR,
        target_size=(IMAGE_SIZE, IMAGE_SIZE),
        batch_size=BATCH_SIZE,
        class_mode='categorical',
        subset='validation',
        classes=CLASS_NAMES
    )
    
    print(f"[TRAINING] {train_generator.samples} training images")
    print(f"[VALIDATION] {validation_generator.samples} validation images")
    print("[OK] Data generators created\n")
    
    return train_generator, validation_generator

# ============================================================================
# FUNCTION: Create Model using Transfer Learning
# ============================================================================
def create_model():
    """
    Create a classification model using MobileNetV2 transfer learning.
    
    Architecture:
    - Load pre-trained MobileNetV2 (trained on ImageNet)
    - Freeze base model weights
    - Add custom classifier head (Dense layers)
    - Only train the classifier head
    
    Returns:
        model: Keras model ready for training
    """
    print("="*70)
    print("CREATING TRANSFER LEARNING MODEL")
    print("="*70)
    
    # Load pre-trained MobileNetV2
    print("[LOADING] Loading MobileNetV2 pre-trained weights...")
    base_model = MobileNetV2(
        input_shape=(IMAGE_SIZE, IMAGE_SIZE, 3),
        include_top=False,  # Don't load classification head
        weights='imagenet'
    )
    
    # Freeze base model weights (don't train pre-trained layers)
    print("[FREEZING] Freezing base model weights...")
    base_model.trainable = False
    
    # Create new model with custom classification head
    print("[BUILDING] Building custom classification layers...")
    model = keras.Sequential([
        # Input layer
        keras.Input(shape=(IMAGE_SIZE, IMAGE_SIZE, 3)),
        
        # Pre-trained base model
        base_model,
        
        # Global average pooling
        layers.GlobalAveragePooling2D(),
        
        # Dropout for regularization
        layers.Dropout(0.5),
        
        # Dense layer for feature extraction
        layers.Dense(256, activation='relu'),
        layers.BatchNormalization(),
        layers.Dropout(0.3),
        
        # Dense layer for feature extraction
        layers.Dense(128, activation='relu'),
        layers.BatchNormalization(),
        layers.Dropout(0.2),
        
        # Output classification layer
        layers.Dense(NUM_CLASSES, activation='softmax')
    ])
    
    # Compile model
    print("[COMPILING] Compiling model...")
    model.compile(
        optimizer=Adam(learning_rate=LEARNING_RATE),
        loss='categorical_crossentropy',
        metrics=['accuracy']
    )
    
    print("[OK] Model created\n")
    return model

# ============================================================================
# FUNCTION: Train Model
# ============================================================================
def train_model(model, train_generator, validation_generator):
    """
    Train the model on the training dataset.
    Uses early stopping to prevent overfitting.
    
    Args:
        model: Keras model
        train_generator: Training data generator
        validation_generator: Validation data generator
    
    Returns:
        history: Training history
    """
    print("="*70)
    print("TRAINING MODEL")
    print("="*70)
    print(f"[CONFIG] Epochs: {EPOCHS}")
    print(f"[CONFIG] Batch Size: {BATCH_SIZE}")
    print(f"[CONFIG] Learning Rate: {LEARNING_RATE}\n")
    
    # Callbacks
    early_stop = EarlyStopping(
        monitor='val_loss',
        patience=5,
        restore_best_weights=True,
        verbose=1
    )
    
    checkpoint = ModelCheckpoint(
        MODEL_SAVE_PATH,
        monitor='val_accuracy',
        save_best_only=True,
        verbose=1
    )
    
    # Train model
    print("[STARTING] Training started...\n")
    history = model.fit(
        train_generator,
        epochs=EPOCHS,
        validation_data=validation_generator,
        callbacks=[early_stop, checkpoint],
        verbose=1
    )
    
    return history

# ============================================================================
# FUNCTION: Evaluate Model
# ============================================================================
def evaluate_model(model, validation_generator):
    """
    Evaluate model performance on validation set.
    
    Args:
        model: Keras model
        validation_generator: Validation data generator
    """
    print("\n" + "="*70)
    print("EVALUATING MODEL")
    print("="*70)
    
    loss, accuracy = model.evaluate(validation_generator, verbose=1)
    
    print(f"\n[RESULTS] Validation Loss: {loss:.4f}")
    print(f"[RESULTS] Validation Accuracy: {accuracy:.4f}")
    print(f"[RESULTS] Accuracy Percentage: {accuracy*100:.2f}%\n")

# ============================================================================
# MAIN EXECUTION
# ============================================================================
if __name__ == "__main__":
    print("\n")
    print("╔" + "="*68 + "╗")
    print("║" + " "*15 + "MEDICAL WASTE CLASSIFICATION TRAINER" + " "*17 + "║")
    print("╚" + "="*68 + "╝")
    
    # Step 1: Check dataset
    if not check_dataset():
        print("[ERROR] Dataset check failed. Please prepare the dataset folder.")
        exit(1)
    
    # Step 2: Create data generators
    train_gen, val_gen = create_data_generators()
    
    # Step 3: Create model
    model = create_model()
    print("Model Summary:")
    model.summary()
    
    # Step 4: Train model
    history = train_model(model, train_gen, val_gen)
    
    # Step 5: Evaluate model
    evaluate_model(model, val_gen)
    
    # Step 6: Save model
    print("="*70)
    print("SAVING MODEL")
    print("="*70)
    print(f"[SAVING] Model saved to: {MODEL_SAVE_PATH}")
    print("[OK] Training complete!\n")
    
    print("Next Steps:")
    print("1. Run the Flask server: python app.py")
    print("2. Upload images from ESP32-CAM to http://localhost:5000/upload")
    print("3. Results will be sent to ESP8266 NodeMCU\n")
