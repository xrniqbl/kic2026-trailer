#!/usr/bin/env bash
# Penyimpan login untuk Colab CLI, disarankan oleh pesan alatnya sendiri. Berkas hanya bisa dibaca pengguna Ubuntu ini.
pipx inject google-colab-cli keyrings.alt 2>&1 | tail -2
PY=~/.local/share/pipx/venvs/google-colab-cli/bin/python
mkdir -p ~/.config/python_keyring && chmod 700 ~/.config/python_keyring
printf '[backend]\ndefault-keyring=keyrings.alt.file.PlaintextKeyring\n' > ~/.config/python_keyring/keyringrc.cfg
$PY - <<'P'
import keyring
keyring.set_password("uji-colab", "x", "ok")
print("uji simpan:", keyring.get_password("uji-colab", "x"), type(keyring.get_keyring()).__name__)
keyring.delete_password("uji-colab", "x")
P
chmod 600 ~/.local/share/python_keyring/* 2>/dev/null; ls -la ~/.local/share/python_keyring 2>/dev/null
