#!/usr/bin/env python3
"""Regenera favicons, logo, mascota e imagen social desde assets/src/kookye-cat.png.
Requiere: pillow y, para la imagen social, las TTF de Archivo 800 y JetBrains Mono 700 en /tmp/fonts (ver README)."""
import os
from PIL import Image, ImageDraw, ImageFont

OUT = "assets/img"; os.makedirs(OUT, exist_ok=True)
src = Image.open("assets/src/kookye-cat.png").convert("RGBA")
FULL = (262, 76, 1010, 1176); HEAD = (258, 76, 852, 672)

def square(box, pad=0.0, size=None):
    x0, y0, x1, y1 = box; w, h = x1 - x0, y1 - y0; s = int(max(w, h) * (1 + pad))
    c = Image.new("RGBA", (s, s), (0, 0, 0, 0)); c.alpha_composite(src.crop(box), ((s - w) // 2, (s - h) // 2))
    return c.resize((size, size), Image.NEAREST if size and size < 64 else Image.LANCZOS) if size else c

head = square(HEAD, 0.04)
for s in (16, 32, 48): square(HEAD, 0.04, s).save(f"{OUT}/favicon-{s}.png")
head.save(f"{OUT}/favicon.ico", sizes=[(16, 16), (32, 32), (48, 48)])
for s in (192, 512): square(FULL, 0.10, s).save(f"{OUT}/icon-{s}.png")
ap = Image.new("RGBA", (180, 180), (0, 0, 0, 255)); ap.alpha_composite(square(FULL, 0.28, 180)); ap.convert("RGB").save(f"{OUT}/apple-touch-icon.png")

logo = src.crop(FULL)
for h, name in ((120, "logo"), (240, "logo-2x")):
    l = logo.resize((round(logo.width * h / logo.height), h), Image.LANCZOS); l.save(f"{OUT}/{name}.png"); l.save(f"{OUT}/{name}.webp", quality=92)
logo.resize((560, round(logo.height * 560 / logo.width)), Image.LANCZOS).save(f"{OUT}/mascot.webp", quality=90)

# Imagen para redes 1200x630
W, H = 1200, 630; og = Image.new("RGB", (W, H), (0, 0, 0)); d = ImageDraw.Draw(og)
for gx in range(0, W, 40): d.line([(gx, 0), (gx, H)], fill=(12, 14, 20))
for gy in range(0, H, 40): d.line([(0, gy), (W, gy)], fill=(12, 14, 20))
cat = logo.resize((round(logo.width * 560 / logo.height), 560), Image.LANCZOS)
sh = Image.new("RGBA", cat.size, (10, 108, 255, 60)); sh.putalpha(cat.getchannel("A").point(lambda v: 70 if v > 0 else 0))
x = W - cat.width - 50
og.paste(sh, (x + 14, 35 + 14), sh); og.paste(cat, (x, 35), cat)
big = ImageFont.truetype("/tmp/fonts/archivo-latin-800-normal.ttf", 112)
mono = ImageFont.truetype("/tmp/fonts/jetbrains-mono-latin-700-normal.ttf", 30)
d.text((70, 170), "Kookye Cat", font=big, fill=(255, 255, 255)); d.text((70, 285), "News", font=big, fill=(10, 108, 255))
d.text((72, 440), "Noticias de videojuegos en español", font=mono, fill=(160, 170, 190)); d.text((72, 488), "kookyecat.es", font=mono, fill=(10, 108, 255))
og.save(f"{OUT}/og-image.png", optimize=True)
print("assets generados en", OUT)
