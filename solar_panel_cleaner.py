#!/usr/bin/env python3
"""
Solar Panel Dust Detection & Wiper
- Captures image from USB camera
- Classifies clean vs dusty using YOLOv8
- Moves servo if dusty
- Runs at intervals (default 30s)
"""

import time
import cv2
import torch
from gpiozero import Servo
import os

# ==========================
# SETTINGS
# ==========================
MODEL_PATH = "/home/pi/solar_panel_classifier.pt"  # put your model here
SERVO_PIN = 17  # GPIO pin connected to servo signal
INTERVAL = 30   # seconds between checks
SERVO_SWEEP_TIME = 1.5  # seconds to sweep servo back and forth

# ==========================
# SETUP SERVO
# ==========================
servo = Servo(SERVO_PIN)

def sweep_servo():
    """Move servo back and forth once"""
    servo.min()   # move to one end
    time.sleep(SERVO_SWEEP_TIME)
    servo.max()   # move to other end
    time.sleep(SERVO_SWEEP_TIME)
    servo.mid()   # go back to middle
    time.sleep(0.5)

# ==========================
# LOAD MODEL
# ==========================
if not os.path.exists(MODEL_PATH):
    raise FileNotFoundError(f"Model not found at {MODEL_PATH}")
try:
    model = torch.hub.load('ultralytics/yolov8', 'custom', path=MODEL_PATH, force_reload=True)
except Exception as e:
    raise RuntimeError(f"Error loading model: {e}")

# ==========================
# CAMERA SETUP
# ==========================
cap = cv2.VideoCapture(0)  # USB camera
if not cap.isOpened():
    raise RuntimeError("Cannot open camera")

# ==========================
# MAIN LOOP
# ==========================
print("🌞 Solar Panel Cleaner Started")
try:
    while True:
        ret, frame = cap.read()
        if not ret:
            print("⚠️  Failed to capture image")
            time.sleep(INTERVAL)
            continue

        # Save temporary image
        temp_img = "/tmp/current_panel.jpg"
        cv2.imwrite(temp_img, frame)

        # Run classification
        results = model(temp_img)
        pred_class = results[0].names[results[0].probs.top1]

        print(f"📸 Panel status: {pred_class.upper()}")

        if pred_class.lower() == "dusty":
            print("💨 Dust detected! Sweeping servo...")
            sweep_servo()
        else:
            print("✅ Panel clean. No action.")

        time.sleep(INTERVAL)

except KeyboardInterrupt:
    print("🛑 Stopping...")

finally:
    cap.release()
    servo.mid()
    print("✅ Clean exit")
