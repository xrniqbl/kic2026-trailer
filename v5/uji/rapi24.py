"""Sisa rapi23: kendali mengirim daftar gambar yang dibuang dan skrip perbaikan, dan hanya mengunduh paket fase ini."""


def edit(p, pairs):
    s = open(p, encoding="utf8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:90])
        s = s.replace(a, b)
    open(p, "w", encoding="utf8", newline="\n").write(s)


edit("v5/colab/final_kendali.py", [
    ('    return kirim(D + "/sudah.txt", "/content/sudah.txt")', '''    for n in ("buang.txt", "perbaikan.zip"):          # dibuat oleh ganti_gambar.py
        if os.path.exists(f"{D}/{n}") and not kirim(f"{D}/{n}", "/content/" + n):
            return False
    return kirim(D + "/sudah.txt", "/content/sudah.txt")'''),
    ('        baru = [z for z in x["zip"] if z not in selesai]\n', '''        x["zip"] = {z: b for z, b in x["zip"].items() if z.startswith(f"b{FASE}_")}
        baru = [z for z in x["zip"] if z not in selesai]
'''),
])
print("rapi24 ok")
