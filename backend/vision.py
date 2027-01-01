"""MobileNetV2 transfer learning for rubber scrap photos. Only the final layer is trained."""
import io
from functools import lru_cache
from pathlib import Path

import torch
from PIL import Image, ImageOps
from torchvision import models, transforms

MODEL_PATH = Path(__file__).resolve().parent / "models" / "mobilenet_rubber.pt"
NORMALIZE = transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
PLAIN = transforms.Compose([transforms.Resize(256), transforms.CenterCrop(224), transforms.ToTensor(), NORMALIZE])

def open_image(source):
    # Phone photos store their rotation separately, so apply it first.
    return ImageOps.exif_transpose(Image.open(source)).convert("RGB")

@lru_cache(maxsize=1)
def backbone(pretrained=True):
    """MobileNetV2 without its classifier: turns an image into 1280 numbers."""
    net = models.mobilenet_v2(weights=models.MobileNet_V2_Weights.DEFAULT if pretrained else None)
    net.classifier = torch.nn.Identity()
    return net.eval()

def predict(content: bytes, model_path: Path = MODEL_PATH) -> dict:
    saved = torch.load(model_path, weights_only=True)
    head = torch.nn.Linear(1280, len(saved["classes"]))
    head.load_state_dict(saved["head"])
    with torch.no_grad():
        features = backbone(saved["pretrained"])(PLAIN(open_image(io.BytesIO(content))).unsqueeze(0))
        probs = torch.softmax(head(features), dim=1)[0]
    best = int(probs.argmax())
    return {"prediction": saved["classes"][best], "confidence": round(float(probs[best]), 4)}
