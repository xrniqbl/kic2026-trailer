import sys, glob
from PIL import Image
out, cols, w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
f = [x for d in sys.argv[4:] for x in sorted(glob.glob(d))]
print(len(f), "gambar")
h = w * 9 // 16
s = Image.new("RGB", (cols * w, h * -(-len(f) // cols)))
for i, x in enumerate(f): s.paste(Image.open(x).convert("RGB").resize((w, h)), (i % cols * w, i // cols * h))
s.save(out, quality=90)
