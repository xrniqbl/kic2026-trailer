"""Kontur logo Honor of Kings dari gambar pengguna, untuk ditimbulkan di kotak 3D."""
import cv2,json,numpy as np
a=cv2.imread("assets/logo/hok_white.png",-1)[...,3]; a=cv2.GaussianBlur(a,(0,0),2); m=(a>127).astype(np.uint8)
ys,xs=np.where(m); cx,cy,s=(xs.min()+xs.max())/2,(ys.min()+ys.max())/2,ys.max()-ys.min()
c,_=cv2.findContours(m,cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE); out=[]
for k in c:
    if cv2.contourArea(k)<400: continue
    k=cv2.approxPolyDP(k,1.1,True)[:,0]; out.append([[float((x-cx)/s),float((cy-y)/s)] for x,y in k])
json.dump(out,open("assets/logo/hok.json","w")); print(len(out),"bidang",[len(k) for k in out])
