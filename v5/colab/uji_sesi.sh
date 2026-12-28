#!/usr/bin/env bash
# Bedakan "batas sesi penuh" dari "G4 sedang habis": minta mesin CPU, lalu langsung matikan mesin itu saja.
for i in $(seq 1 40); do pgrep -f kirim.sh > /dev/null || break; sleep 10; done
if colab new -s ujicpu; then echo "CPU DITERIMA"; colab stop -s ujicpu; else echo "CPU DITOLAK"; fi
colab sessions; colab usage
