# Git Bash: sesudah uji1 berakhir di mesin yang sama, jalankan uji2 (stage).
L=/c/Users/Iqbal/Documents/kic2026-trailer/v5/colab/v5l.log
until grep -qE "kicfin (HASIL|TIDAK DAPAT)" $L; do sleep 5; done
bash /c/Users/Iqbal/Documents/kic2026-trailer/v5/colab/v5l_rantai.sh uji2
