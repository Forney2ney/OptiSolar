#!/usr/bin/env python3
"""
Test ONNX model with onnxruntime directly
"""

import onnxruntime as ort
import numpy as np
from picamera2 import Picamera2
import cv2
import time

print("=" * 60)
print("Testing ONNX Model with ONNXRuntime")
print("=" * 60)

MODEL_PATH = "/home/pi/solar classifire/solar_panel_classifier.onnx"

# Load ONNX model
print("\n🤖 Loading ONNX model...")
try:
    session = ort.InferenceSession(MODEL_PATH, providers=['CPUExecutionProvider'])
    print("✅ Model loaded!")
except Exception as e:
    print(f"❌ Error loading model: {e}")
    exit(1)

# Get input details
input_name = session.get_inputs()[0].name
input_shape = session.get_inputs()[0].shape
print(f"\n📊 Model expects input: {input_name}, shape: {input_shape}")

# Initialize camera
print("\n📹 Initializing camera...")
picam2 = Picamera2()
config = picam2.create_still_configuration()
picam2.configure(config)
picam2.start()
time.sleep(2)

# Capture image
print("\n📸 Capturing image...")
frame = picam2.capture_array()
print(f"   Captured shape: {frame.shape}")

# Preprocess image
print("\n🔄 Preprocessing...")
# Resize to 224x224
img = cv2.resize(frame, (224, 224))
# Convert RGB to BGR if needed, then back to RGB (OpenCV uses BGR)
img = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
# Normalize to 0-1
img = img.astype(np.float32) / 255.0
# Transpose to NCHW format (batch, channels, height, width)
img = np.transpose(img, (2, 0, 1))
# Add batch dimension
img = np.expand_dims(img, axis=0)

print(f"   Preprocessed shape: {img.shape}")

# Run inference
print("\n🔍 Running inference...")
try:
    outputs = session.run(None, {input_name: img})
    predictions = outputs[0][0]  # Get first batch
    
    # Get class with highest probability
    class_idx = np.argmax(predictions)
    confidence = predictions[class_idx]
    
    # Class names
    classes = ['clean', 'dusty']
    pred_class = classes[class_idx]
    
    print("\n" + "=" * 60)
    print("🎯 PREDICTION:")
    print("=" * 60)
    print(f"   Class: {pred_class.upper()}")
    print(f"   Confidence: {confidence:.1%}")
    print("=" * 60)
    
    if pred_class == "dusty":
        print("\n🧹 Panel is DUSTY!")
    else:
        print("\n✨ Panel is CLEAN!")
        
except Exception as e:
    print(f"❌ Error during inference: {e}")
    import traceback
    traceback.print_exc()

# Cleanup
picam2.stop()
print("\n✅ Test complete!")
