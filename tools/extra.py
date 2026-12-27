import build as b
from build import cv,np,math,ROOT,S,GREEN
names='left right stretch hair stare pat shy angry type read think win tea cake game moon'.split()
def sheet(i):
    im=cv.imread(str(ROOT/'source'/f'set{i}.png'))
    for j in range(8):
        y,x=443*(j//4),round(443.5*(j%4))
        cut=im[y:y+443,x:x+443]
        a=b.matte(cut)[:,:,3]
        boxes=cv.connectedComponentsWithStats((a>128).astype('uint8'))[2][1:]
        l,t,w,h,_=max(boxes,key=lambda z:z[4])
        s=[.945,.965,.92,.93][i]
        center=l+w/2
        if i>=2 or (i==1 and j>=4):
            center=np.where(a[t+h-12:t+h]>128)[1].mean()
        base=t+h
        if i==0 and j>=4: base=407
        if i==1 and j<4: base=390
        yield cv.warpAffine(cut,np.float32([[s,0,288-center*s],[0,s,490-base*s]]),(S,S),borderValue=GREEN)

sets=[list(sheet(i)) for i in range(4)]
idle=next(b.cuts('sleep'))
lengths={k+d:n for k,n in [('walk',20),('run',12),('fly',16)] for d in 'LR'}
lengths.update(grab=24,fall=12,land=9,sit=64)
lengths.update({k:52 for k in names})
def draw(k,t,_):
    dy=dx=0
    if k in names:
        idx=names.index(k)
        if t<3 or t>=49: return idle
        if k in ('tea','cake','read','game','type','moon','win') and (t<6 or t>=46):
            return sets[2][4]
        f=sets[2+idx//8][idx%8].copy()
        if k=='angry': dx=round(4*math.sin(t*1.7))
        if k in ('win','moon','pat','shy'): b.spark_ring(f,(t-6)/39,7)
        if k in ('game','type','tea','cake','read'):
            for j in range(3):
                u=((t+j*8)%24)/24
                b.sparkle(f,398+j*22,350-78*u,10*math.sin(math.pi*u),u)
        if k=='stare':
            for j in range(min(3,t//9)): cv.circle(f,(408+18*j,178),6,(73,42,59),-1,cv.LINE_AA)
        if k in ('pat','stretch','win','hair','angry'): dy=-round(8*abs(math.sin(t*.23)))
    elif k in ('grab','fall','land','sit'):
        if k=='land' and t>=6:return idle
        f=sets[1][4+['grab','fall','land','sit'].index(k)].copy()
        if k=='grab': dx=round(7*math.sin(t*math.pi/12))
        if k=='sit':
            for j in range(2):
                b.sparkle(f,112+j*350,255+28*j,6+6*math.sin(.19635*t+3*j),0)
    else:
        i=t*4//lengths[k]
        f=(sets[1][i] if k.startswith('fly') else sets[0][i+4*k.startswith('run')]).copy()
        if k.endswith('R'): f=cv.flip(f,1)
        dy=-round((10 if k.startswith('fly') else 4)*math.sin(math.pi*t/lengths[k])**2)
    if dx or dy: f=cv.warpAffine(f,np.float32([[1,0,dx],[0,1,dy]]),(S,S),borderValue=GREEN)
    return f

if __name__=='__main__':
    b.draw=draw
    b.cels={}
    for k,n in lengths.items():
        b.tracks[k]=[(n,0)]
        b.encode(k)
