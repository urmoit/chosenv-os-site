#!/usr/bin/env python3
"""Draw a title card (1200x630, the size link previews use) for every blog post
that has none yet: blog/images/covers/<slug>.jpg. A post's own `image:` still
wins for link previews; the card is what the post list and previews show for a
release with no screenshot of its own.

Needs Pillow (a development tool only: the site build reads the finished
images). Existing cards are kept unless --force, so a card never changes under
a published post by accident.

Usage:  python scripts/blog_covers.py [--force]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build as B  # noqa: E402
import blog  # noqa: E402
from PIL import Image, ImageDraw, ImageFilter, ImageFont  # noqa: E402

W, H = 1200, 630
FONTS = {
    "bold": ("segoeuib.ttf", "C:/Windows/Fonts/segoeuib.ttf", "DejaVuSans-Bold.ttf",
             "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    "regular": ("segoeui.ttf", "C:/Windows/Fonts/segoeui.ttf", "DejaVuSans.ttf",
                "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
}


def font(kind: str, size: int):
    for name in FONTS[kind]:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size)


def wrap(draw: ImageDraw.ImageDraw, text: str, f, width: int) -> list[str]:
    lines, cur = [], ""
    for word in text.split():
        trial = f"{cur} {word}".strip()
        if draw.textlength(trial, font=f) <= width or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    return lines + ([cur] if cur else [])


def card(post: blog.Post, name: str) -> Image.Image:
    wall = Image.open(B.ROOT / "assets" / "wallpapers" / "silk-dark.jpg").convert("RGB")
    scale = max(W / wall.width, H / wall.height)
    wall = wall.resize((round(wall.width * scale), round(wall.height * scale)), Image.LANCZOS)
    wall = wall.crop(((wall.width - W) // 2, (wall.height - H) // 2, (wall.width - W) // 2 + W, (wall.height - H) // 2 + H))
    img = Image.blend(wall, Image.new("RGB", (W, H), (14, 16, 22)), 0.55).filter(ImageFilter.GaussianBlur(2))
    shade = Image.linear_gradient("L").rotate(90).resize((W, H))      # darker on the left, under the text
    img = Image.composite(Image.new("RGB", (W, H), (10, 12, 18)), img, shade.point(lambda v: int(v * 0.75)))
    logo = Image.open(B.ROOT / "assets" / "brand" / "logo-512.png").convert("RGBA").resize((300, 300), Image.LANCZOS)
    img.paste(logo, (W - 300 - 70, (H - 300) // 2), logo)
    d = ImageDraw.Draw(img)
    small, big, meta = font("bold", 30), font("bold", 64), font("regular", 30)
    d.text((72, 70), name.upper(), font=small, fill=(96, 205, 255))
    kicker = "Development drop" if post.heading.lower() == "development" else post.heading
    d.text((72, 118), kicker, font=meta, fill=(200, 208, 220))
    lines = wrap(d, post.title, big, W - 72 - 430)[:4]
    y = H - 110 - len(lines) * 76
    for line in lines:
        d.text((72, y), line, font=big, fill=(255, 255, 255))
        y += 76
    d.text((72, H - 92), blog.long_date(post.date), font=meta, fill=(200, 208, 220))
    return img


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--force", action="store_true", help="redraw cards that exist")
    args = ap.parse_args()
    errors: list[str] = []
    posts = blog.load_posts(errors)
    for e in errors:
        print(f"ERROR: {e}", file=sys.stderr)
    name = B.load_project()["name"]
    blog.COVERS.mkdir(parents=True, exist_ok=True)
    for p in posts:
        out = blog.COVERS / f"{p.slug}.jpg"
        if out.exists() and not args.force:
            continue
        card(p, name).save(out, quality=88, optimize=True, progressive=True)
        print(f"drew {out.relative_to(B.ROOT).as_posix()}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
