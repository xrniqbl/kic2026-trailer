"""Periksa tiap frame hasil kompresi, lalu pilih gambar dari video untuk ditinjau."""
from pathlib import Path
import edisi
import cv2
import numpy as np
root=Path(__file__).resolve().parents[3]
out=root/'out'
base=root/'v5/film3d'
cam=cv2.VideoCapture(str(edisi.demo))
cuts={0,180,360,540,720}
prev=None
jump=[]
times=[.53,1.37,1.87,2.48,3.35,4.61,5.8,6.34,7.82,8.53,9.38,11.62,13.72,16.1,17.51,19.31,20.21,21.26,22.48,24.8]
select={round(t*60) for t in times}
frames=[]
for i in range(1530):
    ok,im=cam.read()
    assert ok, i
    if i in select:
        frames.append(cv2.resize(im,(416,234),interpolation=cv2.INTER_AREA))
    if i in (31,151,252,394,689,1354):
        cv2.imwrite(str(base/f'hasil_{edisi.version}_{i}.jpg'),im,[cv2.IMWRITE_JPEG_QUALITY,96])
    a=cv2.cvtColor(cv2.resize(im,(192,108),interpolation=cv2.INTER_AREA),cv2.COLOR_BGR2GRAY)
    assert a.max()>25,i
    if i not in cuts:jump.append((float(cv2.absdiff(a,prev).mean()),i))
    prev=a
assert not cam.read()[0]
cam.release()
print('Perubahan luminansi terbesar di luar cut',sorted(jump,reverse=True)[:8])
print('Pasangan frame identik setelah diperkecil',sum(d==0 for d,i in jump))
cv2.imwrite(str(edisi.demo.with_suffix('.jpg')),np.vstack([np.hstack(frames[k:k+4]) for k in range(0,len(frames),4)]),[cv2.IMWRITE_JPEG_QUALITY,95])

