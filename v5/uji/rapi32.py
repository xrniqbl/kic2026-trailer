"""Kendali Colab lebih tahan: DNS sendiri yang tidak bisa ditimpa WSL, folder tujuan dipastikan ada, dan mesin tidak dibuang karena satu kiriman gagal."""


def edit(p, pairs):
    s = open(p, encoding="utf8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:90])
        s = s.replace(a, b)
    open(p, "w", encoding="utf8", newline="\n").write(s)


edit("v5/colab/final_kendali.py", [
    ("def catat(*x):\n    print(time.strftime(\"%H:%M:%S\"), *x, flush=True)\n", '''def catat(*x):
    print(time.strftime("%H:%M:%S"), *(re.sub(r"[A-Za-z0-9._=-]{60,}", "<token>", str(q)) for q in x), flush=True)      # token mesin tidak ikut tercatat
'''),
    ('''    for _ in range(6):
        k, o = colab("upload", "-s", S, f, tujuan, batas=180)
        if k == 0 and "failed" not in o.lower():
            return True
        time.sleep(5)
    catat("KIRIM GAGAL", f, o[-200:])
    return False
''', '''    for coba in range(14):
        k, o = colab("upload", "-s", S, f, tujuan, batas=180)
        if k == 0 and "failed" not in o.lower():
            return True
        if coba in (3, 8):
            catat("kiriman tersendat, diulang", os.path.basename(f), " ".join(o.split())[-200:])
            folder()
            if hidup() is False:
                break
        time.sleep(min(30, 5 + 3 * coba))
    catat("KIRIM GAGAL", f, " ".join(o.split())[-300:])
    return False


def folder():
    """Pastikan folder tujuan benar-benar ada di mesin; tanpa ini kiriman pertama ditolak."""
    open("/tmp/buat.py", "w").write('import os\\nos.makedirs("/content/potongan", exist_ok=True)\\nprint("FOLDER ADA")')
    for _ in range(8):
        if "FOLDER ADA" in colab("exec", "-s", S, "--timeout", "60", "-f", "/tmp/buat.py", batas=120)[1]:
            return True
        time.sleep(8)
    return False
'''),
    ('''    open("/tmp/buat.py", "w").write('import os; os.makedirs("/content/potongan", exist_ok=True); print("ADA")')
    colab("exec", "-s", S, "-f", "/tmp/buat.py")
''', '''    if not folder():
        catat("FOLDER GAGAL DIBUAT")
        return False
'''),
])
for n, jalan in (("final_root", 'final_kendali.py "$@"'), ("final_akhir_root", "final_akhir.py")):
    open(f"v5/colab/{n}.sh", "w", encoding="utf8", newline="\n").write(f'''#!/usr/bin/env bash
# Root di Ubuntu: jalankan skrip kendali dengan daftar DNS sendiri. Berlaku hanya untuk proses ini (mount namespace); pengaturan WSL tidak diubah.
D=/mnt/c/Users/Iqbal/Documents/kic2026-trailer/v5/colab
if [ -z "$DNS_SENDIRI" ]; then exec env DNS_SENDIRI=1 unshare -m --propagation private bash "$0" "$@"; fi
M="$(dirname "$(readlink -f /etc/resolv.conf)")"; Q=$(mktemp -d /tmp/dns_kic.XXXX); chmod 755 $Q
[ "$M" = /etc ] && {{ echo "resolv.conf bukan tautan, ikatan folder dibatalkan" >> $D/final.log; exit 9; }}
for n in resolv.conf stub-resolv.conf; do printf 'nameserver 1.1.1.1\nnameserver 8.8.8.8\noptions timeout:3 attempts:4\n' > $Q/$n; chmod 644 $Q/$n; done
mount --bind $Q "$M"
runuser -u iqbal -- env HOME=/home/iqbal PATH=/home/iqbal/.local/bin:/usr/local/bin:/usr/bin:/bin PYTHONUNBUFFERED=1 python3 $D/{jalan} >> $D/final.log 2>&1
''')
print("rapi32 ok")
