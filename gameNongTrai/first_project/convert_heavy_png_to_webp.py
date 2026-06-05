from pathlib import Path
from PIL import Image
import os

FILES = [
    "static/img/map.png",
    "static/img/mapeng.png",
    "static/img/bg1.png",
    "static/img/level_intro/map_lv1eng.png",
    "static/img/level_intro/map_lv2eng.png",
    "static/img/level_intro/map_lv3eng.png",
    "static/img/level_intro/map_lv4eng.png",
    "static/img/shopimg/cuaHang.png",
]

def size_kb(path: Path):
    return os.path.getsize(path) / 1024

for file in FILES:
    src = Path(file)

    if not src.exists():
        print(f"Không thấy file: {src}")
        continue

    dst = src.with_suffix(".webp")

    try:
        img = Image.open(src)

        # WebP hỗ trợ cả ảnh có nền trong suốt, nên giữ RGBA nếu có.
        if img.mode not in ("RGB", "RGBA"):
            img = img.convert("RGBA")

        img.save(
            dst,
            "WEBP",
            quality=75,
            method=6,
        )

        print(
            f"{src} -> {dst} | "
            f"{size_kb(src):.0f}KB -> {size_kb(dst):.0f}KB"
        )

    except Exception as e:
        print(f"Lỗi với {src}: {e}")
