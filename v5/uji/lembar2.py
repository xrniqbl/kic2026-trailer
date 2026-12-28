import sys
from PIL import Image
keluar, k, w, *L = sys.argv[1:]
k, w = int(k), int(w); h = w * 9 // 16
S = Image.new("RGB", (w * k, h * -(-len(L) // k)))
for i, n in enumerate(L): S.paste(Image.open(n).convert("RGB").resize((w, h), Image.LANCZOS), (i % k * w, i // k * h))
S.save(keluar, quality=91); print(S.size)
