"""Compose the exact-ratio (1900x1502, 0.620:0.490) Blue-Theme Silhouette Bus 'COMING SOON / 10 JANUARI 2027' poster."""
import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

ROOT = r"C:\Users\Iqbal\Documents\kic2026-trailer"
OUT_DIR = os.path.join(ROOT, "KIC2026_FINAL_HANDOFF", "12_Perbaikan_OpsiA_HD")
os.makedirs(OUT_DIR, exist_ok=True)

BG_PATH = r"C:\Users\Iqbal\.gemini\antigravity\brain\b28647ba-9d9a-4059-ba04-a4b32b38bb17\esports_bus_teaser_bg_1798458588403.jpg"
REF_POSTER = r"C:\Users\Iqbal\.gemini\antigravity\brain\b28647ba-9d9a-4059-ba04-a4b32b38bb17\.user_uploaded\media_1798457975915_a9bcef41.jpg"
HOK_ICON = os.path.join(ROOT, "assets", "logo", "hok_white.png")
HOK_WORD = os.path.join(ROOT, "assets", "logo", "hok_word.png")
KIC_MASK = os.path.join(ROOT, "assets", "logo", "kic_mask.png")
FONT_TITLE = os.path.join(ROOT, "assets", "fonts", "Anton-400.ttf")
FONT_SUB = os.path.join(ROOT, "assets", "fonts", "Poppins-700.ttf")

W, H = 1900, 1502  # Exact ratio 0.620 / 0.490 = 1.2650


def build_background():
    bg = Image.open(BG_PATH).convert("RGB")
    bw, bh = bg.size
    # Center-crop horizontally to match 1.265 aspect ratio, leaving full height
    target_ratio = W / H
    crop_w = min(bw, int(round(bh * target_ratio)))
    x0 = (bw - crop_w) // 2
    bg = bg.crop((x0, 0, x0 + crop_w, bh)).resize((W, H), Image.LANCZOS)

    # Shift artwork slightly up (~90 px) so the bottom floor gives clean breathing room for text
    shift = 88
    canvas = Image.new("RGB", (W, H), (3, 9, 25))
    canvas.paste(bg.crop((0, 18, W, H)), (0, -shift + 18))
    # Smoothly mirror-extend bottom dark reflective floor into the gap
    strip_src = bg.crop((0, H - 150, W, H)).transpose(Image.FLIP_TOP_BOTTOM).resize((W, shift + 28), Image.LANCZOS)
    strip_arr = np.asarray(strip_src, dtype=np.float32) * 0.58
    # Darken smoothly toward very bottom edge
    grad = np.linspace(1.0, 0.35, strip_arr.shape[0])[:, None, None]
    strip_arr = np.clip(strip_arr * grad, 0, 255).astype(np.uint8)
    canvas.paste(Image.fromarray(strip_arr), (0, H - shift - 28))

    arr = np.asarray(canvas, dtype=np.float32)

    # Subtle mysterious silhouette darkening on the interior bus windshield (preserve headlights & blue rim!)
    yy, xx = np.mgrid[0:H, 0:W]
    nx = (xx - W * 0.50) / (W * 0.135)
    ny = (yy - H * 0.545) / (H * 0.175)
    windshield_mask = np.exp(-(nx ** 2 + ny ** 2) * 1.45)
    windshield_mask = np.clip((windshield_mask - 0.12) / 0.88, 0.0, 1.0)
    # Keep bright headlights/blue rim untouched (protect pixels with high luminance)
    lum = (0.2126 * arr[..., 0] + 0.7152 * arr[..., 1] + 0.0722 * arr[..., 2]) / 255.0
    darken_amt = windshield_mask * 0.78 * np.clip(1.0 - lum * 1.15, 0.0, 1.0)
    # Tint very slightly deep midnight navy
    arr[..., 0] = arr[..., 0] * (1.0 - darken_amt) + 2.0 * darken_amt
    arr[..., 1] = arr[..., 1] * (1.0 - darken_amt) + 6.0 * darken_amt
    arr[..., 2] = arr[..., 2] * (1.0 - darken_amt) + 18.0 * darken_amt

    # Enhance bottom text legibility with a soft vignette band
    bot_fade = np.clip((yy - H * 0.74) / (H * 0.24), 0.0, 1.0) ** 1.45
    bot_darken = 0.62 * bot_fade
    arr[..., 0] = arr[..., 0] * (1.0 - bot_darken) + 3.0 * bot_darken
    arr[..., 1] = arr[..., 1] * (1.0 - bot_darken) + 9.0 * bot_darken
    arr[..., 2] = arr[..., 2] * (1.0 - bot_darken) + 26.0 * bot_darken

    # Soft corner vignette for crisp corner logos
    cx = (xx - W * 0.5) / (W * 0.55)
    cy = (yy - H * 0.5) / (H * 0.55)
    vig = np.clip((cx ** 2 + cy ** 2 - 0.65) * 0.32, 0.0, 0.48)
    arr *= (1.0 - vig[..., None])

    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
    return out


def extract_kgs_logo():
    ref = np.asarray(Image.open(REF_POSTER).convert("RGB"))
    # Top-right region measured earlier: y in [18..122], x in [935..1012]
    crop = ref[18:122, 938:1012].astype(np.float32)
    lum = crop.max(axis=2)
    # Clean anti-aliased luminance alpha key to pure white RGBA
    alpha = np.clip((lum - 48.0) / 145.0, 0.0, 1.0)
    alpha = (alpha ** 1.15 * 255.0).astype(np.uint8)
    # Trim empty margins
    ys, xs = np.where(alpha > 15)
    alpha = alpha[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    rgba = np.zeros((*alpha.shape, 4), dtype=np.uint8)
    rgba[..., :3] = 248
    rgba[..., 3] = alpha
    im = Image.fromarray(rgba, mode="RGBA")
    # Upscale cleanly with slight sharpen
    th = 112
    tw = int(round(im.width * (th / im.height)))
    im = im.resize((tw, th), Image.LANCZOS)
    return im


def place_hok_logo(canvas, x, y, target_h=92):
    icon = Image.open(HOK_ICON).convert("RGBA")
    word = Image.open(HOK_WORD).convert("RGBA")
    # Make sure alpha is crisp white
    for im in (icon, word):
        arr = np.asarray(im).copy()
        a = arr[..., 3]
        arr[..., :3] = 250
        arr[..., 3] = a
        if im is icon:
            icon = Image.fromarray(arr)
        else:
            word = Image.fromarray(arr)
    ih = target_h
    iw = int(round(icon.width * (ih / icon.height)))
    icon = icon.resize((iw, ih), Image.LANCZOS)

    wh = int(round(target_h * 0.78))
    ww = int(round(word.width * (wh / word.height)))
    word = word.resize((ww, wh), Image.LANCZOS)

    gap = 18
    total_w, total_h = iw + gap + ww, max(ih, wh)
    grp = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
    grp.alpha_composite(icon, (0, (total_h - ih) // 2))
    grp.alpha_composite(word, (iw + gap, (total_h - wh) // 2 + 2))

    # Subtle blue-dark drop shadow
    sh = Image.new("RGBA", (total_w + 16, total_h + 16), (0, 0, 0, 0))
    sa = grp.split()[3].filter(ImageFilter.GaussianBlur(4))
    sh.paste((2, 8, 22, 190), (8, 10), sa)
    canvas.alpha_composite(sh, (x - 8, y - 8))
    canvas.alpha_composite(grp, (x, y))


def place_kic_badge(canvas):
    """Add crisp subtle metallic 'KIC' lettering right at the base of the phoenix crest above the bus roof."""
    f = ImageFont.truetype(FONT_TITLE, 64)
    txt = "KIC"
    # Measure with generous tracking
    track = 8
    chars = list(txt)
    widths = [f.getlength(c) for c in chars]
    tw = int(sum(widths) + track * (len(chars) - 1)) + 40
    th = 96
    mask = Image.new("L", (tw, th), 0)
    d = ImageDraw.Draw(mask)
    cx = 20
    for c, cw in zip(chars, widths):
        d.text((cx, th // 2), c, font=f, fill=255, anchor="lm")
        cx += cw + track

    # Dark metallic fill with subtle cyan rim glow so it integrates into the backlit crest
    glow_layer = Image.new("RGBA", (tw + 30, th + 30), (0, 0, 0, 0))
    gm = Image.new("L", (tw + 30, th + 30), 0)
    gm.paste(mask, (15, 15))
    glow_blur = gm.filter(ImageFilter.GaussianBlur(6))
    glow_layer.paste((65, 190, 255, 175), (0, 0), glow_blur)

    fill = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    # Metallic ice-blue-to-dark-slate vertical gradient
    grad = np.zeros((th, tw, 4), dtype=np.uint8)
    for y in range(th):
        t = np.clip((y - 14) / 68.0, 0.0, 1.0)
        grad[y, :, 0] = int(12 * (1 - t) + 60 * t)
        grad[y, :, 1] = int(28 * (1 - t) + 120 * t)
        grad[y, :, 2] = int(60 * (1 - t) + 195 * t)
        grad[y, :, 3] = 255
    fill = Image.composite(Image.fromarray(grad), fill, mask)
    # Crisp thin bright ice-blue rim outline via edge highlight
    edge = gm.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.GaussianBlur(0.8))
    rim = Image.new("RGBA", (tw + 30, th + 30), (0, 0, 0, 0))
    rim.paste((170, 232, 255, 220), (0, 0), edge)

    px = (W - tw) // 2
    py = 294
    canvas.alpha_composite(glow_layer, (px - 15, py - 15))
    canvas.alpha_composite(fill, (px, py))
    canvas.alpha_composite(rim, (px - 15, py - 15))


def render_coming_soon(canvas):
    # Main title: "COMING SOON"
    title = "COMING SOON"
    font = ImageFont.truetype(FONT_TITLE, 148)
    track = 11
    widths = [font.getlength(c) for c in title]
    tw = int(sum(widths) + track * (len(title) - 1)) + 80
    th = 200
    mask = Image.new("L", (tw, th), 0)
    d = ImageDraw.Draw(mask)
    cx = 40
    for c, cw in zip(title, widths):
        d.text((cx, th // 2), c, font=font, fill=255, anchor="lm")
        cx += cw + track

    # Crisp icy white-to-pale-blue metallic gradient
    arr = np.zeros((th, tw, 4), dtype=np.uint8)
    for y in range(th):
        t = np.clip((y - 34) / 132.0, 0.0, 1.0)
        arr[y, :, 0] = int(255 * (1 - t) + 150 * t)
        arr[y, :, 1] = int(255 * (1 - t) + 216 * t)
        arr[y, :, 2] = int(255 * (1 - t) + 255 * t)
        arr[y, :, 3] = 255
    txt_rgba = Image.composite(Image.fromarray(arr), Image.new("RGBA", (tw, th), (0, 0, 0, 0)), mask)

    # Outer dark shadow + soft cyan backlight halo
    halo = Image.new("RGBA", (tw + 40, th + 40), (0, 0, 0, 0))
    hm = Image.new("L", (tw + 40, th + 40), 0)
    hm.paste(mask, (20, 20))
    halo.paste((40, 155, 255, 115), (0, 0), hm.filter(ImageFilter.GaussianBlur(14)))
    sh = Image.new("RGBA", (tw + 40, th + 40), (0, 0, 0, 0))
    sh.paste((0, 4, 16, 225), (0, 6), hm.filter(ImageFilter.GaussianBlur(8)))

    tx = (W - tw) // 2
    ty = H - 294
    canvas.alpha_composite(halo, (tx - 20, ty - 20))
    canvas.alpha_composite(sh, (tx - 20, ty - 20))
    canvas.alpha_composite(txt_rgba, (tx, ty))

    # Sub-date: "10 JANUARI 2027" with sleek lightning accent lines
    sub = "10 JANUARI 2027"
    sf = ImageFont.truetype(FONT_SUB, 44)
    strack = 6
    swidths = [sf.getlength(c) for c in sub]
    sw = int(sum(swidths) + strack * (len(sub) - 1)) + 40
    shh = 72
    sm = Image.new("L", (sw, shh), 0)
    sd = ImageDraw.Draw(sm)
    scx = 20
    for c, cw in zip(sub, swidths):
        sd.text((scx, shh // 2), c, font=sf, fill=255, anchor="lm")
        scx += cw + strack
    s_rgba = Image.new("RGBA", (sw, shh), (235, 246, 255, 255))
    s_rgba.putalpha(sm)

    sx = (W - sw) // 2
    sy = H - 116
    sshad = Image.new("RGBA", (sw + 20, shh + 20), (0, 0, 0, 0))
    sm_pad = Image.new("L", (sw + 20, shh + 20), 0)
    sm_pad.paste(sm, (10, 10))
    sshad.paste((0, 5, 18, 220), (0, 3), sm_pad.filter(ImageFilter.GaussianBlur(4)))
    canvas.alpha_composite(sshad, (sx - 10, sy - 10))
    canvas.alpha_composite(s_rgba, (sx, sy))

    # Stylized tapered cyan/white accent lines on left and right of date
    draw = ImageDraw.Draw(canvas, "RGBA")
    ly = sy + shh // 2
    gap_edge = 24
    line_len = 250
    for side in (-1, 1):
        inner = sx - gap_edge if side < 0 else sx + sw + gap_edge
        outer = inner + side * line_len
        pts = [(outer, ly), (inner + side * 26, ly - 3.5), (inner + side * 22, ly - 10), (inner, ly + 1.5),
               (inner + side * 26, ly + 3.5), (inner + side * 30, ly + 10)]
        # Clean horizontal tapered needle
        needle = [(outer, ly), (inner + side * 20, ly - 2.5), (inner, ly), (inner + side * 20, ly + 2.5)]
        draw.polygon(needle, fill=(135, 220, 255, 225))
        # Subtle sparkle diamond near inner end
        dx = inner + side * 12
        draw.polygon([(dx, ly - 8), (dx + 6, ly), (dx, ly + 8), (dx - 6, ly)], fill=(235, 248, 255, 255))


def main():
    canvas = build_background()
    place_hok_logo(canvas, 56, 48, target_h=92)
    kgs = extract_kgs_logo()
    # Soft shadow behind KGS logo
    sh = Image.new("RGBA", (kgs.width + 16, kgs.height + 16), (0, 0, 0, 0))
    sh.paste((2, 8, 22, 195), (8, 10), kgs.split()[3].filter(ImageFilter.GaussianBlur(4)))
    kx, ky = W - kgs.width - 60, 42
    canvas.alpha_composite(sh, (kx - 8, ky - 8))
    canvas.alpha_composite(kgs, (kx, ky))
    place_kic_badge(canvas)
    render_coming_soon(canvas)

    out_rgb = canvas.convert("RGB")
    p_aset = os.path.join(ROOT, "v5", "aset", "poster_bus_biru_kic2026.png")
    p_handoff = os.path.join(OUT_DIR, "poster_bus_biru_kic2026.png")
    out_rgb.save(p_aset, "PNG")
    out_rgb.save(p_handoff, "PNG")
    print("SAVED:", p_aset, out_rgb.size, f"ratio={out_rgb.width/out_rgb.height:.4f}")
    print("SAVED:", p_handoff)


if __name__ == "__main__":
    main()
