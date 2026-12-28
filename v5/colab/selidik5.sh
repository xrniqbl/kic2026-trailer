#!/usr/bin/env bash
# Hanya membaca kode CLI: penyimpanan sesi dan penyegaran token. Isi sessions.json tidak dibaca.
P=$(ls -d /home/iqbal/.local/share/pipx/venvs/google-colab-cli/lib/python3*/site-packages/colab_cli)
echo "== common"; sed -n 30,185p $P/common.py | cut -c1-140
echo "== store"; sed -n 72,220p $P/state.py | cut -c1-130
echo "== akhir new"; sed -n 260,300p $P/commands/session.py | cut -c1-130
echo "== assignment"; sed -n 124,146p $P/client.py
