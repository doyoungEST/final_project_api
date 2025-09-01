"""
Standalone emotion inference script for backend use
Loads best.pt model and provides simple prediction interface
"""

import torch
import torch.nn as nn
from PIL import Image
from torchvision import models, transforms

class EmotionPredictor:
    def __init__(self, model_path="best.pt", device=None):
        """
        Initialize emotion predictor

        Args:
            model_path: Path to best.pt file
            device: torch device ('cuda', 'cpu', or None for auto)
        """
        self.device = device or 'cpu'
        self.class_names = ['anger', 'disgust', 'fear', 'happy', 'neutral', 'panic', 'sadness']

        # Load model
        self.model = self._load_model(model_path)

        # Setup image transforms
        self.transform = transforms.Compose([
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
        ])

    def _build_efficientnet_b0(self, num_classes=7):
        """Build EfficientNet-B0 model"""
        model = models.efficientnet_b0(weights=None)
        in_features = model.classifier[1].in_features
        model.classifier[1] = nn.Linear(in_features, num_classes)
        return model

    def _load_model(self, model_path):
        """Load model from best.pt file"""
        # Build model architecture
        model = self._build_efficientnet_b0(len(self.class_names))

        # Load weights
        checkpoint = torch.load(model_path, map_location=self.device)
        model.load_state_dict(checkpoint["model"])

        # Set to evaluation mode and move to device
        model.eval()
        model.to(self.device)

        return model

    @torch.no_grad()
    def predict_from_path(self, image_path):
        """
        Predict emotion from image file path

        Args:
            image_path: Path to image file

        Returns:
            dict: {
                'emotion': str,
                'confidence': float,
                'probabilities': dict
            }
        """
        # Load and preprocess image
        image = Image.open(image_path).convert("RGB")
        return self._predict_from_image(image)

    @torch.no_grad()
    def predict_from_pil(self, pil_image):
        """
        Predict emotion from PIL Image

        Args:
            pil_image: PIL Image object

        Returns:
            dict: {
                'emotion': str,
                'confidence': float,
                'probabilities': dict
            }
        """
        return self._predict_from_image(pil_image.convert("RGB"))

    def _predict_from_image(self, image):
        """Internal prediction method"""
        # Preprocess
        input_tensor = self.transform(image).unsqueeze(0).to(self.device)

        # Predict
        logits = self.model(input_tensor)
        probabilities = torch.softmax(logits, dim=1).squeeze(0).cpu().numpy()

        # Get prediction
        predicted_idx = int(probabilities.argmax())
        predicted_emotion = self.class_names[predicted_idx]
        confidence = float(probabilities[predicted_idx])

        # Create probability dictionary
        prob_dict = {
            emotion: float(prob)
            for emotion, prob in zip(self.class_names, probabilities)
        }

        return {
            'emotion': predicted_emotion,
            'confidence': confidence,
            'probabilities': prob_dict
        }


# Simple usage functions
def load_predictor(model_path="best.pt", device=None):
    """Load emotion predictor"""
    return EmotionPredictor(model_path, device)


def predict_emotion(image_path, model_path="best.pt", device=None):
    """
    Simple one-shot prediction function

    Args:
        image_path: Path to image file
        model_path: Path to best.pt file
        device: torch device

    Returns:
        dict: prediction results
    """
    predictor = EmotionPredictor(model_path, device)
    return predictor.predict_from_path(image_path)