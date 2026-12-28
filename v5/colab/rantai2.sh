# Git Bash: tunggu kedua mesin selesai merender, lalu gabungkan film di mesin kicfin dan matikan.
L=/c/Users/Iqbal/Documents/kic2026-trailer/v5/colab/final.log
for S in kicfin kicfin2; do until grep -qE " $S FASE 3 (BERHASIL|GAGAL)" $L; do sleep 15; done; done
[ "$(grep -cE ' kicfin2? FASE 3 BERHASIL' $L)" -ge 2 ] || { echo "ADA FASE YANG GAGAL"; grep "FASE 3" $L; exit 1; }
sleep 5
MSYS_NO_PATHCONV=1 wsl -d Ubuntu -u root -- bash /mnt/c/Users/Iqbal/Documents/kic2026-trailer/v5/colab/final_akhir_root.sh < /dev/null
tail -15 $L | cut -c1-300
