"""Validate bundled integration assets."""

import json
from pathlib import Path

from PIL import Image

root = Path("custom_components/pironman5")

for name, dimensions in {
    "icon.png": (256, 256),
    "icon@2x.png": (512, 512),
}.items():
    path = root / "brand" / name

    with Image.open(path, formats=("PNG",)) as image:
        assert image.format == "PNG", path
        assert image.size == dimensions, path
        image.verify()

    print(f"PASS: {path} {dimensions}")

for path in sorted(root.rglob("*.json")):
    with path.open(encoding="utf-8") as file:
        json.load(file)

    print(f"PASS: JSON {path}")

print("ALL ASSET CHECKS PASSED")
