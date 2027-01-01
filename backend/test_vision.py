"""Pipeline check with generated colour images and untrained weights (no download needed)."""
import io, tempfile
from pathlib import Path
from PIL import Image
import train_mobilenet, vision

if __name__ == "__main__":
    root = Path(tempfile.mkdtemp())
    for name, colour in (("A_scrap", "red"), ("B_scrap", "blue")):
        (root / "data" / name).mkdir(parents=True)
        for i in range(4):
            Image.new("RGB", (300, 240), colour).save(root / "data" / name / f"{i}.jpg")
    model = root / "m.pt"
    train_mobilenet.train(root / "data", root / "none", model, pretrained=False)
    buffer = io.BytesIO(); Image.new("RGB", (200, 200), "red").save(buffer, "PNG")
    result = vision.predict(buffer.getvalue(), model)
    assert result["prediction"] in {"A_scrap", "B_scrap"} and 0 <= result["confidence"] <= 1
    print("ok train, save, load and predict")
