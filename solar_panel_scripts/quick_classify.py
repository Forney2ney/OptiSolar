import torch
import torchvision.transforms as transforms
from PIL import Image

# Load the model
model = torch.load("/home/pi/solar classifire/solar_panel_classifier.pt")
model.eval()  # Set to evaluation mode

# Prepare image transformation
transform = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
])

# Load test image
image_path = "/home/pi/camera_test.jpg"
image = Image.open(image_path)
input_tensor = transform(image).unsqueeze(0)

# Classify
with torch.no_grad():
    output = model(input_tensor)
    _, predicted = torch.max(output, 1)
    probabilities = torch.softmax(output, dim=1)
    confidence = probabilities[0][predicted].item() * 100

# Print results
classes = ['CLEAN', 'DUSTY']
print(f"Classification: {classes[predicted.item()]}")
print(f"Confidence: {confidence:.2f}%")
