#!/usr/bin/env python3
"""
Script 2: Test Classification Model with CSI Camera
Tests ONNX model with onnxruntime (Raspberry Pi compatible)
"""

import onnxruntime as ort
import numpy as np
from picamera2 import Picamera2
import cv2
import sys
import os
import time

print("=" * 60)
print("Testing Solar Panel Classification Model")
print("=" * 60)

# Model path
MODEL_PATH = "/home/pi/solar classifire/solar_panel_classifier.onnx"

# Check if model exists
print(f"\n📁 Checking model file...")
if not os.path.exists(MODEL_PATH):
    print(f"❌ ERROR: Model not found at: {MODEL_PATH}")
    print("\nPlease verify the path is correct.")
    sys.exit(1)

print(f"✅ Model file found!")

# Load model
print(f"\n🤖 Loading model...")
try:
    session = ort.InferenceSession(MODEL_PATH, providers=['CPUExecutionProvider'])
    print("✅ Model loaded successfully!")
except Exception as e:
    print(f"❌ ERROR loading model: {e}")
    sys.exit(1)

# Get input details
input_name = session.get_inputs()[0].name
input_shape = session.get_inputs()[0].shape

# Print model info
print(f"\n📊 Model Information:")
print(f"   Input name: {input_name}")
print(f"   Input shape: {input_shape}")
print(f"   Classes: ['clean', 'dusty']")

# Initialize camera
print("\n📹 Initializing CSI camera...")
try:
    picam2 = Picamera2()
    camera_config = picam2.create_still_configuration()
    picam2.configure(camera_config)
    picam2.start()
    print("✅ Camera initialized!")
    
    # Wait for camera to stabilize
    time.sleep(2)
    
except Exception as e:
    print(f"❌ ERROR: Could not initialize camera: {e}")
    sys.exit(1)

# Capture frame
print("\n📸 Capturing image...")
try:
    frame = picam2.capture_array()
    print(f"✅ Image captured! Shape: {frame.shape}")
    
except Exception as e:
    print(f"❌ ERROR: Could not capture image: {e}")
    picam2.stop()
    sys.exit(1)

# Stop camera
picam2.stop()

# Preprocess image
print("\n🔄 Preprocessing image...")
try:
    # Resize to 224x224
    img = cv2.resize(frame, (224, 224))
    # Convert color space
    img = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
    img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    # Normalize to 0-1
    img = img.astype(np.float32) / 255.0
    # Transpose to NCHW format
    img = np.transpose(img, (2, 0, 1))
    # Add batch dimension
    img = np.expand_dims(img, axis=0)
    print(f"✅ Preprocessed! Shape: {img.shape}")
    
except Exception as e:
    print(f"❌ ERROR preprocessing: {e}")
    sys.exit(1)

# Run prediction
print("\n🔍 Running classification...")
try:
    outputs = session.run(None, {input_name: img})
    predictions = outputs[0][0]
    
    # Get class with highest probability
    class_idx = np.argmax(predictions)
    confidence = predictions[class_idx]
    
    # Class names
    classes = ['clean', 'dusty']
    pred_class = classes[class_idx]
    
    print("\n" + "=" * 60)
    print("🎯 PREDICTION RESULT:")
    print("=" * 60)
    print(f"   Classification: {pred_class.upper()}")
    print(f"   Confidence: {confidence:.1%}")
    print("=" * 60)
    
    if pred_class == "dusty":
        print("\n🧹 Panel is DUSTY - Cleaning would be triggered!")
    else:
        print("\n✨ Panel is CLEAN - No cleaning needed!")
    
except Exception as e:
    print(f"❌ ERROR during prediction: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("\n" + "=" * 60)
print("✅ Model test complete!")
print("=" * 60)
