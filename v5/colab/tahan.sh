#!/usr/bin/env bash
# Hentikan alur di laptop dengan SIGKILL supaya perangkap "tutup" tidak ikut mematikan mesin kic5.
pkill -KILL -f "colab/jalankan\.sh"; sleep 1; pkill -KILL -f "colab exec -s kic5"
echo "alur tersisa: $(pgrep -fc 'colab/jalankan\.sh')"
colab sessions < /dev/null; colab usage < /dev/null
