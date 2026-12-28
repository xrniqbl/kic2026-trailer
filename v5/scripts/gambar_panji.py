"""Gambar panji: 2 desain KIC untuk arena dan 16 panji logo tim untuk lorong. Latar mengikuti layar stage (biru, garis miring, lengkung emas).

Pakai dari folder proyek: python v5/scripts/gambar_panji.py  -> v5/aset/panji/{kic0,kic1,tim00..tim15}.png
"""
import os

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

TIM = [("influence-rage", "INFLUENCE RAGE"), ("los", "LOS"), ("dominator-by-nemesis", "DOMINATOR"), ("kagendra", "KAGENDRA"),
       ("bigetron-by-vitality", "BIGETRON"), ("rex-regum-qeon", "RRQ"), ("boom-esports", "BOOM ESPORTS"), ("jgame-esports", "JGAME"),
       ("tnt-tropang-alab", "TNT TROPANG ALAB"), ("geekay-esports", "GEEKAY"), ("aurora-gaming", "AURORA"), ("roc-esports", "ROC ESPORTS"),
       ("natus-vincere", "NATUS VINCERE"), ("nongshim-redforce", "NONGSHIM REDFORCE"), ("team-stallions", "TEAM STALLIONS"), ("s8ul-esports", "S8UL")]
RESMI = {"los": "los.webp", "geekay-esports": "geekay.png"}      # berkas lebih besar dari situs tim sendiri
GELAP = {"roc-esports"}                                          # logo gelap diberi cahaya lebih terang di belakangnya
EMAS = ((255, 236, 170), (240, 150, 40))
S = 2                                                            # digambar dua kali lebih besar lalu dikecilkan, supaya tepinya halus


def latar(w, h, ungu=0.):
    """Biru stage dengan garis miring terang dan bukit biru di bawah."""
    y = (np.arange(h, dtype="f4") / h)[:, None, None]
    a = np.array([10, 14, 84], "f4") * (1 - ungu) + np.array([44, 12, 92], "f4") * ungu
    b = np.array([18, 62, 214], "f4") * (1 - ungu) + np.array([70, 40, 200], "f4") * ungu
    im = Image.fromarray(np.repeat(a + (b - a) * y ** 1.5, w, 1).astype("u1")).convert("RGBA")
    lapis = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(lapis)
    for x0, y0, tebal, warna in ((-.1, .26, .055, (40, 96, 255, 150)), (-.1, .345, .018, (84, 190, 255, 170)), (.45, .20, .030, (60, 120, 255, 110)),
                                 (-.1, .99, .060, (60, 150, 255, 170)), (.30, 1.0, .030, (110, 214, 255, 190))):
        x0, y0, tebal, dx, dy = x0 * w, y0 * h, tebal * h, w * 1.1, -w * .68
        d.polygon([(x0, y0), (x0 + dx, y0 + dy), (x0 + dx, y0 + dy + tebal), (x0, y0 + tebal)], fill=warna)
    d.ellipse([-.5 * w, .86 * h, 1.0 * w, 1.25 * h], fill=(20, 120, 235, 150))
    im.alpha_composite(lapis.filter(ImageFilter.GaussianBlur(1.2 * S)))
    return im


def pendar(im, cy, r, warna, k):
    w, h = im.size
    y, x = np.mgrid[0:h, 0:w].astype("f4")
    g = np.exp(-(((x - w / 2) ** 2 + (y - cy * h) ** 2) / (r * h) ** 2) * 1.6) * 255 * k
    q = Image.new("RGBA", (w, h), warna + (0,))
    q.putalpha(Image.fromarray(np.clip(g, 0, 255).astype("u1")))
    im.alpha_composite(q)


def lengkung(im, y0):
    """Pita emas melengkung seperti di layar stage."""
    w, h = im.size
    lap = Image.new("RGBA", im.size)
    d = ImageDraw.Draw(lap)
    for k, (amp, geser, tebal, warna) in enumerate(((.040, 0, .010, (255, 176, 60, 255)), (.030, .018, .005, (255, 214, 130, 230)), (.052, -.012, .003, (255, 150, 40, 220)))):
        p = [(w * i / 80, h * (y0 + geser + amp * np.sin(i / 80 * 3.6 + .5 + k * .4) - .035 * i / 80)) for i in range(81)]
        b = [(x, y + h * tebal * (.25 + .75 * np.sin(np.pi * i / 80))) for i, (x, y) in enumerate(p)]
        d.polygon(p + b[::-1], fill=warna)
    im.alpha_composite(lap)


def huruf(im, teks, cy, tinggi, warna, lebar=.84):
    """Teks di tengah, mengecil bila terlalu lebar. Mengembalikan tinggi hurufnya."""
    w, h = im.size
    f = ImageFont.truetype("assets/fonts/Anton-400.ttf", 400)
    x0, y0, x1, y1 = f.getbbox(teks)
    m = Image.new("L", (x1 - x0, y1 - y0))
    ImageDraw.Draw(m).text((-x0, -y0), teks, 255, f)
    k = min(tinggi * h / m.height, w * lebar / m.width)
    m = m.resize((round(m.width * k), round(m.height * k)), Image.LANCZOS)
    a, b = (np.array(c, "f4") for c in warna)
    g = np.linspace(0, 1, m.height)[:, None, None]
    isi = Image.fromarray(np.repeat(a * (1 - g) + b * g, m.width, 1).astype("u1")).convert("RGBA")
    isi.putalpha(m)
    p = round((w - m.width) / 2), round(cy * h - m.height / 2)
    s = Image.new("RGBA", im.size)
    s.paste((2, 6, 40, 200), (p[0], p[1] + round(h * .004)), m)
    im.alpha_composite(s.filter(ImageFilter.GaussianBlur(h * .004)))
    im.alpha_composite(isi, p)
    return m.height / h


def tempel(im, logo, cy, lebar, tinggi):
    w, h = im.size
    k = min(lebar * w / logo.width, tinggi * h / logo.height)
    q = logo.resize((round(logo.width * k), round(logo.height * k)), Image.LANCZOS)
    im.alpha_composite(q, (round((w - q.width) / 2), round(cy * h - q.height / 2)))


def isi(q, ambang=20):
    return q.crop(q.getchannel("A").point(lambda v: 255 if v > ambang else 0).getbbox())


def tajam(p):
    """Logo kecil dibesarkan dengan tepi dirapikan. Bentuk dan warnanya tidak diubah."""
    a = np.array(Image.open(p).convert("RGBA")).astype("f4") / 255
    k = max(1, round(1150 / max(a.shape[:2])))
    al = a[..., 3]
    w = cv2.GaussianBlur(al, (0, 0), 1.5)
    luar = cv2.GaussianBlur(a[..., :3] * al[..., None], (0, 0), 1.5) / np.maximum(w, 1e-3)[..., None]
    rgb = np.where(al[..., None] > .6, a[..., :3], luar).astype("f4")      # tepi tembus pandang tidak membawa warna hitam
    rgb, al = (cv2.resize(q, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC) for q in (rgb, al))
    if k > 1:
        for _ in range(2):
            rgb = np.clip(rgb + 1.1 * (rgb - cv2.GaussianBlur(rgb, (0, 0), k * .55)), 0, 1)
        rgb = cv2.bilateralFilter(rgb.astype("f4"), 0, .10, k * .8)
        al = np.clip((cv2.GaussianBlur(al, (0, 0), k * .35) - .5) * k * .9 + .5, 0, 1)
    return isi(Image.fromarray((np.clip(np.dstack([rgb, al]), 0, 1) * 255).astype("u1")))


def simpan(im, nama):
    im.convert("RGB").resize((im.width // S, im.height // S), Image.LANCZOS).save(f"v5/aset/panji/{nama}.png")


def main():
    for d in ("tim", "panji"):
        os.makedirs(f"v5/aset/{d}", exist_ok=True)
    kic = Image.open("assets/logo/kic_mask.png").convert("L")
    kic = kic.crop((0, 0, kic.width // 2, kic.height))
    putih = Image.new("RGBA", kic.size, (255, 255, 255, 0))
    putih.putalpha(kic)
    kic = isi(putih)
    sign, hok = (Image.open(f).convert("RGBA") for f in ("assets/stage/sign.png", "assets/logo/hok_white.png"))
    piala = isi(Image.open("renders/trophy/0104.png").convert("RGBA"))
    w, h = 700 * S, 2227 * S                                     # kain arena 1,1 x 3,5 m
    for n in (0, 1):
        im = latar(w, h, .75 * n)
        pendar(im, .42, .24, (255, 170, 70), .50)
        tempel(im, sign, .085, .74, .085)
        tempel(im, piala if n == 0 else kic, .39, .90 if n == 0 else .74, .42 if n == 0 else .34)
        lengkung(im, .645 if n == 0 else .60)
        t = huruf(im, "KIC 2026", .76, .13, EMAS)
        huruf(im, ("GRAND FINAL", "OURS TO TAKE")[n], .76 + t / 2 + .045, .042, ((255, 255, 255),) * 2)
        simpan(im, f"kic{n}")
    w, h = 700 * S, 2076 * S                                     # panji lorong 1,45 x 4,3 m
    for i, (slug, nama) in enumerate(TIM):
        logo = tajam(f"v5/riset/logo/resmi/{RESMI[slug]}" if slug in RESMI else f"v5/riset/logo/{slug}-hok.webp")
        logo.save(f"v5/aset/tim/{slug}.png")
        im = latar(w, h)
        pendar(im, .42, .24, (214, 226, 255) if slug in GELAP else (120, 170, 255), .95 if slug in GELAP else .60)
        tempel(im, kic, .085, .34, .10)
        tempel(im, logo, .42, .86, .36)
        lengkung(im, .70)
        huruf(im, nama, .80, .070, ((255, 255, 255),) * 2, .86)
        simpan(im, f"tim{i:02d}")
    s = Image.new("RGB", (9 * 215, 2 * 660), (30, 30, 34))
    for i, n in enumerate(["kic0", "kic1"] + [f"tim{i:02d}" for i in range(16)]):
        q = Image.open(f"v5/aset/panji/{n}.png")
        q.thumbnail((205, 650))
        s.paste(q, (i % 9 * 215 + 5, i // 9 * 660 + 5))
    s.save("v5/uji/panji.jpg", quality=92)
    print("PANJI selesai")


if __name__ == "__main__":
    main()
