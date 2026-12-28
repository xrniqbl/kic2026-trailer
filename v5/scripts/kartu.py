"""Sisi belakang kertas foto di ending: ajakan nonton. Pakai: python v5/scripts/kartu.py (dari folder proyek)"""
from PIL import Image, ImageDraw, ImageFont

W, H, M = 2480, 1960, 190
WHITE, GOLD, SOFT = (250, 248, 240), (255, 200, 92), (196, 212, 245)
F = lambda n, s: ImageFont.truetype(f"assets/fonts/{n}.ttf", s)
im = Image.new("RGB", (W, H), (13, 32, 92))
grain = Image.effect_noise((W, H), 16).convert("RGB")
im = Image.blend(im, grain, .05)
d = ImageDraw.Draw(im)
d.rectangle((70, 70, W - 70, H - 70), outline=GOLD, width=5)


def logo(path, h, right=None, left=None, y=0):
    g = Image.open(path).convert("RGBA")
    g = g.crop(g.getchannel("A").getbbox())
    g = g.resize((round(g.width * h / g.height), h), Image.LANCZOS)
    im.paste(g, (left if left is not None else right - g.width, y), g)
    return g.width


def fit(text, font, width):
    s = 100
    return F(font, int(s * width / d.textlength(text, F(font, s))))


# lambang di kiri tulisan, dengan perbandingan ukuran seperti logo resmi di layar stage
lebar = logo("assets/logo/hok_white.png", 300, left=M, y=150)
logo("assets/logo/hok_word.png", 250, left=M + lebar + 22, y=172)
logo("assets/logo/hokbdg_white.png", 300, right=W - M, y=150)
a = F("Anton-400", 250)
d.text((M, 760), "GRAND FINAL", font=a, fill=WHITE, anchor="ls")
b = fit("KIC 2026", "Anton-400", d.textlength("GRAND FINAL", a) * 1.18)
d.text((M, 760 + 90 + b.size * .87), "KIC 2026", font=b, fill=GOLD, anchor="ls")
y = 760 + 90 + b.size * .87 + 75
d.line((M, y, W - M, y), fill=GOLD, width=5)
d.text((M, y + 150), "Minggu, 10 Januari 2027", font=F("Poppins-700", 118), fill=WHITE, anchor="ls")
d.text((M, y + 270), "Tennis Indoor Senayan, Jakarta", font=F("Poppins-600", 84), fill=SOFT, anchor="ls")
d.text((M, H - 170), "Nonton bareng HOK Bandung", font=F("Poppins-700", 84), fill=GOLD, anchor="ls")
d.text((W - M, H - 170), "hokbandung.id", font=F("Poppins-700", 84), fill=WHITE, anchor="rs")
g = F("Poppins-800", 74)
bw = d.textlength("GRATIS MASUK", g) + 90
d.rectangle((W - M - bw, y - 203, W - M, y - 75), fill=GOLD)
d.text((W - M - bw / 2, y - 139), "GRATIS MASUK", font=g, fill=(13, 32, 92), anchor="mm")
print("batas bawah teks", round(y + 270), "dari", H)
im.save("v5/aset/kartu.jpg", quality=95)
