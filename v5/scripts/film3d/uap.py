"""Medan turbulensi periodik untuk ray marching dalam koordinat dunia."""
from pathlib import Path
from scipy.ndimage import zoom
import numpy as np
rng=np.random.default_rng(742)
vol=np.zeros((160,)*3,dtype=np.float32)
for n,w in [(5,.48),(10,.26),(20,.145),(40,.08),(80,.043),(160,.022)]:
    a=rng.random((n,n,n),dtype=np.float32)-.5
    vol+=w*zoom(a,160/n,order=1,mode='grid-wrap',grid_mode=True)
np.save(Path(__file__).resolve().parents[2]/'film3d/uap.npy',np.clip((vol*1.48+.5)*255,0,255).astype('u1'))

