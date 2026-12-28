"""Stitch true-sRGB Full HD before/after comparison sheets for Opsi A fixes."""
import glob
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = r"C:\Users\Iqbal\Documents\kic2026-trailer"
OUT = os.path.join(ROOT, "KIC2026_FINAL_HANDOFF", "12_Perbaikan_OpsiA_HD")
STILLS = os.path.join(OUT, "stills")
ORIG = os.path.join(ROOT, "v5", "hasil_final")
REF_STAGE = r"C:\Users\Iqbal\.gemini\antigravity\brain\b28647ba-9d9a-4059-ba04-a4b32b38bb17\.user_uploaded\media_1798456551321_4945bb76.jpg"
FONT_BOLD = os.path.join(ROOT, "assets", "fonts", "Poppins-700.ttf")
FONT_REG = os.path.join(ROOT, "assets", "fonts", "Poppins-600.ttf")


def fnt(path, size):
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.load_default()


def fit_tile(path, tw, th):
    im = Image.open(path).convert("RGB")
    iw, ih = im.size
    if (iw, ih) == (tw, th):
        return im
    scale = min(tw / iw, th / ih)
    nw, nh = int(round(iw * scale)), int(round(ih * scale))
    rs = im.resize((nw, nh), Image.LANCZOS)
    if (nw, nh) == (tw, th):
        return rs
    bg = Image.new("RGB", (tw, th), (12, 16, 26))
    bg.paste(rs, ((tw - nw) // 2, (th - nh) // 2))
    return bg


def make_sheet(filename, title, rows):
    """rows: list of (row_label, left_label, left_path, right_label, right_path)"""
    tw, th = 1280, 720
    pad = 24
    header_h = 84
    row_lbl_h = 44
    col_lbl_h = 34
    cw = pad + tw + pad + tw + pad
    ch = header_h + len(rows) * (row_lbl_h + col_lbl_h + th + pad) + 12

    sheet = Image.new("RGB", (cw, ch), (10, 14, 24))
    d = ImageDraw.Draw(sheet)
    d.text((pad, 24), title, fill=(235, 244, 255), font=fnt(FONT_BOLD, 34))
    d.text((pad, 62), "Semua render sesudah memakai Native 1920x1080 EEVEE Raytracing (tajam, tanpa OIDN smear / blur v11)", fill=(140, 178, 225), font=fnt(FONT_REG, 19))

    y = header_h + 10
    for row_label, l_lbl, l_path, r_lbl, r_path in rows:
        d.rectangle([pad, y, cw - pad, y + 2], fill=(42, 74, 130))
        d.text((pad, y + 8), row_label, fill=(255, 214, 128), font=fnt(FONT_BOLD, 24))
        y += row_lbl_h
        d.text((pad, y + 4), l_lbl, fill=(190, 200, 220), font=fnt(FONT_REG, 19))
        d.text((pad + tw + pad, y + 4), r_lbl, fill=(102, 218, 255), font=fnt(FONT_REG, 19))
        y += col_lbl_h
        if os.path.exists(l_path):
            sheet.paste(fit_tile(l_path, tw, th), (pad, y))
        else:
            d.text((pad + 20, y + 20), f"MISSING: {l_path}", fill=(255, 100, 100))
        if os.path.exists(r_path):
            sheet.paste(fit_tile(r_path, tw, th), (pad + tw + pad, y))
        else:
            d.text((pad + tw + pad + 20, y + 20), f"MISSING: {r_path}", fill=(255, 100, 100))
        y += th + pad

    out_path = os.path.join(OUT, filename)
    sheet.save(out_path, "PNG")
    print("SAVED:", out_path, sheet.size)


def pick(folder, target_stem):
    exact = os.path.join(folder, f"{target_stem}.jpg")
    if os.path.exists(exact):
        return exact
    cands = sorted(glob.glob(os.path.join(folder, "*.jpg")))
    if not cands:
        return exact
    t = int(target_stem)
    return min(cands, key=lambda p: abs(int(os.path.splitext(os.path.basename(p))[0]) - t))


def main():
    make_sheet(
        "01_Banding_Arena_Senayan_HD.png",
        "PERBANDINGAN ARENA — TENNIS INDOOR SENAYAN (HD 1080p EEVEE)",
        [
            ("SHOT 1: Pengunjung Masuk Gerbang (Frame 00080)", "SEBELUM (Original HD 1080p)", os.path.join(ORIG, "arena", "00080.jpg"),
             "SESUDAH (Dinding Lobi Navy-Slate + Aksen LED + Aspal Halus)", pick(os.path.join(STILLS, "arena"), "00080")),
            ("SHOT 2: Mendekati Pintu Utama (Frame 00288)", "SEBELUM (Original HD 1080p)", os.path.join(ORIG, "arena", "00288.jpg"),
             "SESUDAH (Jernih 1080p, Uplight Magenta-Biru Tetap Utuh)", pick(os.path.join(STILLS, "arena"), "00288")),
        ],
    )
    make_sheet(
        "02_Banding_Stage_KIC_dan_Garuda_HD.png",
        "PERBANDINGAN DALAM STAGE KIC 2026 & GARUDA (HD 1080p EEVEE)",
        [
            ("SHOT 1: Wide Stage KIC (Frame 00225)", "SEBELUM (Original HD — Tangga Oranye)", os.path.join(ORIG, "panggung", "00225.jpg"),
             "SESUDAH (Tangga Biru Elektrik + Apron + Haze Terkontrol)", pick(os.path.join(STILLS, "panggung"), "00225")),
            ("SHOT 2: Referensi Stage vs Garuda di Dalam Stage", "FOTO REFERENSI STAGE ASLI", REF_STAGE,
             "SESUDAH (Stage Biru HD + Garuda EEVEE 1080p)", pick(os.path.join(STILLS, "panggung"), "00600")),
        ],
    )
    make_sheet(
        "03_Banding_Ending_Poster_Bus_Biru_HD.png",
        "PERBANDINGAN ENDING — KERTAS AJAKAN POSTER BUS BIRU (10 JANUARI 2027)",
        [
            ("SISI DEPAN: Kertas Sebelum Berbalik", "SEBELUM (Foto Bersama kis31_25)", os.path.join(ORIG, "akhir", "00120.jpg"),
             "SESUDAH (Poster Bus Biru — Pas Rasio 0.620 x 0.490)", pick(os.path.join(STILLS, "akhir"), "00155")),
            ("SISI BELAKANG: Kartu Ajakan (Sudah Selaras Biru)", "SEBELUM (Stage Tangga Oranye)", os.path.join(ORIG, "akhir", "00900.jpg"),
             "SESUDAH (kartu.jpg + Stage Tangga Biru HD 1080p)", pick(os.path.join(STILLS, "akhir"), "00280")),
        ],
    )
    make_sheet(
        "04_Banding_Intro_dan_Kenangan1_HD.png",
        "PERBANDINGAN INTRO & KENANGAN 1 (HD 1080p EEVEE)",
        [
            ("INTRO: Gapura & Bulan Malam (Frame 00105)", "SEBELUM (Burung Segitiga Hitam Low-Poly)", os.path.join(ORIG, "intro", "00105.jpg"),
             "SESUDAH (Langit Bulan Bersih Tanpa Burung Segitiga)", pick(os.path.join(STILLS, "intro"), "00105")),
            ("KENANGAN 1: Bukit Belakang Gapura (Frame 00315)", "SEBELUM (Bukit Terlalu Terang / Polos)", os.path.join(ORIG, "kenangan1", "00315.jpg"),
             "SESUDAH (Bukit Malam Sejuk + Kabut Dalam + Pohon Lebih Rapat)", pick(os.path.join(STILLS, "kenangan1"), "00315")),
        ],
    )


if __name__ == "__main__":
    main()
