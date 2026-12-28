#!/usr/bin/env bash
# Satu alur: sewa GPU, kirim paket per potongan, uji GPU, render penuh, unduh, lalu mesin dimatikan apa pun yang terjadi.
# Catatan langsung ditulis ke jalankan.log supaya kemajuannya bisa dibaca kapan saja.
D=/mnt/c/Users/Iqbal/Documents/kic2026-trailer/v5/colab; S=kic5
exec > $D/jalankan.log 2>&1 < /dev/null
trap '' HUP
jam() { date +%H:%M:%S; }
tutup() { echo "== tutup $(jam)"; colab stop -s $S; colab sessions; colab usage; echo "ALUR BERAKHIR $(jam)"; }
ok=0
for i in $(seq 1 12); do
  for g in G4 L4 T4; do
    echo "== minta $g putaran $i $(jam)"
    if colab new -s $S --gpu $g; then ok=1; echo "DAPAT $g"; break 2; fi
    sleep 5
  done
  sleep 45
done
[ $ok = 1 ] || { echo "SEMUA GPU TIDAK TERSEDIA"; echo "ALUR BERAKHIR $(jam)"; exit 3; }
trap tutup EXIT
colab exec -s $S --timeout 900 -f $D/siapkan_mesin.py || { echo "PERSIAPAN GAGAL"; exit 4; }
echo 'import os; os.makedirs("/content/potongan", exist_ok=True)' > /tmp/buat.py
colab exec -s $S -f /tmp/buat.py
echo "== kirim $(jam)"
for f in $D/potongan/*; do
  b=$(basename $f); sent=0
  for c in 1 2 3 4 5; do
    if colab upload -s $S $f /content/potongan/$b > /tmp/kirim.txt 2>&1 && ! grep -qi "failed" /tmp/kirim.txt; then sent=1; break; fi
    echo "$b percobaan $c gagal: $(tail -1 /tmp/kirim.txt | cut -c1-140)"; sleep 4
  done
  [ $sent = 1 ] || { echo "KIRIM GAGAL di $b"; exit 5; }
  echo "terkirim $b $(jam)"
done
ambil() { for n in "$@"; do for c in 1 2 3; do colab download -s $S /content/$n.zip $D/$n.zip && python3 -m zipfile -t $D/$n.zip > /dev/null && { echo "terambil $n $(jam)"; break; }; sleep 5; done; done; }
echo "== uji $(jam)"
colab exec -s $S --timeout 900 --env MODE=uji --env SAMPEL=${SAMPEL:-96} -f $D/render_penuh.py | tee /tmp/uji.txt
ambil uji_tangkap uji_intro uji_panggung
grep -q "HASIL uji LENGKAP" /tmp/uji.txt || { echo "UJI GAGAL, render penuh dibatalkan"; exit 6; }
for a in tangkap intro panggung; do
  echo "== penuh $a $(jam)"
  colab exec -s $S --timeout 900 --env MODE=penuh --env ADEGAN=$a --env SAMPEL=${SAMPEL:-96} -f $D/render_penuh.py
  ambil penuh_$a
done
colab usage
