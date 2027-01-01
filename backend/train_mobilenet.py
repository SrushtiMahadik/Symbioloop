"""Train the rubber classifier.  Usage: python train_mobilenet.py
Reads dataset/<class>/ for training and, if present, dataset_test/<class>/ for a separate test."""
import sys
from pathlib import Path

import torch
from torchvision import transforms

from vision import MODEL_PATH, NORMALIZE, PLAIN, backbone, open_image

APP_DIR = Path(__file__).resolve().parent
EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
AUGMENT = transforms.Compose([
    transforms.RandomResizedCrop(224, scale=(0.6, 1.0)), transforms.RandomHorizontalFlip(), transforms.RandomVerticalFlip(),
    transforms.RandomRotation(20), transforms.ColorJitter(0.25, 0.25, 0.15), transforms.ToTensor(), NORMALIZE])
COPIES = 12  # augmented versions of each training photo

def list_images(folder, classes):
    return [(p, i) for i, name in enumerate(classes) for p in sorted((folder / name).glob("*")) if p.suffix.lower() in EXTENSIONS]

def extract(net, paths, augment):
    """Features for each photo: shape (photos, versions, 1280)."""
    rows = []
    with torch.no_grad():
        for path, _ in paths:
            image = open_image(path)
            versions = [PLAIN(image)] + ([AUGMENT(image) for _ in range(COPIES)] if augment else [])
            rows.append(net(torch.stack(versions)))
    return torch.stack(rows)

def fit(features, labels, n_classes):
    x = features.reshape(-1, 1280); y = labels.repeat_interleave(features.shape[1])
    head = torch.nn.Linear(1280, n_classes)
    optimizer = torch.optim.AdamW(head.parameters(), lr=0.001, weight_decay=0.05)
    for _ in range(150):
        optimizer.zero_grad()
        torch.nn.functional.cross_entropy(head(x), y).backward()
        optimizer.step()
    return head

def accuracy(head, plain_features, labels):
    with torch.no_grad():
        return head(plain_features).argmax(1).eq(labels).float()

def train(data_dir=APP_DIR / "dataset", test_dir=APP_DIR / "dataset_test", model_path=MODEL_PATH, pretrained=True):
    torch.manual_seed(42)
    classes = sorted(p.name for p in data_dir.iterdir() if p.is_dir())
    paths = list_images(data_dir, classes)
    counts = {name: sum(1 for _, i in paths if i == n) for n, name in enumerate(classes)}
    print("Training photos:", counts)
    if len(classes) < 2 or min(counts.values()) < 4:
        sys.exit("Need at least 2 classes with 4 photos each.")
    net = backbone(pretrained)
    features = extract(net, paths, augment=True)
    labels = torch.tensor([i for _, i in paths])

    # 4-fold cross-validation: a photo and its augmented copies are always in the same fold.
    fold = torch.zeros(len(paths), dtype=torch.long)
    for c in range(len(classes)):
        members = (labels == c).nonzero().flatten()
        fold[members[torch.randperm(len(members))]] = torch.arange(len(members)) % 4
    correct = torch.zeros(len(paths))
    for k in range(4):
        head = fit(features[fold != k], labels[fold != k], len(classes))
        correct[fold == k] = accuracy(head, features[fold == k, 0], labels[fold == k])
    print(f"Cross-validation accuracy: {correct.mean():.0%} ({int(correct.sum())}/{len(paths)}). Guessing would give about {1 / len(classes):.0%}.")

    head = fit(features, labels, len(classes))
    test = list_images(test_dir, classes) if test_dir.exists() else []
    if test:
        result = accuracy(head, extract(net, test, augment=False)[:, 0], torch.tensor([i for _, i in test]))
        print(f"Separate test accuracy: {result.mean():.0%} ({int(result.sum())}/{len(test)})")
    model_path.parent.mkdir(exist_ok=True)
    torch.save({"head": head.state_dict(), "classes": classes, "pretrained": pretrained}, model_path)
    print("Saved", model_path)

if __name__ == "__main__":
    train()
