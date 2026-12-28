# Git Bash: tunggu mesin siap, lalu jalankan uji0, uji1, uji2 berurutan di mesin yang sama.
L=/c/Users/Iqbal/Documents/kic2026-trailer/v5/colab/v5l.log
A=$(wc -l < $L)
until tail -n +$((A + 1)) $L | grep -qE "kicfin (SIAP|TIDAK DAPAT)"; do sleep 5; done
tail -n +$((A + 1)) $L | grep -q "kicfin SIAP" || { echo "MESIN TIDAK DAPAT"; exit 1; }
for t in ${@:-uji0 uji1 uji2}; do
  MSYS_NO_PATHCONV=1 wsl -d Ubuntu -u root -- bash /mnt/c/Users/Iqbal/Documents/kic2026-trailer/v5/colab/v5l_root.sh tugas /mnt/c/Users/Iqbal/Documents/kic2026-trailer/v5/uji/tugas/$t.json < /dev/null 2>&1 | tr -d '\r' | sed -E 's/[A-Za-z0-9._-]{70,}/<token>/g' | cut -c1-230 | tail -5
done
