"""Paket uji kaki untuk Colab, dan satu rantai tugas: uji0 (kaki), uji1 (kota + Garuda), uji2 (stage)."""
import json
import os
import zipfile

R = "C:/Users/Iqbal/Documents/kic2026-trailer/"
Z = R + "v5/hasil/v5l/kaki.zip"
with zipfile.ZipFile(Z, "w", zipfile.ZIP_STORED) as z:
    for n in ("kenangan0", "kenangan1", "tangkap", "kotak"):
        z.write(R + f"v5/hero_{n}.blend", f"hero_{n}.blend")
    for f in ("lukis_kaki.py", "kic_lookdev.py"):
        z.write(R + "v5/scripts/v5l/" + f, f)
B53 = ("mkdir -p /content/b53\n[ -x /content/b53/blender ] || (curl -sSL -o /content/b53.tar.xz https://download.blender.org/release/Blender5.3/blender-5.3.0-linux-x64.tar.xz "
       "&& tar -xf /content/b53.tar.xz -C /content/b53 --strip-components=1)\n")
json.dump({"nama": "uji0", "kirim": {"v5/hasil/v5l/kaki.zip": "/content/kaki.zip"},
           "perintah": "set -e\nmkdir -p /content/kaki /content/uji0\n" + B53 + "cd /content/kaki\npython3 -c \"import zipfile; zipfile.ZipFile('/content/kaki.zip').extractall('.')\"\n"
                       "/content/b53/blender -b --factory-startup --python-exit-code 1 --python lukis_kaki.py -- /content/kaki /content/uji0 48",
           "ambil": ["/content/uji0/*.png"], "batas": 2400}, open(R + "v5/uji/tugas/uji0.json", "w", encoding="utf8"), indent=1)
p = R + "v5/uji/tugas/uji1.json"                      # L4 lebih lambat daripada A100
T = json.load(open(p, encoding="utf8"))
T["batas"] = 14000
json.dump(T, open(p, "w", encoding="utf8"), indent=1)
p = R + "v5/uji/tugas/uji2.json"
T = json.load(open(p, encoding="utf8"))
T["batas"] = 9000
json.dump(T, open(p, "w", encoding="utf8"), indent=1)
open(R + "v5/colab/v5l_rantai3.sh", "w", encoding="utf8", newline="\n").write("""# Git Bash: tunggu mesin siap, lalu jalankan uji0, uji1, uji2 berurutan di mesin yang sama.
L=/c/Users/Iqbal/Documents/kic2026-trailer/v5/colab/v5l.log
A=$(wc -l < $L)
until tail -n +$((A + 1)) $L | grep -qE "kicfin (SIAP|TIDAK DAPAT)"; do sleep 5; done
tail -n +$((A + 1)) $L | grep -q "kicfin SIAP" || { echo "MESIN TIDAK DAPAT"; exit 1; }
for t in ${@:-uji0 uji1 uji2}; do
  MSYS_NO_PATHCONV=1 wsl -d Ubuntu -u root -- bash /mnt/c/Users/Iqbal/Documents/kic2026-trailer/v5/colab/v5l_root.sh tugas /mnt/c/Users/Iqbal/Documents/kic2026-trailer/v5/uji/tugas/$t.json < /dev/null 2>&1 | tr -d '\\r' | sed -E 's/[A-Za-z0-9._-]{70,}/<token>/g' | cut -c1-230 | tail -5
done
""")
print("KAKI.ZIP", round(os.path.getsize(Z) / 1e6, 1), "MB")
