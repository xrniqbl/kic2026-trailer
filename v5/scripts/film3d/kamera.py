"""Kamera dunia untuk v5f, dalam satuan 10 m. Tidak mengikuti setiap osilasi badan."""
import numpy as np
from math import sin,cos,exp,radians,pi
def xyz(x,y,z):return np.array([x,y,z],float)
def orbit(t):
    shot=int(t/3)
    h=t-3*shot
    u=h/3
    origin=xyz(0,0,0)
    if shot==0:
        eye=xyz(-.33-.34*h,-37-.72*h,.74*h)
        aim=eye+xyz(-1.36+.17*h,20,10.37-1.49*sin(u*3.14))
        lens=48.-10.*u
    elif shot==1:
        origin=xyz(.02668*11132*cos(radians(6.21923)),.04384*11057.4,0)
        a=.65+1.29*u+.198*u*u
        ray=xyz(cos(a),sin(a),0)
        eye=ray*(33-5.6*u)+xyz(0,0,16.6-4.85*u)
        aim=ray*5+xyz(0,0,10.45-1.69*u)
        lens=30.6
    elif shot==2:
        # Pergerakan kamera lebih lambat daripada subjek.
        c=xyz(55-3.2*h-.86*sin(1.88*h+.24),-36.65-8.72*h,21.79-1.41*h+.33*sin(2.12*h-.39))
        eye=c+xyz(-10.2+2.05*exp(-((u-.415)/.20)**2),6.97+.6*u,1.42-1.17*u)
        aim=c+xyz(-.16,-.36,.08+.41*sin(u*2*pi)+.62*exp(-((u-.17)/.22)**2))
        lens=35.4
    else:
        eye=xyz(.96-1.45*u,-8.64+.89*u,.26)
        aim=xyz(0,-1.7,1.95+.13*sin(u*3.14))
        lens=28.7
    return shot,eye,aim,lens,origin

