"""Gabungkan gambar jadi satu lembar. Pakai: sheet.py <keluaran.jpg> <kolom> <lebar> <gambar...>"""
import sys

from PIL import Image

out, cols, w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
ims = []
for p in sys.argv[4:]:
    a = Image.open(p).convert("RGBA")
    b = Image.new("RGBA", a.size, (60, 60, 66, 255))
    b.alpha_composite(a)
    ims.append(b.convert("RGB").resize((w, a.height * w // a.width), Image.LANCZOS))
h = max(i.height for i in ims)
s = Image.new("RGB", (cols * w, -(-len(ims) // cols) * h))
for k, i in enumerate(ims):
    s.paste(i, (k % cols * w, k // cols * h))
s.save(out, quality=92)
