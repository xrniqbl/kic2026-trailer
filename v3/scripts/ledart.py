"""Gambar layar LED stage, digambar sendiri mengikuti tata letak stage KIC 2026 di klip "Ours To Take".

Pakai dari folder proyek: python v3/scripts/ledart.py
Keluaran: assets/stage/{wall_bg,wall_fg,desk,panel,sign}.png
"""
import os

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT = "assets/stage"
os.makedirs(OUT, exist_ok=True)
ANTON = "assets/fonts/Anton-400.ttf"
rng = np.random.default_rng(8)


def cloud(w, h, cells, octaves=4):
    out, amp = np.zeros((h, w), np.float32), 1.
    for o in range(octaves):
        n = rng.random((max(2, cells * 2 ** o * h // w + 2), cells * 2 ** o + 2)).astype(np.float32)
        out += amp * cv2.resize(n, (w, h), interpolation=cv2.INTER_CUBIC)
        amp *= .5
    return (out - out.min()) / (out.max() - out.min())


def glow(a, s):
    return cv2.GaussianBlur(a, (0, 0), s)


def shape(w, h, pts, soft=0.):
    m = np.zeros((h, w), np.uint8)
    cv2.fillPoly(m, [np.array([(x * w * 16, y * h * 16) for x, y in pts], np.int32)], 255, cv2.LINE_AA, 4)
    m = m.astype(np.float32) / 255
    return glow(m, soft) if soft else m


def blend(img, mask, color):
    return img * (1 - mask[..., None]) + np.array(color, np.float32) * mask[..., None]


def ribbon(w, h, p, thick):
    """Pita melengkung (Bezier) yang meruncing di kedua ujung."""
    t = np.linspace(0, 1, 90)[:, None]
    p = [np.array(q, float) * (w, h) for q in p]
    c = (1 - t) ** 3 * p[0] + 3 * (1 - t) ** 2 * t * p[1] + 3 * (1 - t) * t * t * p[2] + t ** 3 * p[3]
    d = np.gradient(c, axis=0)
    n = np.stack([-d[:, 1], d[:, 0]], 1) / np.linalg.norm(d, axis=1)[:, None]
    k = (np.sin(np.pi * t) ** .8) * thick * h
    q = np.vstack([c + n * k, (c - n * k * .25)[::-1]])
    m = np.zeros((h, w), np.uint8)
    cv2.fillPoly(m, [(q * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
    return m.astype(np.float32) / 255


def words(s, height, font=ANTON, skew=0., track=0):
    f = ImageFont.truetype(font, 400)
    w = int(sum(f.getlength(c) + track for c in s)) + 80
    im = Image.new("L", (w, 640))
    d = ImageDraw.Draw(im)
    x = 40
    for c in s:
        d.text((x, 320), c, 255, f, anchor="lm")
        x += f.getlength(c) + track
    a = np.array(im)
    if skew:
        a = cv2.warpAffine(a, np.float32([[1, -skew, skew * 640], [0, 1, 0]]), (w + int(skew * 640), 640))
    ys, xs = np.where(a > 20)
    a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    return cv2.resize(a, (int(a.shape[1] * height / a.shape[0]), int(height)), interpolation=cv2.INTER_AREA).astype(np.float32) / 255


def paste(mask, a, x, y):
    h, w = a.shape
    x, y = int(x), int(y)
    mask[y:y + h, x:x + w] = np.maximum(mask[y:y + h, x:x + w], a[:mask.shape[0] - y, :mask.shape[1] - x])


def save(name, rgb, a=None):
    rgb = np.clip(rgb, 0, 255).astype(np.uint8)
    Image.fromarray(rgb if a is None else np.dstack([rgb, np.clip(a * 255, 0, 255).astype(np.uint8)])).save(f"{OUT}/{name}.png")


def background(w, h):
    x, y = np.meshgrid(np.linspace(0, 1, w, dtype=np.float32), np.linspace(0, 1, h, dtype=np.float32))
    c = cloud(w, h, 6)
    img = np.empty((h, w, 3), np.float32)
    img[:] = (10, 16, 104)
    img = blend(img, np.clip((1 - y) * .75 + .3 * (c - .5), 0, 1) * np.clip(1.15 - abs(x - .42) * 1.7, 0, 1), (46, 16, 98))
    img = blend(img, np.clip((x - .78) * 2.6, 0, 1) * np.clip(1 - y * 1.1, 0, 1) * .75, (6, 10, 46))
    img = blend(img, np.clip(y * 1.2 - .45 + .4 * (c - .5), 0, 1) * .8, (14, 52, 196))
    # sapuan cahaya biru di kiri dan kanan
    for p, s, col, k in ((((0, .52), (.17, .13), (.20, .16), (0, .68)), .020, (26, 70, 236), .85), (((0, .76), (.125, .49), (.135, .52), (0, .86)), .008, (46, 156, 255), .95),
                         (((0, .30), (.12, .02), (.16, .02), (0, .42)), .030, (30, 40, 190), .6), (((.80, 1), (1, .30), (1, .52), (.86, 1)), .012, (24, 74, 238), .9),
                         (((.84, 1), (1, .62), (1, .69), (.89, 1)), .006, (70, 190, 255), .95), (((.72, 1), (1, .06), (1, .16), (.76, 1)), .030, (30, 40, 200), .55),
                         (((.90, 1), (1, .82), (1, .90), (.94, 1)), .005, (90, 210, 255), .8)):
        img = blend(img, np.clip(shape(w, h, p, s * h) * k * (.75 + .5 * c), 0, 1), col)
    # bukit biru muda di bawah tulisan
    m = shape(w, h, [(.13, 1)] + [(.13 + .36 * t, 1 - .33 * np.sin(np.pi * t) ** .8) for t in np.linspace(0, 1, 60)] + [(.49, 1)], .004 * h)
    img = blend(img, m * np.clip(.35 + 1.5 * (y - .62), 0, .95), (16, 150, 236))
    m = shape(w, h, [(.50, 1)] + [(.50 + .32 * t, 1 - .22 * np.sin(np.pi * t)) for t in np.linspace(0, 1, 60)] + [(.82, 1)], .006 * h)
    img = blend(img, m * .55, (18, 96, 230))
    # titik dan garis halus seperti rasi
    dots = np.zeros((h, w), np.float32)
    P = np.stack([rng.uniform(.80, 1, 46) * w, rng.uniform(.05, .8, 46) * h], 1)
    for i, a in enumerate(P):
        cv2.circle(dots, (int(a[0]), int(a[1])), 3, 1, -1, cv2.LINE_AA)
        for b in P[i + 1:]:
            if np.hypot(*(a - b)) < .20 * h:
                cv2.line(dots, tuple(int(v) for v in a), tuple(int(v) for v in b), .35, 1, cv2.LINE_AA)
    return img + dots[..., None] * np.array((60, 110, 210)) * .7


def foreground(w, h):
    rgb, al = np.zeros((h, w, 3), np.float32), np.zeros((h, w), np.float32)

    def over(col, a):
        nonlocal rgb, al
        out = a + al * (1 - a)
        rgb = (np.asarray(col, np.float32) * a[..., None] + rgb * (al * (1 - a))[..., None]) / np.maximum(out, 1e-4)[..., None]
        al = out
    # huruf emas HONOR OF KINGS
    t = words("HONOR OF KINGS", 640, track=8)
    t = cv2.resize(t, (int(.695 * w), int(.64 * h)), interpolation=cv2.INTER_AREA)
    m = np.zeros((h, w), np.float32)
    paste(m, t, .150 * w, .20 * h)
    c = cloud(w, h, 14)
    y = np.clip((np.linspace(0, 1, h, dtype=np.float32)[:, None] - .20) / .64, 0, 1)
    g = np.array((222, 138, 34)) * (1 - y[..., None]) + np.array((246, 182, 74)) * y[..., None]
    g = g * (.72 + .50 * c[..., None]) + np.array((70, 58, 40)) * np.clip(y * 1.6 - .9, 0, 1)[..., None]
    over((120, 60, 20), glow(m, 14) * .55)
    over(g, m)
    e = np.clip(m - cv2.erode(m, np.ones((5, 5))), 0, 1)
    over((255, 226, 160), e * .55)
    # pita emas
    for p, k in ((((.045, .97), (.15, .62), (.25, .60), (.335, .74)), .022), (((.09, .95), (.20, .64), (.30, .70), (.36, .80)), .034), (((.36, .86), (.43, .62), (.50, .66), (.60, .84)), .030),
                 (((.10, .99), (.22, .78), (.30, .76), (.36, .84)), .012), (((.58, .97), (.70, .93), (.77, .80), (.83, .66)), .022), (((.60, .99), (.70, .97), (.79, .86), (.87, .74)), .010)):
        a = ribbon(w, h, p, k)
        over((255, 170, 60), glow(a, 10) * .4)
        over((250, 190, 92), a * .94)
    # piala dari model 3D sendiri
    cup = Image.open("renders/trophy/0136.png").convert("RGBA")
    cup = cup.crop(cup.getbbox()).rotate(14, Image.BICUBIC, expand=True)
    k = .93 * h / cup.height
    cup = np.array(cup.resize((int(cup.width * k), int(cup.height * k)), Image.LANCZOS)).astype(np.float32)
    x0, y0 = int(.330 * w - cup.shape[1] / 2), int(.055 * h)
    ch, cw = cup.shape[:2]
    a = np.zeros((h, w), np.float32)
    col = np.zeros((h, w, 3), np.float32)
    a[y0:y0 + ch, x0:x0 + cw], col[y0:y0 + ch, x0:x0 + cw] = (cup[..., 3] / 255)[:h - y0], cup[:h - y0, :, :3]
    over((30, 16, 30), glow(a, 26) * .45)
    over(col * np.array((1.12, .98, .86)) + 8, a)
    # lambang KIC | 2026 INDONESIA
    kic = cv2.imread("assets/logo/kic_mask.png", cv2.IMREAD_UNCHANGED)
    kic = kic[..., 3] if kic.ndim == 3 and kic.shape[2] == 4 else kic if kic.ndim == 2 else kic[..., 0]
    kic = kic[:, :kic.shape[1] // 2]      # paruh kanan berkas berisi siluet polos
    ys, xs = np.where(kic > 100)
    kic = kic[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    H = int(.44 * h)
    kic = cv2.resize(kic, (int(kic.shape[1] * H / kic.shape[0]), H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    m = np.zeros((h, w), np.float32)
    x = .588 * w
    paste(m, kic, x, .34 * h)
    x += kic.shape[1] + .012 * w
    cv2.rectangle(m, (int(x), int(.42 * h)), (int(x + .0012 * w), int(.60 * h)), 1, -1)
    paste(m, words("2026", .135 * h, track=6), x + .008 * w, .425 * h)
    paste(m, words("INDONESIA", .115 * h, track=6), x + .002 * w, .60 * h)
    over((20, 40, 90), np.clip(glow(m, 12) * 1.3, 0, 1) * .75)
    over((226, 240, 255), m)
    return rgb, al


def desk(w=2000, h=360):
    x, y = np.meshgrid(np.linspace(0, 1, w, dtype=np.float32), np.linspace(0, 1, h, dtype=np.float32))
    c = cloud(w, h, 5)
    img = np.empty((h, w, 3), np.float32)
    img[:] = (22, 84, 214)
    img = blend(img, np.clip(1 - y + .3 * (c - .5), 0, 1) * .5, (38, 44, 176))
    for s in (0, 1):
        f = (lambda q: [(1 - a, b) for a, b in q]) if s else (lambda q: q)
        for q, col in (([(0, .10), (.08, .30), (.17, .75), (.20, 1), (.13, 1), (.08, .62), (0, .34)], (112, 214, 248)), ([(0, .52), (.06, .72), (.10, 1), (.02, 1), (0, .86)], (62, 170, 240)),
                       ([(.05, 0), (.13, .22), (.21, .70), (.235, 1), (.215, 1), (.17, .62), (.10, .20), (.02, 0)], (150, 230, 255)), ([(.16, 0), (.20, .22), (.25, .62), (.20, .40), (.13, 0)], (58, 150, 236))):
            img = blend(img, shape(w, h, f(q), 1.2) * .85, col)
    m = np.zeros((h, w), np.float32)
    a, b, t = words("WE ARE", .36 * h, skew=.22, track=4), words("CHAMPIONS", .44 * h, skew=.22, track=2), words("THE", .20 * h, skew=.22, track=2)
    paste(m, a, .385 * w, .08 * h)
    paste(m, b, .375 * w, .49 * h)
    paste(m, t, .315 * w, .52 * h)
    z = shape(w, h, [(.46, .50), (.60, .36), (.585, .30), (.73, .18), (.61, .40), (.63, .455)])
    img = blend(img, z, (190, 226, 60))
    img = blend(img, glow(m, 8) * .35, (10, 30, 110))
    return blend(img, m, (222, 236, 250))


def panel(w=1600, h=420):
    img = np.empty((h, w, 3), np.float32)
    img[:] = (9, 24, 96)
    c = cloud(w, h, 5)
    for q, col in (([(.02, 0), (.13, 0), (.34, 1), (.20, 1)], (30, 88, 240)), ([(0, .45), (.14, 1), (0, 1)], (34, 74, 214)), ([(.62, 0), (.72, 0), (.98, 1), (.86, 1)], (18, 50, 170))):
        img = blend(img, shape(w, h, q, 2) * (.7 + .4 * c), col)
    return img * (.8 + .4 * c[..., None])


W, H_ = 6000, 1200
save("wall_bg", background(W // 2, H_ // 2))
save("wall_fg", *foreground(W, H_))
save("desk", desk())
save("panel", panel())
# papan nama: simbol dan tulisan logo berdampingan. Bentuk hurufnya dijiplak dari logo di akhir klip.
if not os.path.exists("assets/logo/hok_word.png"):
    f = np.array(Image.open("v3/test/mv/big/end_172.8.png").convert("L")).astype(np.float32)[350:600, 720:1240]
    f = cv2.GaussianBlur(cv2.resize(f, None, fx=6, fy=6, interpolation=cv2.INTER_CUBIC), (0, 0), 3)
    f = np.clip((f - 110) / 24 + .5, 0, 1)
    ys, xs = np.where(f > .5)
    f = f[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    Image.fromarray(np.dstack([np.full((*f.shape, 3), 255, np.uint8), (f * 255).astype(np.uint8)])).save("assets/logo/hok_word.png")
word, logo = Image.open("assets/logo/hok_word.png"), Image.open("assets/logo/hok_white.png").convert("RGBA")
logo = logo.crop(logo.getbbox())
logo = logo.resize((int(logo.width * word.height / logo.height), word.height), Image.LANCZOS)
m = Image.new("L", (logo.width + word.width + 60, word.height + 8))
m.paste(logo.split()[3], (0, 4))
m.paste(word.split()[3], (logo.width + 56, 4))
Image.merge("RGBA", [Image.new("L", m.size, 255)] * 3 + [m]).save(f"{OUT}/sign.png")
bg = cv2.resize(np.array(Image.open(f"{OUT}/wall_bg.png")).astype(np.float32), (W, H_))
fg = np.array(Image.open(f"{OUT}/wall_fg.png")).astype(np.float32)
a = fg[..., 3:] / 255
Image.fromarray((bg * (1 - a) + fg[..., :3] * a).astype(np.uint8)).resize((1920, 384), Image.LANCZOS).save("v3/test/wall.jpg", quality=92)
Image.open(f"{OUT}/desk.png").save("v3/test/desk.jpg")
print("layar jadi")
