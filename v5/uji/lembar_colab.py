"""Susun gambar uji dari Colab menjadi satu lembar. Pakai: python v5/uji/lembar_colab.py <keluaran.jpg> <gambar> [gambar ...]"""
import sys
from PIL import Image
P = sys.argv[2:]
s = Image.new("RGB", (1920, 540 * -(-len(P) // 2)))
for i, f in enumerate(P):
    s.paste(Image.open(f).convert("RGB").resize((960, 540), Image.LANCZOS), (i % 2 * 960, i // 2 * 540))
s.save(sys.argv[1], quality=93)
print("LEMBAR", len(P))
