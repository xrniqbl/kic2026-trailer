"""Cek durasi, audio, dan posisi setiap sambungan terhadap frame sumber."""
import cv2,numpy as np,json,subprocess
from pathlib import Path
root=Path(__file__).resolve().parents[2]
out=root/'out'
cut=root/'v5/garuda_cut'
master=out/'trailer-kic2026-v5c.mp4'
film=out/'trailer-kic2026-v5d-garuda.mp4'
demo=out/'garuda-jakarta-panggung.mp4'
def check(path,frames):
    info=json.loads(subprocess.check_output(['ffprobe','-v','error','-of','json','-show_streams',path]))
    v,a=info['streams']
    assert (v['width'],v['height'],v['avg_frame_rate'],int(v['nb_frames']))==(1920,1080,'60/1',frames)
    assert a['codec_type']=='audio' and a['channels']==2
    assert abs(float(a['duration'])-frames/60)<1/60
    print(path.name,frames,v['duration'],a['duration'],flush=True)
check(demo,1530)
check(film,6957)
cams={}
def get(path,i):
    if path not in cams:cams[path]=cv2.VideoCapture(str(path))
    c=cams[path]
    if int(c.get(cv2.CAP_PROP_POS_FRAMES))!=i:c.set(cv2.CAP_PROP_POS_FRAMES,i)
    ok,frame=c.read()
    assert ok,(path,i)
    return cv2.resize(frame,(384,216),interpolation=cv2.INTER_AREA)
rows=[]
for i0,path,src,n in [(0,master,0,3528),(3528,cut/'luar.mp4',0,720),(4248,master,4248,810),(5058,cut/'dalam.mp4',0,810),(5868,master,5508,1089)]:
    row=[]
    for i in [0,min(50,n-1),n//2,n-1]:
        f=get(film,i+i0)
        delta=cv2.absdiff(f,get(path,src+i)).mean()
        assert delta<3,(i0,i,delta)
        row.append(f)
    rows.append(np.hstack(row))
    print('Sambungan OK',i0,path.name,flush=True)
cv2.imwrite(str(cut/'sambungan.jpg'),np.vstack(rows))
for c in cams.values():c.release()
