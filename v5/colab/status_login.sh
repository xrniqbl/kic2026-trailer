#!/usr/bin/env bash
# Hanya mengecek apakah login tersimpan, tanpa menampilkan isinya.
~/.local/share/pipx/venvs/google-colab-cli/bin/python -c 'import keyring; print("TERSIMPAN" if keyring.get_password("google-colab-cli","oauth_token") else "BELUM")'
