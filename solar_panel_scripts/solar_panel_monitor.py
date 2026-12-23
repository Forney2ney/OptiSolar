#!/usr/bin/env python3
"""
Solar Panel Dust Detection and Cleaning System
Main Script - Monitors panel and triggers cleaning when dusty
Uses onnxruntime for Raspberry Pi compatibility
"""

import onnxruntime as ort
import numpy as np
from gpiozero import Servo
from picamera2 import Picamera2
import cv2
from time import sleep
from datetime import datetime
import sys
import os
from pathlib import Path
import time

# ==================== CONFIGURATION ====================
STATE_DIR = Path.home() / ".local" / "state" / "optisolar"
MODEL_PATH = str(Path(__file__).resolve().parents[1] / "solar classifire" / "solar_panel_classifier.onnx")
SERVO_PIN = 18
CHECK_INTERVAL = 300  # 5 minutes in seconds (adjustable)
WIPE_CYCLES = 3       # Number of back-and-forth wipes when cleaning
LOG_FILE = STATE_DIR / "solar_panel_log.txt"
# =======================================================

class SolarPanelMonitor:
    def __init__(self):
        """Initialize the monitoring system"""
        print("=" * 70)
        print("Solar Panel Dust Detection & Cleaning System")
        print("Raspberry Pi Compatible Version")
        print("=" * 70)
        
        # Load ONNX model
        print(f"\n🤖 Loading classification model...")
        try:
            self.session = ort.InferenceSession(MODEL_PATH, providers=['CPUExecutionProvider'])
            self.input_name = self.session.get_inputs()[0].name
            self.classes = ['clean', 'dusty']
            print(f"✅ Model loaded: {MODEL_PATH}")
        except Exception as e:
            print(f"❌ ERROR: Could not load model: {e}")
            sys.exit(1)
        
        # Initialize camera
        print(f"\n📹 Initializing CSI camera...")
        try:
            self.picam2 = Picamera2()
            camera_config = self.picam2.create_still_configuration()
            self.picam2.configure(camera_config)
            self.picam2.start()
            # Warm up camera
            time.sleep(2)
            print(f"✅ CSI camera initialized")
        except Exception as e:
            print(f"❌ ERROR: Could not initialize camera: {e}")
            sys.exit(1)
        
        # Initialize servo
        print(f"\n⚙️  Initializing servo on GPIO {SERVO_PIN}...")
        try:
            self.servo = Servo(SERVO_PIN)
            self.servo.mid()  # Start at middle position
            print(f"✅ Servo initialized")
        except Exception as e:
            print(f"❌ ERROR: Could not initialize servo: {e}")
            self.picam2.stop()
            sys.exit(1)
        
        print("\n" + "=" * 70)
        print("✅ System ready!")
        print("=" * 70)
        print(f"\n⏱️  Check interval: {CHECK_INTERVAL} seconds ({CHECK_INTERVAL/60:.1f} minutes)")
        print(f"🧹 Wipe cycles when dusty: {WIPE_CYCLES}")
        print(f"📝 Logging to: {LOG_FILE}\n")
    
    def log(self, message):
        """Log message to file and console"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_msg = f"[{timestamp}] {message}"
        print(log_msg)
        
        try:
            with open(LOG_FILE, 'a') as f:
                f.write(log_msg + "\n")
        except Exception as e:
            print(f"⚠️  Warning: Could not write to log file: {e}")
    
    def capture_image(self):
        """Capture image from CSI camera"""
        try:
            frame = self.picam2.capture_array()
            return frame
        except Exception as e:
            self.log(f"❌ ERROR: Failed to capture image: {e}")
            return None
    
    def preprocess_image(self, frame):
        """Preprocess image for model input"""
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
            return img
        except Exception as e:
            self.log(f"❌ ERROR: Failed to preprocess image: {e}")
            return None
    
    def classify_panel(self, frame):
        """Classify if panel is clean or dusty"""
        try:
            # Preprocess
            img = self.preprocess_image(frame)
            if img is None:
                return None, None
            
            # Run inference
            outputs = self.session.run(None, {self.input_name: img})
            predictions = outputs[0][0]
            
            # Get class with highest probability
            class_idx = np.argmax(predictions)
            confidence = predictions[class_idx]
            pred_class = self.classes[class_idx]
            
            return pred_class, confidence
        except Exception as e:
            self.log(f"❌ ERROR during classification: {e}")
            return None, None
    
    def clean_panel(self):
        """Activate servo to clean the panel"""
        self.log(f"🧹 Starting cleaning cycle ({WIPE_CYCLES} wipes)...")
        
        try:
            for i in range(WIPE_CYCLES):
                self.log(f"   Wipe {i+1}/{WIPE_CYCLES}...")
                self.servo.min()   # Move to start position (0°)
                sleep(0.8)
                self.servo.max()   # Move to end position (180°)
                sleep(0.8)
            
            # Return to rest position
            self.servo.mid()
            sleep(0.5)
            
            self.log("✅ Cleaning complete!")
            return True
            
        except Exception as e:
            self.log(f"❌ ERROR during cleaning: {e}")
            return False
    
    def check_panel(self):
        """Check panel status and clean if needed"""
        self.log("📸 Capturing image...")
        
        # Capture image
        frame = self.capture_image()
        if frame is None:
            return
        
        # Classify
        self.log("🔍 Analyzing panel condition...")
        pred_class, confidence = self.classify_panel(frame)
        
        if pred_class is None:
            return
        
        # Log result
        self.log(f"🎯 Result: {pred_class.upper()} (Confidence: {confidence:.1%})")
        
        # Take action based on classification
        if pred_class == "dusty":
            self.log("⚠️  Panel is DUSTY - Triggering cleaning!")
            self.clean_panel()
        else:
            self.log("✨ Panel is CLEAN - No action needed")
        
        self.log("-" * 70)
    
    def run_once(self):
        """Run a single check (useful for testing)"""
        self.log("Running single check...")
        self.check_panel()
    
    def run_continuous(self):
        """Run continuous monitoring"""
        self.log("Starting continuous monitoring...")
        self.log("Press Ctrl+C to stop\n")
        
        try:
            while True:
                self.check_panel()
                self.log(f"⏳ Waiting {CHECK_INTERVAL} seconds until next check...\n")
                sleep(CHECK_INTERVAL)
                
        except KeyboardInterrupt:
            self.log("\n⚠️  Monitoring stopped by user")
        except Exception as e:
            self.log(f"\n❌ ERROR: {e}")
            import traceback
            traceback.print_exc()
        finally:
            self.cleanup()
    
    def cleanup(self):
        """Clean up resources"""
        self.log("\n🔌 Releasing resources...")
        self.picam2.stop()
        self.servo.close()
        self.log("✅ Cleanup complete")

def main():
    """Main entry point"""
    global CHECK_INTERVAL


    import argparse
    
    parser = argparse.ArgumentParser(description='Solar Panel Monitoring System')
    parser.add_argument('--once', action='store_true', 
                       help='Run once then exit (for testing)')
    parser.add_argument('--interval', type=int, default=CHECK_INTERVAL,
                       help=f'Check interval in seconds (default: {CHECK_INTERVAL})')
    args = parser.parse_args()
    
    # Update interval if specified
    CHECK_INTERVAL = args.interval
    
    # Create monitor
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    monitor = SolarPanelMonitor()
    
    # Run
    if args.once:
        monitor.run_once()
        monitor.cleanup()
    else:
        monitor.run_continuous()

if __name__ == "__main__":
    main()
