#!/usr/bin/env python3
"""
Script 1: Test CSI Camera with picamera2
Tests if the CSI camera is accessible and working
"""

from picamera2 import Picamera2
import sys
import time

print("=" * 60)
print("Testing CSI Camera (OV5647)")
print("=" * 60)

print("\n📹 Initializing camera...")

try:
    # Create camera object
    picam2 = Picamera2()
    print("✅ Camera object created!")
    
    # Get camera properties
    print("\n📊 Camera Properties:")
    camera_config = picam2.create_still_configuration()
    print(f"   Main resolution: {camera_config['main']['size']}")
    print(f"   Format: {camera_config['main']['format']}")
    
    # Configure and start camera
    print("\n⚙️  Configuring camera...")
    picam2.configure(camera_config)
    
    print("▶️  Starting camera...")
    picam2.start()
    
    # Wait for camera to stabilize
    print("⏳ Warming up camera (2 seconds)...")
    time.sleep(2)
    
    print("\n✅ Camera started successfully!")
    
    # Capture test image
    print("\n📸 Capturing test image...")
    test_img_path = "/home/pi/camera_test.jpg"
    picam2.capture_file(test_img_path)
    
    print(f"✅ Image captured successfully!")
    print(f"\n💾 Test image saved to: {test_img_path}")
    print("   Open this image to verify camera is working!")
    
    # Stop camera
    picam2.stop()
    print("\n🔌 Camera stopped")
    
except Exception as e:
    print(f"\n❌ ERROR: {e}")
    print("\nTroubleshooting:")
    print("1. Check camera ribbon cable connection")
    print("2. Try running: rpicam-hello")
    print("3. Reboot the Pi and try again")
    sys.exit(1)

print("\n" + "=" * 60)
print("✅ Camera test complete!")
print("=" * 60)
