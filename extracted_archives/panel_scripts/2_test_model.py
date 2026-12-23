#!/usr/bin/env python3
"""
Script 2: Test Classification Model with CSI Camera
Tests if the YOLOv8 model loads and can classify images from CSI camera
"""

from ultralytics import YOLO
from picamera2 import Picamera2
import numpy as np
import sys
import os
import time

print("=" * 60)
print("Testing Solar Panel Classification Model")
print("=" * 60)

# Model path
MODEL_PATH = "/home/pi/solar classifire/solar_panel_classifier.pt"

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
    model = YOLO(MODEL_PATH)
    print("✅ Model loaded successfully!")
except Exception as e:
    print(f"❌ ERROR loading model: {e}")
    sys.exit(1)

# Print model info
print(f"\n📊 Model Information:")
print(f"   Classes: {model.names}")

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
    # Capture as numpy array (RGB format)
    frame = picam2.capture_array()
    print(f"✅ Image captured! Shape: {frame.shape}")
    
except Exception as e:
    print(f"❌ ERROR: Could not capture image: {e}")
    picam2.stop()
    sys.exit(1)

# Stop camera
picam2.stop()

# Run prediction
print("\n🔍 Running classification...")
try:
    results = model(frame, verbose=False)
    
    # Get prediction
    pred_class = results[0].names[results[0].probs.top1]
    confidence = results[0].probs.top1conf.item()
    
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
    sys.exit(1)

print("\n" + "=" * 60)
print("✅ Model test complete!")
print("=" * 60)
