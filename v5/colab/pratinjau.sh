#!/usr/bin/env bash
# Sewa GPU, kirim paket, render lima adegan hero dan stage, unduh, lalu matikan mesin apa pun yang terjadi.
# Dijalankan sebagai root lewat pratinjau_root.sh supaya DNS tetap terjaga. LEBAR dan SAMPEL boleh diatur dari luar.
D=/mnt/c/Users/Iqbal/Documents/kic2026-trailer/v5/colab; S=kic6; L=${LEBAR:-1280}; P=${SAMPEL:-16}
exec > $D/pratinjau.log 2>&1 < /dev/null; trap '' HUP
jam() { date +%H:%M:%S; }
ok=0
for i in 1 2 3 4 5 6; do
  for g in ${GPU:-A100 G4 L4 T4}; do
    echo "== minta $g putaran $i $(jam)"
    if colab new -s $S --gpu $g; then ok=1; echo "DAPAT $g $(jam)"; break 2; fi
    sleep 5
  done
  sleep 40
done
[ $ok = 1 ] || { echo "SEMUA GPU TIDAK TERSEDIA"; echo "PRATINJAU BERAKHIR $(jam)"; exit 3; }
tutup() { echo "== tutup $(jam)"; colab stop -s $S; colab sessions; colab usage; echo "PRATINJAU BERAKHIR $(jam)"; }
trap tutup EXIT
colab exec -s $S --timeout 900 -f $D/siapkan_mesin.py || { echo "PERSIAPAN GAGAL"; exit 4; }
echo 'import os; os.makedirs("/content/potongan", exist_ok=True)' > /tmp/buat.py; colab exec -s $S -f /tmp/buat.py
for f in $D/potongan/* $D/hero/*; do
  b=$(basename $f); sent=0
  for c in 1 2 3 4 5; do timeout 120 colab upload -s $S $f /content/potongan/$b > /tmp/kp.txt 2>&1 && ! grep -qi failed /tmp/kp.txt && { sent=1; break; }; sleep 4; done
  [ $sent = 1 ] || { echo "KIRIM GAGAL $b"; tail -2 /tmp/kp.txt; exit 5; }
done
echo "KIRIM LENGKAP $(jam)"
colab exec -s $S --timeout 900 --env ADEGAN=siap -f $D/pratinjau_mesin.py || { echo "PAKET GAGAL"; exit 6; }
ambil() { for c in 1 2 3 4; do timeout 900 colab download -s $S /content/$1.zip $D/$1.zip && python3 -m zipfile -t $D/$1.zip > /dev/null && { echo "TERAMBIL $1 $(jam)"; return 0; }; sleep 8; done; echo "GAGAL AMBIL $1"; return 1; }
for a in intro lorong arena tangkap kotak panggung kenangan0 kenangan1 kenangan2 akhir0 akhir1; do
  echo "== $a $(jam)"
  colab exec -s $S --timeout 900 --env ADEGAN=$a --env LEBAR=$L --env SAMPEL=$P -f $D/pratinjau_mesin.py
  ambil p${L}_${a}_0; [ $a = tangkap ] || [ $a = panggung ] || [ $a = arena ] || [ $a = lorong ] || [ $a = intro ] || ambil p${L}_${a}_1
done
