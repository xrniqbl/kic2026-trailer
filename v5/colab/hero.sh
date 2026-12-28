#!/usr/bin/env bash
# Lanjutan di kic5: tunggu arena dan ending terambil, render adegan hero, unduh, lalu matikan mesin apa pun yang terjadi.
D=/mnt/c/Users/Iqbal/Documents/kic2026-trailer/v5/colab; S=kic5
exec > $D/hero.log 2>&1 < /dev/null; trap '' HUP
jam() { date +%H:%M:%S; }
LAMA=$(pgrep -f "^bash .*/v5/colab/penuh.sh$")
[ "$(echo $LAMA | wc -w)" = 1 ] || { echo "penuh.sh tidak ditemukan tepat satu: $LAMA"; exit 2; }
tutup() { echo "== tutup $(jam)"; colab stop -s $S; colab sessions; colab usage; echo "HERO BERAKHIR $(jam)"; kill -CONT $LAMA 2>/dev/null; }
trap tutup EXIT
kill -STOP $LAMA && echo "penuh.sh dijeda ($LAMA) supaya mesin tidak dimatikan dulu $(jam)"
ambil() { for c in 1 2 3 4; do timeout 900 colab download -s $S /content/$1.zip $D/$1.zip && python3 -m zipfile -t $D/$1.zip > /dev/null && { echo "TERAMBIL $1 $(jam)"; return 0; }; sleep 8; done; echo "GAGAL AMBIL $1"; return 1; }
for i in $(seq 1 360); do grep -qE "SEMUA TERAMBIL|MESIN SUDAH MATI" $D/ambil_tambahan.log && break; sleep 30; done
grep -q "SEMUA TERAMBIL" $D/ambil_tambahan.log || { echo "arena dan ending belum terambil, berhenti"; exit 3; }
ambil penuh_panggung
for i in $(seq 1 80); do [ -f $D/hero_siap.txt ] && break; sleep 30; done
[ -f $D/hero_siap.txt ] || { echo "adegan hero belum disetujui, mesin dimatikan"; exit 4; }
for f in $D/hero/h[0-9]* $D/hero/hero.json; do
  b=$(basename $f); ok=0
  for c in 1 2 3 4 5; do timeout 120 colab upload -s $S $f /content/potongan/$b > /tmp/kh.txt 2>&1 && ! grep -qi failed /tmp/kh.txt && { ok=1; break; }; sleep 4; done
  [ $ok = 1 ] || { echo "KIRIM GAGAL $b"; tail -2 /tmp/kh.txt; exit 5; }
done
echo "KIRIM LENGKAP $(jam)"
for a in kotak kenangan0 kenangan1 kenangan2 tangkap; do
  echo "== $a $(jam)"
  colab exec -s $S --timeout 900 --env ADEGAN=$a -f $D/hero_mesin.py
  ambil hero_${a}_0; [ $a = tangkap ] || ambil hero_${a}_1
done
