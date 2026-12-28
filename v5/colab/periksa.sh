#!/usr/bin/env bash
# Hanya membaca: sesi yang menyala, saldo, status kic5, dan jawaban Colab terakhir.
colab sessions; colab usage; echo "== status kic5"; colab status -s kic5
echo "== jawaban assign terakhir"
grep -E "/assign|Response: [0-9]|precondition|outcome|Error" ~/.config/colab-cli/colab.log | grep -v "Request Headers" | cut -c1-230 | tail -14
