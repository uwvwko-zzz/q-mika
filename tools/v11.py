import extra as e
from build import *
import build as b

def cells(i):
    src=cv.imread(str(ROOT/'source'/f'new{i}.png'))
    for row in np.array_split(src,2):
        for tile in np.array_split(row,4,axis=1):
            mask=b.matte(tile)[:,:,3]>140
            y,x=np.where(mask)
            ratio=min(375/(y.max()-y.min()),422/(x.max()-x.min()))
            yield cv.warpAffine(tile,np.float32([[ratio,0,288-ratio*(x.min()+x.max())/2],
                [0,ratio,489-ratio*y.max()]]),(S,S),borderValue=GREEN)

bank=sum([list(cells(i)) for i in range(4)],[])+sum(e.sets,[])+list(cuts('sleep'))+list(cuts('wave'))+list(cuts('jump'))+list(cuts('star'))
# Key indices into the four new sheets, the original pose sheets, and action cels.
tracks11={
'climb':[0,1,2,3],'perch':[4,5,6,7,4,5,6,7],'peek':[52,48,48,65,48,52],
'chase':[24,25,26,27,26,25,24,27],'petting':[16,17,18,19,18,17,16],
'dizzy':[20,20,21,20,21,22,23,64],'bubbles':[28,29,30,31,29,30,31,28],
'swing':[12,13,14,15,14,13,12,15],'meteor':[8,9,10,11,11,10,9,8],
'portal':[8,9,10,11,10,9,8],'blink':[8,9,10,11,11,10,9,8],
'spark':[88,89,90,10,11,9,8],'wish':[64,89,90,91,92,93,94,95,64],
'orbit':[8,9,10,11,63,63,9,8],'oops':[8,9,10,11,20,21,22,23],
'catch':[24,25,26,27,91,92,93,94],'nap':[4,5,65,67,68,70,71,71,70,65],
'morning':[71,70,69,68,50,50,73,72],'night':[63,63,65,67,70,71,71],
'bashful':[73,74,75,17,18,19,18,17],'grumpy':[52,55,82,83,84,85,86,55],
'snack':[64,60,60,61,61,17,16],'study':[57,57,58,57,58,10,59],
'coding':[56,56,58,56,58,59,87],'victory':[59,81,82,83,84,85,86,87,59],
'rest':[56,56,65,68,50,50,60,17],'gaming':[62,62,55,62,62,59,17],
'hello':[72,73,74,75,76,77,16,17],'surprise':[52,48,49,26,27,91,92,17],
'dance':[48,74,49,76,48,77,50,87]}

def render(k,t,_):
    seq=tracks11[k]
    u=t/length[k]
    j=int(u*len(seq))
    f=bank[seq[j]].copy()
    phase=u*math.tau
    dx=dy=0
    if k=='swing': dx,dy=round(54*math.sin(phase)),round(-32*math.sin(phase)**2)
    if k in ('grumpy','dance','victory'): dy=-round(45*math.sin(phase*2)**2)
    if k=='dizzy':dx=round(13*math.sin(phase*3)*(1-u))
    if k=='blink' and .36<u<.64:f[:]=GREEN
    if dx or dy:f=cv.warpAffine(f,np.float32([[1,0,dx],[0,1,dy]]),(S,S),borderValue=GREEN)
    if k=='bubbles':
        for i in range(5):
            v=(u-i*.12)*1.9
            if 0<v<1:
                x,y=round(245-v*154+20*math.sin(phase+i)),round(302-v*245)
                r=round(8+18*v)
                cv.circle(f,(x,y),r,(254,173,201),3,cv.LINE_AA)
                cv.circle(f,(x-r//3,y-r//3),4,(255,255,255),-1)
    if k=='meteor':
        for i in range(6):
            v=(u-i*.1)*2
            if 0<v<1:
                x,y=int(470-412*v),int(42+435*v)
                cv.line(f,(x,y),(x+38,y-38),(249,167,226),3,cv.LINE_AA)
                sparkle(f,x,y,19,v)
    if k in ('portal','blink'):
        for r in (175,195):
            cv.ellipse(f,(288,476),(r,41),0,0,360,(249,137,219),3,cv.LINE_AA)
        spark_ring(f,u,16)
    if k in ('spark','wish','oops','catch','victory','surprise','hello','dance'):spark_ring(f,u)
    if k in ('orbit','swing','chase','petting'):
        for i in range(3):
            a=phase+i*2.094
            sparkle(f,288+206*math.cos(a),251+169*math.sin(a),14,a)
    return f

length={k:len(v)*(4 if k in ('climb','victory','grumpy') else 7) for k,v in tracks11.items()}
if __name__=='__main__':
    b.draw=render
    b.cels={}
    for k,n in length.items():
        b.tracks[k]=[(n,0)]
        b.encode(k)
