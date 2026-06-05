from pathlib import Path
from PIL import Image
import os

ROOTS = [
    Path("static/img"),
    Path("static/register/images"),
]

MIN_SIZE = 300 * 1024  # chỉ nén file lớn hơn 300KB

def file_size(path):
    return os.path.getsize(path)

def optimize_image(path: Path):
    old_size = file_size(path)

    if old_size < MIN_SIZE:
        return

    suffix = path.suffix.lower()

    try:
        img = Image.open(path)

        if suffix in [".jpg", ".jpeg"]:
            img = img.convert("RGB")
            img.save(path, "JPEG", quality=75, optimize=True, progressive=True)

        elif suffix == ".png":
            # Giữ nguyên định dạng PNG để khỏi phải sửa code gọi ảnh
            img.save(path, "PNG", optimize=True, compress_level=9)

        else:
            return

        new_size = file_size(path)
        saved = old_size - new_size

        print(
            f"{path} | {old_size / 1024:.0f}KB -> {new_size / 1024:.0f}KB "
            f"| saved {saved / 1024:.0f}KB"
        )

    except Exception as e:
        print(f"SKIP {path}: {e}")

def main():
    for root in ROOTS:
        if not root.exists():
            print(f"Không thấy thư mục: {root}")
            continue

        for path in root.rglob("*"):
            if path.suffix.lower() in [".png", ".jpg", ".jpeg"]:
                optimize_image(path)

if __name__ == "__main__":
    main()