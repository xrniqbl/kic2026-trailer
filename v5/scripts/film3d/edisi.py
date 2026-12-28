"""Nama file bersama. Tambahkan argumen lintas untuk merakit v5f."""
import sys
from pathlib import Path
root=Path(__file__).resolve().parents[3]
out=root/'out'
base=root/'v5/film3d'
tracking='lintas' in sys.argv
version='v5f' if tracking else 'v5e'
sky='lintas.mp4' if tracking else 'luar.mp4'
film=out/f'trailer-kic2026-{version}-cinema.mp4'
demo=out/f'garuda-cinema-{version}.mp4'

