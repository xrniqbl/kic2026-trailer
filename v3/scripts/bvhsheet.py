"""Lembar gambar tongkat dari BVH. Pakai: bvhsheet.py <keluaran.jpg> <jumlah gambar> <bvh...>"""
import sys, numpy as np, cv2
def load(p):
    L=open(p).read().split("\n"); J=[]; st=[]; i=0
    while "MOTION" not in L[i]:
        t=L[i].split()
        if t and t[0] in("ROOT","JOINT"): J.append([t[1],st[-1] if st else -1,None,0]); cur=len(J)-1
        elif t and t[0]=="End": J.append(["end",st[-1],None,0]); cur=len(J)-1
        elif t and t[0]=="{": st.append(cur)
        elif t and t[0]=="}": st.pop()
        elif t and t[0]=="OFFSET": J[cur][2]=np.array(t[1:4],float)
        elif t and t[0]=="CHANNELS": J[cur][3]=t[2:]
        i+=1
    D=np.array([[float(x) for x in l.split()] for l in L[i+3:] if l.strip()]); return J,D
def fk(J,d):
    k=0; R=[];P=[]
    for n,p,o,c in J:
        r=np.eye(3); t=np.zeros(3)
        for ch in (c or []):
            v=d[k];k+=1
            if "position" in ch: t["XYZ".index(ch[0])]=v
            else:
                a=np.radians(v);ax="XYZ".index(ch[0]);u,w=(ax+1)%3,(ax+2)%3;m=np.eye(3);m[u,u]=m[w,w]=np.cos(a);m[u,w]=-np.sin(a);m[w,u]=np.sin(a);r=r@m
        if p<0: R.append(r);P.append(o*0+t)
        else: R.append(R[p]@r);P.append(P[p]+R[p]@o)
    return np.array(P)
if __name__=="__main__":
    out,n=sys.argv[1],int(sys.argv[2]); rows=[]
    for f in sys.argv[3:]:
        J,D=load(f); print(f,"frame",len(D),"dtk",round(len(D)/120,1)); Q=[fk(J,D[int(i)]) for i in np.linspace(1,len(D)-1,n)]
        for vw in (0,1):
            r=[]
            for q,i in zip(Q,np.linspace(1,len(D)-1,n)):
                im=np.full((230,150,3),255,np.uint8); h=q[0]; ax=0 if vw==0 else 2
                pt=lambda p:(int(75+(p[ax]-h[ax])*6),int(215-p[1]*6))
                for (nm,p,o,c),x in zip(J,q):
                    if p>=0:
                        col=(0,0,220) if "Right" in nm or "RThumb" in nm or nm[0]=="R" else (200,90,0) if nm[0]=="L" and nm!="LowerBack" else (40,40,40)
                        cv2.line(im,pt(q[p]),pt(x),col,2,cv2.LINE_AA)
                cv2.putText(im,str(int(i)),(3,12),0,.4,(0,0,0),1); r.append(im)
            rows.append(np.hstack(r))
    cv2.imwrite(out,np.vstack(rows))
