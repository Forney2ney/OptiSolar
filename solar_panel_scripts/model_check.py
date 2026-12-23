from ultralytics import YOLO
import torch
import sys

def load_yolo_model():
    print("System Diagnostics:")
    print(f"Python Version: {sys.version}")
    print(f"Architecture: {sys.platform}")

    try:
        # Attempt to load YOLO model
        model_path = "/home/pi/solar classifire/solar_panel_classifier.pt"
        
        print("\n🔍 Attempting to load YOLO model...")
        model = YOLO(model_path)
        
        # Basic model verification
        print("\n✅ Model loaded successfully!")
        
        # Quick test function
        def test_model():
            try:
                # Use a test image
                test_image = "/home/pi/camera_test.jpg"
                results = model(test_image)
                
                # Extract prediction
                prediction = results[0].names[results[0].probs.top1]
                confidence = results[0].probs.top1conf.item()
                
                print(f"\n📊 Prediction: {prediction}")
                print(f"Confidence: {confidence:.2%}")
                
            except Exception as e:
                print(f"\n❌ Prediction failed: {e}")
        
        # Run test
        test_model()
        
    except Exception as e:
        print(f"\n❌ Model loading failed: {e}")

if __name__ == "__main__":
    load_yolo_model()
