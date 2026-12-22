"""Vẽ biểu tượng ứng dụng (thẻ sóng âm + tia sao AI) -> AppIcon.icns & MenuBarIcon*.png.

Dùng: python macos/make_icon.py <thư mục ra>   (cần Pillow; iconutil có sẵn trên macOS)
"""
import math
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter


def _four_point_star(draw: ImageDraw.ImageDraw, cx: float, cy: float, r_outer: float, r_inner: float, fill) -> None:
    """Tia sao AI 4 cánh với mũi nhọn và đường cong lõm sắc nét."""
    tips = [
        (cx, cy - r_outer),
        (cx + r_outer, cy),
        (cx, cy + r_outer),
        (cx - r_outer, cy),
    ]
    c_pull = r_inner * 0.55
    ctrls = [
        (cx + c_pull, cy - c_pull),
        (cx + c_pull, cy + c_pull),
        (cx - c_pull, cy + c_pull),
        (cx - c_pull, cy - c_pull),
    ]
    pts = []
    segs = 20
    for i in range(4):
        p0, p1, p2 = tips[i], ctrls[i], tips[(i + 1) % 4]
        for s in range(segs):
            t = s / segs
            mt = 1.0 - t
            pts.append((
                mt * mt * p0[0] + 2 * mt * t * p1[0] + t * t * p2[0],
                mt * mt * p0[1] + 2 * mt * t * p1[1] + t * t * p2[1],
            ))
    draw.polygon(pts, fill=fill)


def draw_app_icon(size: int = 1024) -> Image.Image:
    S = size * 4
    k = S / 1024.0
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))

    # Bóng đổ mềm dưới khung squircle macOS
    sh = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle(
        [96 * k, 118 * k, 928 * k, 950 * k], radius=210 * k, fill=(10, 10, 28, 110)
    )
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(22 * k)))

    # Nền chuyển sắc chàm sâu -> tím sáng
    G = 256
    grad_small = Image.new("RGBA", (G, G))
    px = grad_small.load()
    c0, c1, c2 = (20, 21, 44), (67, 56, 202), (139, 108, 255)
    for y in range(G):
        for x in range(G):
            t = 0.55 * (x / (G - 1)) + 0.45 * (1.0 - y / (G - 1))
            glow = max(0.0, 1.0 - math.hypot((x / (G - 1)) - 0.78, (y / (G - 1)) - 0.22) * 1.45) * 0.25
            t = min(1.0, max(0.0, t + glow))
            if t < 0.55:
                u = t / 0.55
                col = tuple(int(c0[i] + (c1[i] - c0[i]) * u) for i in range(3))
            else:
                u = (t - 0.55) / 0.45
                col = tuple(int(c1[i] + (c2[i] - c1[i]) * u) for i in range(3))
            px[x, y] = col + (255,)
    grad = grad_small.resize((S, S), Image.BICUBIC)

    bg = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).rounded_rectangle([96 * k, 96 * k, 928 * k, 928 * k], radius=210 * k, fill=255)
    bg.paste(grad, (0, 0), mask)
    img.alpha_composite(bg)

    # Viền sáng mảnh trên cạnh trong
    rim = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(rim).rounded_rectangle(
        [100 * k, 100 * k, 924 * k, 924 * k], radius=206 * k, outline=(255, 255, 255, 42), width=int(6 * k)
    )
    img.alpha_composite(rim)

    # Biểu tượng thẻ ghi chú + 3 cột sóng âm + tia sao AI
    glyph = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    bx0, by0, bx1, by1 = 232 * k, 300 * k, 708 * k, 776 * k
    ImageDraw.Draw(glyph).rounded_rectangle([bx0, by0, bx1, by1], radius=122 * k, fill=(255, 255, 255, 255))

    sx, sy = 708 * k, 304 * k
    erase = Image.new("L", (S, S), 255)
    ed = ImageDraw.Draw(erase)
    ed.ellipse([sx - 140 * k, sy - 140 * k, sx + 140 * k, sy + 140 * k], fill=0)

    bar_cx = (bx0 + bx1) / 2.0 - 6 * k
    bar_cy = (by0 + by1) / 2.0 + 6 * k
    bar_w, bar_gap = 54 * k, 92 * k
    for x, h in zip([bar_cx - bar_gap, bar_cx, bar_cx + bar_gap], [160 * k, 276 * k, 200 * k], strict=True):
        ed.rounded_rectangle(
            [x - bar_w / 2, bar_cy - h / 2, x + bar_w / 2, bar_cy + h / 2], radius=bar_w / 2, fill=0
        )

    r, g, b, a = glyph.split()
    glyph = Image.merge("RGBA", (r, g, b, Image.composite(a, Image.new("L", (S, S), 0), erase)))

    spark = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    _four_point_star(ImageDraw.Draw(spark), sx + 10 * k, sy - 10 * k, 118 * k, 36 * k, (255, 255, 255, 255))
    glyph.alpha_composite(spark)

    g_shadow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    g_shadow.paste((15, 12, 55, 95), (0, int(18 * k)), glyph.split()[3])
    img.alpha_composite(g_shadow.filter(ImageFilter.GaussianBlur(18 * k)))
    img.alpha_composite(glyph)

    return img.resize((size, size), Image.LANCZOS)


def draw_menubar_icon(px_size: int = 36, color: tuple[int, int, int, int] = (0, 0, 0, 255)) -> Image.Image:
    """Biểu tượng thanh menu macOS (18pt @1x = 18px, @2x = 36px)."""
    S = px_size * 8
    k = S / 36.0
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    bx0, by0, bx1, by1 = 3.0 * k, 7.0 * k, 29.0 * k, 33.0 * k
    ImageDraw.Draw(img).rounded_rectangle([bx0, by0, bx1, by1], radius=6.8 * k, fill=color)

    sx, sy = 28.5 * k, 7.5 * k
    erase = Image.new("L", (S, S), 255)
    ed = ImageDraw.Draw(erase)
    ed.ellipse([sx - 7.4 * k, sy - 7.4 * k, sx + 7.4 * k, sy + 7.4 * k], fill=0)

    bar_cx = (bx0 + bx1) / 2.0 - 0.4 * k
    bar_cy = (by0 + by1) / 2.0 + 0.3 * k
    bar_w, bar_gap = 3.2 * k, 5.4 * k
    for x, h in zip([bar_cx - bar_gap, bar_cx, bar_cx + bar_gap], [9.2 * k, 15.8 * k, 11.4 * k], strict=True):
        ed.rounded_rectangle(
            [x - bar_w / 2, bar_cy - h / 2, x + bar_w / 2, bar_cy + h / 2], radius=bar_w / 2, fill=0
        )

    r, g, b, a = img.split()
    img = Image.merge("RGBA", (r, g, b, Image.composite(a, Image.new("L", (S, S), 0), erase)))

    spark = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    _four_point_star(ImageDraw.Draw(spark), sx + 0.5 * k, sy - 0.5 * k, 6.8 * k, 2.4 * k, color)
    img.alpha_composite(spark)
    return img.resize((px_size, px_size), Image.LANCZOS)


def main(out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    big = draw_app_icon(1024)
    big.save(out / "AppIcon.png")
    iconset = out / "AppIcon.iconset"
    iconset.mkdir(exist_ok=True)
    for s in (16, 32, 128, 256, 512):
        big.resize((s, s), Image.LANCZOS).save(iconset / f"icon_{s}x{s}.png")
        big.resize((s * 2, s * 2), Image.LANCZOS).save(iconset / f"icon_{s}x{s}@2x.png")
    r = subprocess.run(["iconutil", "-c", "icns", str(iconset), "-o", str(out / "AppIcon.icns")], capture_output=True)
    if r.returncode != 0:  # iconutil lỗi (vd. môi trường hạn chế) -> Pillow tự ghi icns
        big.save(out / "AppIcon.icns")

    # Biểu tượng thanh menu (template đơn sắc + bản màu đỏ khi đang ghi)
    draw_menubar_icon(18, (0, 0, 0, 255)).save(out / "MenuBarIcon.png")
    draw_menubar_icon(36, (0, 0, 0, 255)).save(out / "MenuBarIcon@2x.png")
    draw_menubar_icon(18, (255, 69, 58, 255)).save(out / "MenuBarIconRec.png")
    draw_menubar_icon(36, (255, 69, 58, 255)).save(out / "MenuBarIconRec@2x.png")


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "build/icon"))
