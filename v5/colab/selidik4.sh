#!/usr/bin/env bash
# Hanya membaca kode CLI: bagaimana sesi disimpan, didaftar, dan disegarkan. Isi sessions.json tidak dibaca.
P=$(ls -d /home/iqbal/.local/share/pipx/venvs/google-colab-cli/lib/python3*/site-packages/colab_cli)
echo "== client"; grep -nE "^class |def |/tun/|nbh|proxy" $P/client.py | cut -c1-170
echo "== session.py"; sed -n 70,260p $P/commands/session.py | cut -c1-150
echo "== state"; sed -n 20,72p $P/state.py | cut -c1-140
