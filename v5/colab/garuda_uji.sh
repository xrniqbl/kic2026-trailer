#!/usr/bin/env bash
# Bangun ulang scene Garuda 60 fps di laptop dan ukur geraknya (tanpa render).
cd /c/Users/Iqbal/Documents/kic2026-trailer
B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"; O="C:/Users/Iqbal/Documents/kic2026-trailer/KIC2026_FINAL_HANDOFF/13_Film_Final/Garuda-Film-60fps.blend"
"$B" -b KIC2026_FINAL_HANDOFF/10_Garuda_Ultra_Cinema/Garuda-KIC-Ultra-Cinema.blend --python-exit-code 1 --python v5/scripts/garuda_final.py -- "$O" 2>&1 | grep -E "ARUS|DIANGKAT|DITAHAN|BARA|DISIMPAN|Error|Trace|line "
"$B" -b "$O" --python v5/uji/audit_garuda60.py -- .35 2>&1 | grep -vE "^(Blender|$|00:)"
