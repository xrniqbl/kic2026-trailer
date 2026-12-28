# Git Bash: lanjutkan render setelah laptop mati. Gambar di v5/hasil_final dilewati; mesin Colab yang masih menyala dipakai lagi.
D=/mnt/c/Users/Iqbal/Documents/kic2026-trailer/v5/colab; cd /c/Users/Iqbal/Documents/kic2026-trailer/v5/colab || exit 1
J=$(MSYS_NO_PATHCONV=1 wsl -d Ubuntu -u root -- bash $D/hitung_kendali.sh < /dev/null | tr -cd 'A-Z0-9 
' | sed -n 's/^KENDALI //p')
[ "$J" = 0 ] || { echo "MASIH BERJALAN atau tidak terbaca ($J), tidak dimulai"; exit 0; }
# berkas .jpg yang terpotong saat laptop mati disisihkan, supaya dirender ulang
python - <<'P'
import glob, os, shutil, time
T, n = "../hasil_final_rusak_" + time.strftime("%m%d_%H%M%S"), 0
for f in glob.glob("../hasil_final/*/*.jpg"):
    b = open(f, "rb").read()
    if b[:2] != b"\xff\xd8" or b[-2:] != b"\xff\xd9":
        d = os.path.join(T, os.path.basename(os.path.dirname(f))); os.makedirs(d, exist_ok=True); shutil.move(f, d); n += 1
print("gambar rusak disisihkan", n)
P
mv final.log "final_$(date +%m%d_%H%M%S).log"; touch final.log
MSYS_NO_PATHCONV=1 wsl -d Ubuntu -u root -- env SESI=kicfin "GPU=L4 T4+ A100 G4" BAGIAN=panggung+dinding+kotak+kenangan0+kenangan1+kenangan2+tangkap+intro+lorong+hadiah+piala+akhir+arena bash $D/final_root.sh 3 biarkan < /dev/null
grep -q " kicfin FASE 3 BERHASIL" final.log || { echo "FASE 3 GAGAL"; tail -5 final.log | cut -c1-200; exit 1; }
MSYS_NO_PATHCONV=1 wsl -d Ubuntu -u root -- bash $D/final_akhir_root.sh < /dev/null
tail -8 final.log | cut -c1-250
