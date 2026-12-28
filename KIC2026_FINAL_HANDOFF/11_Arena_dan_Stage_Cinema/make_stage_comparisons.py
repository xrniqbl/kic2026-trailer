"""True-sRGB Per-Scene Side-by-Side Comparison Builder for Arena & Stage (Pillow)."""
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = r"C:\Users\Iqbal\Documents\kic2026-trailer"
OUT = os.path.join(ROOT, "KIC2026_FINAL_HANDOFF", "11_Arena_dan_Stage_Cinema")
REF_PHOTO = r"C:/Users/Iqbal/.gemini/antigravity/brain/b28647ba-9d9a-4059-ba04-a4b32b38bb17/.user_uploaded/media_1798456551321_4945bb76.jpg"

PAIRS = [
    (os.path.join(ROOT, "v5", "hasil_final", "arena", "00080.jpg"),
     os.path.join(OUT, "Sesudah-Arena-080.png"),
     "Banding-Arena-Masuk.png",
     "SCENE A: PENGUNJUNG MASUK TENNIS INDOOR SENAYAN (f80)",
     "SEBELUM (arena/00080.jpg)", "SESUDAH (Cycles Cinema)"),
    (os.path.join(ROOT, "v5", "hasil_final", "panggung", "00200.jpg"),
     os.path.join(OUT, "Sesudah-Stage-Wide-200.png"),
     "Banding-Stage-Wide.png",
     "SCENE B: DALAM STAGE KIC (MENGIKUTI FOTO REFERENSI)",
     "SEBELUM (panggung/00200.jpg)", "SESUDAH (Stage Redesign Cycles)"),
    (REF_PHOTO,
     os.path.join(OUT, "Sesudah-Stage-Garuda.png"),
     "Banding-Stage-Garuda.png",
     "SCENE C: GARUDA TERBANG DI DALAM STAGE + WING TRAILS",
     "REFERENSI FOTO ASLI", "SESUDAH (Garuda + Stage Cinema)"),
]

def get_font(sz):
    for p in (r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\arialbd.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()

rows = []
for b_path, a_path, out_name, title, l_tag, r_tag in PAIRS:
    cw, ch, pad, gap, hdr = 800, 450, 18, 14, 72
    canvas = Image.new("RGB", (pad * 2 + cw * 2 + gap, hdr + ch + pad), (12, 15, 22))
    draw = ImageDraw.Draw(canvas)
    ft, fg = get_font(22), get_font(16)
    draw.text((pad, 10), title, fill=(242, 200, 118), font=ft)
    draw.text((pad, 43), l_tag, fill=(175, 185, 205), font=fg)
    draw.text((pad + cw + gap, 43), r_tag, fill=(120, 228, 175), font=fg)
    bi = Image.open(b_path).convert("RGB").resize((cw, ch), Image.Resampling.LANCZOS)
    ai = Image.open(a_path).convert("RGB").resize((cw, ch), Image.Resampling.LANCZOS)
    canvas.paste(bi, (pad, hdr))
    canvas.paste(ai, (pad + cw + gap, hdr))
    op = os.path.join(OUT, out_name)
    canvas.save(op, optimize=True)
    print("SAVED:", op, canvas.size)
    rows.append(canvas.resize((1280, int(1280 * canvas.height / canvas.width)), Image.Resampling.LANCZOS))

gap = 10
sheet = Image.new("RGB", (1280, sum(r.height for r in rows) + gap * (len(rows) - 1)), (8, 10, 14))
y = 0
for r in rows:
    sheet.paste(r, (0, y))
    y += r.height + gap
sp = os.path.join(OUT, "Perbandingan-Arena-dan-Stage.png")
sheet.save(sp, optimize=True)
print("SAVED_SHEET:", sp, sheet.size)
