"""Rakit edisi Garuda tanpa mengubah master v5c, suara edit v5d, atau folder frame v5."""
from pathlib import Path
from subprocess import run,check_output
import json,math
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'out'
CUT=ROOT/'v5/garuda_cut'
FPS=60
def frames(path):
    return int(json.loads(check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=nb_frames','-of','json',path]))['streams'][0]['nb_frames'])
def join():
    master=OUT/'trailer-kic2026-v5c.mp4'
    sky,stage=CUT/'luar.mp4',CUT/'dalam.mp4'
    assert [frames(x) for x in [master,sky,stage]]==[6597,720,810]
    wav=ROOT/'audio/film_v5d.wav'
    # Frame pertama setelah batas waktu mengikuti film5.py pada 60 fps.
    a,b,c,d=[math.ceil(x*FPS) for x in (58.79,70.79,84.29,91.79)]
    command=['ffmpeg','-hide_banner','-loglevel','error','-y']
    # Baca tiap bagian sendiri supaya filter split tidak menimbun frame yang belum dibutuhkan.
    command+=['-i',str(master),'-i',str(sky),'-i',str(stage),'-i',str(wav),
        '-ss',str(b/FPS),'-i',str(master),'-ss',str(d/FPS),'-i',str(master)]
    fc=(f'[0:v]trim=end_frame={a},setpts=PTS-STARTPTS[first];'
        f'[4:v]trim=end_frame={c-b},setpts=PTS-STARTPTS[cup];'
        f'[5:v]setpts=PTS-STARTPTS[end];'
        '[first][1:v][cup][2:v][end]concat=n=5:v=1:a=0[film]')
    final=OUT/'trailer-kic2026-v5d-garuda.mp4'
    run(command+['-filter_complex',fc,'-map','[film]','-map','3:a','-c:a','aac','-b:a','256k','-c:v','libx264','-preset','veryfast','-crf','16','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-metadata','comment=Jakarta: © OpenStreetMap contributors (openstreetmap.org/copyright). SCBD at night: Government of Jakarta via Wikimedia Commons.','-movflags','+faststart','-r','60',str(final)],check=True)
    assert frames(final)==6957
    print('OK',final,flush=True)
if __name__=='__main__':join()

