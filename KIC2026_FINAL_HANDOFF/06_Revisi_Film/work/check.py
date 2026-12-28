import numpy as np,sys
a=np.loadtxt('work/'+sys.argv[1]+'.csv',delimiter=',')
for lo in range(1,len(a)+1,12):
 v=a[lo-1:lo+11]
 print(lo,*(round(float(q),3) for q in (min(v[:,2]),max(v[:,4]),max(v[:,7]),max(v[:,9]))))
print('top',a[a[:,2].argmin()]);print('bottom',a[a[:,4].argmax()]);print('step',a[a[:,7].argmax()])
