import torch
import torch.nn as nn
import torch.nn.functional as F
import sys

class SolarPanelClassifier(nn.Module):
    def __init__(self):
        super().__init__()
        # Basic CNN architecture
        self.conv1 = nn.Conv2d(3, 16, kernel_size=3, stride=1, padding=1)
        self.pool = nn.MaxPool2d(kernel_size=2, stride=2)
        self.conv2 = nn.Conv2d(16, 32, kernel_size=3, stride=1, padding=1)
        self.fc1 = nn.Linear(32 * 56 * 56, 128)
        self.fc2 = nn.Linear(128, 2)  # 2 classes: clean/dusty
        
    def forward(self, x):
        x = self.pool(F.relu(self.conv1(x)))
        x = self.pool(F.relu(self.conv2(x)))
        x = x.view(x.size(0), -1)
        x = F.relu(self.fc1(x))
        x = self.fc2(x)
        return x

def diagnose_model_loading():
    print("System Diagnostics:")
    print(f"Python Version: {sys.version}")
    print(f"PyTorch Version: {torch.__version__}")
    print(f"Architecture: {sys.platform}")

    model_path = "/home/pi/solar classifire/solar_panel_classifier.pt"
    
    try:
        # Method 1: Load state dict
        print("\nAttempting to load model state_dict...")
        model = SolarPanelClassifier()
        state_dict = torch.load(model_path, map_location=torch.device('cpu'))
        
        # Print keys in the state dict
        print("\nModel State Dict Keys:")
        for key in state_dict.keys():
            print(key)
        
        # Try to load state dict
        try:
            model.load_state_dict(state_dict)
            print("\n✅ Model state_dict loaded successfully!")
        except Exception as e:
            print(f"\n❌ State dict loading failed: {e}")
            print("Possible key mismatches or architecture differences")
        
        # Verify model
        model.eval()
        print("\nModel Summary:")
        print(model)
        
    except Exception as e:
        print(f"\n❌ Model loading failed: {e}")

if __name__ == "__main__":
    diagnose_model_loading()
