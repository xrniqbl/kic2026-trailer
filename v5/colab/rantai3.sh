# Git Bash: setelah bagian pertama selesai, render scene Musashi di mesin yang sama, lalu gabungkan film dan matikan mesin.
L=/c/Users/Iqbal/Documents/kic2026-trailer/v5/colab/final.log; D=/mnt/c/Users/Iqbal/Documents/kic2026-trailer/v5/colab
until grep -qE " kicfin FASE 3 (BERHASIL|GAGAL)" $L; do sleep 15; done
grep -q " kicfin FASE 3 BERHASIL" $L || { echo "FASE 3 GAGAL"; exit 1; }
MSYS_NO_PATHCONV=1 wsl -d Ubuntu -u root -- env SESI=kicfin BAGIAN=kotak+tangkap+kenangan0+kenangan1+kenangan2 bash $D/final_root.sh 4 biarkan < /dev/null
grep -q " kicfin FASE 4 BERHASIL" $L || { echo "FASE 4 GAGAL"; tail -5 $L | cut -c1-250; exit 1; }
MSYS_NO_PATHCONV=1 wsl -d Ubuntu -u root -- bash $D/final_akhir_root.sh < /dev/null
tail -15 $L | cut -c1-300
