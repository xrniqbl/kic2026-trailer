# Git Bash: tunggu A100 siap, lalu jalankan tugas uji. Pakai: bash v5l_rantai.sh <tugas>
L=/c/Users/Iqbal/Documents/kic2026-trailer/v5/colab/v5l.log
until grep -qE "kicfin (SIAP|TIDAK DAPAT)" $L; do sleep 5; done
grep -q "kicfin SIAP" $L || { echo "A100 TIDAK DAPAT"; exit 1; }
MSYS_NO_PATHCONV=1 wsl -d Ubuntu -u root -- bash /mnt/c/Users/Iqbal/Documents/kic2026-trailer/v5/colab/v5l_root.sh tugas /mnt/c/Users/Iqbal/Documents/kic2026-trailer/v5/uji/tugas/$1.json < /dev/null 2>&1 | tr -d '\r' | sed -E 's/[A-Za-z0-9._-]{70,}/<token>/g' | cut -c1-230 | tail -14
