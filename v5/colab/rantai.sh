# Git Bash: tunggu fase 2 berhasil, lalu jalankan penggabungan di mesin yang sama supaya mesin tidak menganggur.
L=/c/Users/Iqbal/Documents/kic2026-trailer/v5/colab/final.log
until grep -qE "FASE 3 (BERHASIL|GAGAL)" $L; do sleep 15; done
grep -q "FASE 3 BERHASIL" $L || { echo "FASE 3 GAGAL"; exit 1; }
sleep 5
MSYS_NO_PATHCONV=1 wsl -d Ubuntu -u root -- bash /mnt/c/Users/Iqbal/Documents/kic2026-trailer/v5/colab/final_akhir_root.sh < /dev/null
tail -15 $L | cut -c1-300
