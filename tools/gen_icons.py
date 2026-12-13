"""Generate crisp anti-aliased PNG and multi-resolution ICO icons for UltraPack."""

from __future__ import annotations

import math
from pathlib import Path
from PIL import Image, ImageDraw


def _hexagon_points(cx: float, cy: float, radius: float) -> list[tuple[float, float]]:
    pts = []
    for i in range(6):
        angle = math.radians(60 * i - 90)
        pts.append((cx + radius * math.cos(angle), cy + radius * math.sin(angle)))
    return pts


def generate_icons(assets_dir: Path) -> None:
    assets_dir.mkdir(parents=True, exist_ok=True)
    # Render at 2x (1024x1024) and downsample with LANCZOS for crisp anti-aliasing
    size = 1024
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Rounded dark slate background
    pad = 48
    draw.rounded_rectangle(
        [pad, pad, size - pad, size - pad],
        radius=208,
        fill=(15, 23, 42, 255),
        outline=(51, 65, 85, 255),
        width=16,
    )

    cx, cy = size / 2, size / 2

    # Outer hexagon ring (cyan-emerald accent)
    outer_pts = _hexagon_points(cx, cy, 360)
    draw.polygon(outer_pts, outline=(6, 182, 212, 255), width=38)
    # Draw crisp thick edges for outer hexagon
    for i in range(6):
        p1 = outer_pts[i]
        p2 = outer_pts[(i + 1) % 6]
        color = (6, 182, 212, 255) if i in (0, 4, 5) else (16, 185, 129, 255)
        draw.line([p1, p2], fill=color, width=38)
        draw.ellipse([p1[0] - 19, p1[1] - 19, p1[0] + 19, p1[1] + 19], fill=color)

    # Inner compressed cube/hexagon core
    inner_pts = _hexagon_points(cx, cy, 184)
    draw.polygon(inner_pts, fill=(16, 185, 129, 240))

    # Top face highlight of inner cube
    top_face = [inner_pts[0], inner_pts[1], (cx, cy), inner_pts[5]]
    draw.polygon(top_face, fill=(56, 189, 248, 245))

    # Left face of inner cube
    left_face = [inner_pts[5], (cx, cy), inner_pts[3], inner_pts[4]]
    draw.polygon(left_face, fill=(8, 145, 178, 245))

    # Cube internal seams
    draw.line([inner_pts[5], (cx, cy), inner_pts[1]], fill=(15, 23, 42, 255), width=18)
    draw.line([(cx, cy), inner_pts[3]], fill=(15, 23, 42, 255), width=18)

    # Top inward arrow
    draw.line([(cx, 196), (cx, 288)], fill=(56, 189, 248, 255), width=28)
    draw.line([(cx - 40, 252), (cx, 292), (cx + 40, 252)], fill=(56, 189, 248, 255), width=28)

    # Bottom inward arrow
    draw.line([(cx, 828), (cx, 736)], fill=(52, 211, 153, 255), width=28)
    draw.line([(cx - 40, 772), (cx, 732), (cx + 40, 772)], fill=(52, 211, 153, 255), width=28)

    # Save 512x512 PNG
    png_512 = img.resize((512, 512), Image.Resampling.LANCZOS)
    png_512.save(assets_dir / "icon.png", format="PNG")

    # Save multi-resolution ICO
    ico_sizes = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    png_512.save(assets_dir / "icon.ico", format="ICO", sizes=ico_sizes)
    png_512.close()
    img.close()


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    generate_icons(root / "assets")
    print("Generated assets/icon.png and assets/icon.ico")
