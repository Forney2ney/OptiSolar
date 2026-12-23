#!/usr/bin/env python3
"""
Script 3: Test Servo Motor
Tests servo control on GPIO 18
"""

from gpiozero import Servo
from time import sleep
import sys

print("=" * 60)
print("Testing Servo Motor on GPIO 18")
print("=" * 60)

# Servo setup
SERVO_PIN = 18

print(f"\n⚙️  Initializing servo on GPIO {SERVO_PIN}...")

try:
    # Create servo object
    # Standard servos work from -1 (0°) to 1 (180°)
    servo = Servo(SERVO_PIN)
    print("✅ Servo initialized!")
except Exception as e:
    print(f"❌ ERROR: Could not initialize servo: {e}")
    print("\nTroubleshooting:")
    print("1. Check servo is connected to GPIO 18")
    print("2. Check power supply is connected")
    print("3. Run with sudo if permission denied")
    sys.exit(1)

print("\n🧪 Testing servo movement...")
print("   The servo will move through its range.\n")

try:
    # Test sequence
    print("1. Moving to 0° (min position)...")
    servo.min()
    sleep(1)
    
    print("2. Moving to 90° (mid position)...")
    servo.mid()
    sleep(1)
    
    print("3. Moving to 180° (max position)...")
    servo.max()
    sleep(1)
    
    print("4. Moving back to 90° (mid position)...")
    servo.mid()
    sleep(1)
    
    print("\n✅ Servo test complete!")
    
    # Simulate cleaning motion
    print("\n🧹 Testing cleaning motion (back and forth)...")
    for i in range(3):
        print(f"   Wipe {i+1}/3...")
        servo.min()  # Start position
        sleep(0.5)
        servo.max()  # End position
        sleep(0.5)
    
    # Return to rest position
    servo.mid()
    print("\n✅ Cleaning motion test complete!")
    
except KeyboardInterrupt:
    print("\n\n⚠️  Test interrupted by user")
except Exception as e:
    print(f"\n❌ ERROR during servo test: {e}")
finally:
    # Clean up
    servo.close()
    print("\n🔌 Servo released")

print("\n" + "=" * 60)
print("✅ Servo test complete!")
print("=" * 60)
