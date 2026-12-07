"""Generate 1:1 mm-scale Webots track textures (2000x2000 px = 2.0m x 2.0m)."""

from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw


SIZE_PX = 2000  # 2.0 m x 2.0 m -> 1 px = 1 mm
TAPE_WIDTH_PX = 19  # 19 mm matte black tape
BG_COLOR = (245, 245, 245)
TAPE_COLOR = (15, 15, 15)


def world_to_px(x_m: float, y_m: float) -> tuple[float, float]:
    """Convert Webots floor (X, Y) in meters to image pixel (u, v)."""
    return (SIZE_PX / 2.0 + x_m * 1000.0, SIZE_PX / 2.0 - y_m * 1000.0)


def catmull_rom_closed(points: list[tuple[float, float]], samples_per_seg: int = 40) -> list[tuple[float, float]]:
    """Generate a smooth closed spline through control points."""
    pts = np.asarray(points, dtype=float)
    n = len(pts)
    out: list[tuple[float, float]] = []
    for i in range(n):
        p0 = pts[(i - 1) % n]
        p1 = pts[i]
        p2 = pts[(i + 1) % n]
        p3 = pts[(i + 2) % n]
        for j in range(samples_per_seg):
            t = j / samples_per_seg
            t2 = t * t
            t3 = t2 * t
            p = 0.5 * (
                (2.0 * p1)
                + (-p0 + p2) * t
                + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
                + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
            )
            out.append((float(p[0]), float(p[1])))
    out.append(out[0])
    return out


def draw_thick_polyline(draw: ImageDraw.ImageDraw, pts_m: list[tuple[float, float]], width_px: int, color: tuple[int, int, int]) -> None:
    """Draw a smooth anti-aliased-width polyline using circles at vertices + line segments."""
    pts_px = [world_to_px(x, y) for x, y in pts_m]
    draw.line(pts_px, fill=color, width=width_px, joint="curve")
    r = width_px / 2.0
    for u, v in pts_px:
        draw.ellipse((u - r, v - r, u + r, v + r), fill=color)


def build_track_01() -> Image.Image:
    """Track 01: Long start straight at Y=-0.55, sweeping bend, S-chicane, and 150mm-style corner."""
    ctrl = [
        (-0.45, -0.55),
        (0.00, -0.55),
        (0.45, -0.55),
        (0.70, -0.40),
        (0.72, -0.10),
        (0.45, 0.12),
        (0.65, 0.38),
        (0.42, 0.62),
        (0.00, 0.62),
        (-0.45, 0.55),
        (-0.68, 0.28),
        (-0.55, 0.00),
        (-0.70, -0.28),
    ]
    img = Image.new("RGB", (SIZE_PX, SIZE_PX), BG_COLOR)
    draw = ImageDraw.Draw(img)
    draw_thick_polyline(draw, catmull_rom_closed(ctrl), TAPE_WIDTH_PX, TAPE_COLOR)
    return img


def build_track_02() -> Image.Image:
    """Track 02: Tight hairpins, 90-deg crossing, and a 40 mm gap."""
    ctrl = [
        (-0.40, -0.55),
        (0.00, -0.55),
        (0.45, -0.55),
        (0.68, -0.35),
        (0.35, -0.10),
        (0.65, 0.18),
        (0.45, 0.55),
        (0.10, 0.55),
        (0.00, 0.25),
        (-0.15, 0.55),
        (-0.55, 0.50),
        (-0.70, 0.15),
        (-0.45, -0.15),
        (-0.68, -0.38),
    ]
    img = Image.new("RGB", (SIZE_PX, SIZE_PX), BG_COLOR)
    draw = ImageDraw.Draw(img)
    draw_thick_polyline(draw, catmull_rom_closed(ctrl), TAPE_WIDTH_PX, TAPE_COLOR)

    # Add a 40 mm gap on the top straight (around X=0.28, Y=0.55)
    gx, gy = world_to_px(0.28, 0.55)
    draw.rectangle((gx - 20, gy - 35, gx + 20, gy + 35), fill=BG_COLOR)
    return img


def main() -> None:
    out_dir = Path(__file__).resolve().parent / "worlds" / "textures"
    out_dir.mkdir(parents=True, exist_ok=True)
    build_track_01().save(out_dir / "track_01_oval_chicane.png")
    build_track_02().save(out_dir / "track_02_hairpin_cross.png")
    print(f"Generated tracks in {out_dir}")


if __name__ == "__main__":
    main()
