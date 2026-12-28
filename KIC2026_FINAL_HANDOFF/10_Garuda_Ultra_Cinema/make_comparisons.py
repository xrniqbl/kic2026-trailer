"""True-sRGB Per-Scene Side-by-Side Comparison Builder (Pillow, NO double AgX)."""
import os
from PIL import Image, ImageDraw, ImageFont

BASE = r"C:\Users\Iqbal\Documents\kic2026-trailer\KIC2026_FINAL_HANDOFF"
BEFORE_DIR = os.path.join(BASE, "08_Garuda_Final")
AFTER_DIR = os.path.join(BASE, "10_Garuda_Ultra_Cinema")

SCENES = [
    ("Langit-032.png", "Ultra-01-Langit-032.png", "Banding-01-Langit.png", "SCENE 1: LANGIT & LOGO HOK (f32)"),
    ("Monas-250.png", "Ultra-02-Monas-250.png", "Banding-02-Monas-Kota.png", "SCENE 2: MONAS & SCBD GOLDEN HOUR (f250)"),
    ("Senayan-440.png", "Ultra-03-Senayan-440.png", "Banding-03-Senayan.png", "SCENE 3: TENNIS INDOOR SENAYAN (f440)"),
    ("Potret-440.png", "Ultra-04-Potret-440.png", "Banding-04-Potret-Garuda.png", "SCENE 4: CLOSE-UP GARUDA (f440)"),
]

def get_font(size):
    for p in (r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\arialbd.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

def make_pair(before_name, after_name, title, cell_w=960, cell_h=540):
    b_img = Image.open(os.path.join(BEFORE_DIR, before_name)).convert("RGB").resize((cell_w, cell_h), Image.Resampling.LANCZOS)
    a_img = Image.open(os.path.join(AFTER_DIR, after_name)).convert("RGB").resize((cell_w, cell_h), Image.Resampling.LANCZOS)

    pad, gap, hdr = 18, 14, 52
    W = pad * 2 + cell_w * 2 + gap
    H = hdr + pad + cell_h + pad
    canvas = Image.new("RGB", (W, H), (14, 17, 24))
    draw = ImageDraw.Draw(canvas)
    f_title = get_font(22)
    f_tag = get_font(18)

    draw.text((pad, 14), title, fill=(242, 200, 118), font=f_title)
    draw.text((pad + cell_w - 285, 17), "SEBELUM (08_Garuda_Final)", fill=(175, 185, 200), font=f_tag)
    draw.text((pad + cell_w + gap + 8, 17), "SESUDAH (10_Ultra_Cinema)", fill=(130, 225, 175), font=f_tag)

    canvas.paste(b_img, (pad, hdr))
    canvas.paste(a_img, (pad + cell_w + gap, hdr))
    return canvas

rows = []
for b, a, out_name, title in SCENES:
    pair = make_pair(b, a, title, cell_w=800, cell_h=450)
    out_path = os.path.join(AFTER_DIR, out_name)
    pair.save(out_path, optimize=True)
    print("SAVED:", out_path, pair.size)
    rows.append(pair.resize((1280, int(1280 * pair.height / pair.width)), Image.Resampling.LANCZOS))

gap = 10
total_h = sum(r.height for r in rows) + gap * (len(rows) - 1)
sheet = Image.new("RGB", (1280, total_h), (8, 10, 14))
y = 0
for r in rows:
    sheet.paste(r, (0, y))
    y += r.height + gap
sheet_path = os.path.join(AFTER_DIR, "Perbandingan-Semua-Scene.png")
sheet.save(sheet_path, optimize=True)
print("SAVED_SHEET:", sheet_path, sheet.size)
