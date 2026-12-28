"""Pratinjau dua adegan. Video langsung dari komposit dan audio dari WAV proyek."""
from pathlib import Path
from subprocess import run
root=Path(__file__).resolve().parents[2]
base=root/'v5/garuda_cut'
dest=root/'out'/'garuda-jakarta-panggung.mp4'
(base/'potongan.txt').write_text("file 'luar.mp4'\nfile 'dalam.mp4'\n",encoding='ascii')
audio=('[1:a]atrim=start=58.8:duration=12,asetpts=PTS-STARTPTS,afade=in:d=0.12,afade=out:st=11.93:d=0.07[a];'
       '[1:a]atrim=start=84.3:duration=13.5,asetpts=PTS-STARTPTS,afade=in:d=0.05,afade=out:st=13.15:d=0.35[b];'
       '[a][b]concat=n=2:v=0:a=1[sound]')
run(['ffmpeg','-v','error','-y','-f','concat','-i',str(base/'potongan.txt'),'-i',str(root/'audio/film_v5d.wav'),'-filter_complex',audio,'-map','0:v','-map','[sound]','-c:v','copy','-c:a','aac','-b:a','256k','-metadata','comment=Jakarta: © OpenStreetMap contributors (openstreetmap.org/copyright). SCBD at night: Government of Jakarta via Wikimedia Commons.','-movflags','+faststart',str(dest)],check=True)
print(dest)
