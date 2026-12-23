#!/usr/bin/env python3
"""
Script 2: Test Classification Model
Tests if the YOLOv8 model loads and can make predictions
"""

from ultralytics import YOLO
import cv2
import sys
import os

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

# Test with camera
print("\n📸 Testing with camera...")
cap = cv2.VideoCapture(0)

if not cap.isOpened():
    print("❌ ERROR: Could not open camera!")
    sys.exit(1)

# Capture frame
ret, frame = cap.read()
cap.release()

if not ret:
    print("❌ ERROR: Could not capture frame!")
    sys.exit(1)

print("✅ Frame captured!")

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
