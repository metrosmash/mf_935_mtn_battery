import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
for source in (
    ROOT / "packages" / "mifi-core" / "src",
    ROOT / "products" / "terminal" / "src",
    ROOT / "products" / "desktop" / "src",
):
    sys.path.insert(0, str(source))
