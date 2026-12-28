"""Sisipkan alat.py ke skrip yang memuat baris '# <ALAT>', supaya tiap skrip jadi satu berkas mandiri di folder v5l."""
import os

D = os.path.dirname(os.path.abspath(__file__))
alat = open(D + "/alat.py", encoding="utf8").read().strip()
for f in sorted(os.listdir(D)):
    if f.startswith("kic_") and f.endswith(".py"):
        t = open(f"{D}/{f}", encoding="utf8").read()
        assert t.count("# <ALAT>") == 1, f
        t = t.replace("# <ALAT>", "\n# ================================================================ alat bersama\n\n" + alat)
        compile(t, f, "exec")
        open(f"{D}/../{f}", "w", encoding="utf8", newline="\n").write(t)
        print("BANGUN", f, len(t.splitlines()), "baris")
