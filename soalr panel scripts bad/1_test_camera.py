#!/usr/bin/env python3
"""
Script 1: Test USB Camera (FIXED)
"""

import cv2
import sys

print("=" * 60)
print("Testing USB Camera")
print("=" * 60)

# Try different backends
backends = [
    (cv2.CAP_V4L2, "V4L2"),
    (cv2.CAP_V4L, "V4L"),
    (cv2.CAP_ANY, "ANY")
]

for backend, name in backends:
    print(f"\nTrying backend: {name}...")
    cap = cv2.VideoCapture(0, backend)
    
    if cap.isOpened():
        ret, frame = cap.read()
        if ret:
            print(f"✅ SUCCESS with {name} backend!")
            
            # Get properties
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            
            print(f"\n📹 Camera Properties:")
            print(f"   Resolution: {width}x{height}")
            print(f"   Frame shape: {frame.shape}")
            
            # Save test image
            test_img_path = "/home/pi/camera_test.jpg"
            cv2.imwrite(test_img_path, frame)
            print(f"\n💾 Test image saved to: {test_img_path}")
            
            cap.release()
            
            print("\n" + "=" * 60)
            print(f"✅ Camera working with {name} backend!")
            print("=" * 60)
            sys.exit(0)
        
        cap.release()

print("\n❌ Could not capture from any backend")
print("\nTrying alternative approach...")

# Alternative: Try with gstreamer pipeline
print("\nAttempting direct device read...")
import subprocess
result = subprocess.run(['v4l2-ctl', '--list-devices'], 
                       capture_output=True, text=True)
print(result.stdout)
