# Git Bash: jalankan tugas berurutan di mesin yang sudah menyala.
for t in "$@"; do
  MSYS_NO_PATHCONV=1 wsl -d Ubuntu -u root -- bash /mnt/c/Users/Iqbal/Documents/kic2026-trailer/v5/colab/v5l_root.sh tugas /mnt/c/Users/Iqbal/Documents/kic2026-trailer/v5/uji/tugas/$t.json < /dev/null 2>&1 | tr -d '\r' | sed -E 's/[A-Za-z0-9._-]{70,}/<token>/g' | cut -c1-230 | tail -5
done
